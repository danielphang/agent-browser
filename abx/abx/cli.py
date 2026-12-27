"""abx: drive the agent's own visible Chrome window like a person. Line 1 of stdout is `ok` or `error: <reason>`.
Exit codes: 0 ok, 1 error, 2 usage, 3 challenge (hand off to the user)."""
import argparse
import asyncio
import fcntl
import json
import os
import random
import re
import sys
import time
from contextlib import suppress
from pathlib import Path
from urllib.parse import urlsplit

from . import chrome, human, pace
from .cdp import CDP, CDPError
from .page import (BAD_INPUT_JS, CHIP_CARET_JS, DRAG_TAKEN_JS, DRAG_WATCH_JS, END_KEY_JS, FOCUS_JS, FRAMES_SEEN_JS,
                   GRIDS, HTML5_DRAG_JS, NO_TEXT_JS, PARTS_JS, SELECT_JS, SELECTED_JS, SUBTREE_TEXT_JS, TEXT_JS,
                   VENDORS, WAIT_STATES, Crashed, Loading, NotClickable, Tab, TabClosed, _url, format_snapshot,
                   iframe_line, in_state, modal_ids, node_line, pick_option, type_ahead_target)

# Identity and HTTP status of the current document, read in the isolated world (no Network domain; TELLS D12).
DOC_JS = "[performance.timeOrigin, (performance.getEntriesByType('navigation')[0] || {}).responseStatus || 0]"
# The document and URL the page shows. A back to another URL changes the URL when it commits; a back that lands on a
# new document at the URL it left (a sign-in page that sends a signed-in user on, #171) changes the document.
ENTRY_JS = "[performance.timeOrigin, location.href]"
# Bytes the site sent for the current document: 0 when it came from Chrome's cache (#285). Chrome's own error page for
# an error status with an empty body reads 0 even when fetched, so there it is true instead.
TRANSFER_JS = ("location.protocol == 'chrome-error:' || "
               "(performance.getEntriesByType('navigation')[0] || {}).transferSize")
# How long ago the current document's navigation began: ms on its own renderer's monotonic clock. performance.timeOrigin
# carries a wall-clock offset each renderer process fixes once, so two processes' values need not agree (#285).
AGE_JS = "performance.now()"
# On Chrome's own error page for a load that got no HTTP response (refused, DNS, unsafe port): its net error code.
LOAD_ERROR_JS = ("location.protocol == 'chrome-error:' && "
                 "((document.querySelector('.error-code') || {}).textContent || 'unknown error').trim()")
# Per-host notes the skill keeps (skills/browser/SKILL.md "Site notes"); an act points at the file once per agent+host.
SITES = Path(__file__).resolve().parents[2] / "skills" / "browser" / "sites"
NO_PAGE = ("the page is still loading, or the link that opened this tab led to no page — run abx snapshot in a "
           "moment; abx back closes a tab a link opened")


async def doc_of(tab):
    """The identity of the document `tab` shows now (DOC_JS: its performance.timeOrigin), None while unreadable."""
    return (await tab.read(DOC_JS, [None, 0], 0))[0]


async def shows(tab, doc):
    """Whether `tab` still shows the document a snapshot read there as `doc`; never when either is unknown."""
    return doc is not None and await doc_of(tab) == doc


class Fail(Exception):
    def __init__(self, msg, code=1, shot=True):
        super().__init__(msg)
        self.code, self.shot = code, shot  # shot=False: the page cannot answer (a dialog is open), skip the screenshot


class Ref(int):
    """A snapshot ref: `e12` (node 12 of the page; equal to the int 12) or `f2e5` (node 5 in the snapshot's iframe 2).
    The int is the node's backend id in its own frame, so a ref is only sent with that frame's Tab (`Run.frame_tab`)."""

    def __new__(cls, frame, node):
        ref = super().__new__(cls, node)
        ref.frame = frame
        return ref

    node = property(int)  # what a Tab is given: a plain backend id

    def __eq__(self, other):
        if isinstance(other, Ref):
            return (self.frame, self.node) == (other.frame, other.node)
        return self.frame == 0 and self.node == other

    def __ne__(self, other):
        return not self == other

    __hash__ = int.__hash__

    def __str__(self):
        return f"f{self.frame}e{self.node}" if self.frame else f"e{self.node}"

    __repr__ = __str__


def target_arg(s):
    if m := re.fullmatch(r"(?:f([1-9]\d*))?e(\d+)", s):
        return Ref(int(m.group(1) or 0), int(m.group(2)))
    if m := re.fullmatch(r"(-?[\d.]+),(-?[\d.]+)", s):
        return float(m.group(1)), float(m.group(2))
    raise argparse.ArgumentTypeError(f"expected a ref like e12 or a point like 300,200, got {s!r}")


def ref_arg(s):
    if isinstance(v := target_arg(s), Ref):
        return v
    raise argparse.ArgumentTypeError(f"expected a ref like e12 or f2e5, got {s!r}")


def file_arg(s):
    if not (p := resolved(s)).is_file():
        raise argparse.ArgumentTypeError(f"no such file: {s}")
    return str(p)


def url_arg(s):
    if (scheme := urlsplit(s).scheme) and (pace.domain_of(s) or scheme in ("about", "data", "file")):
        return s
    raise argparse.ArgumentTypeError(f"expected a full URL like https://example.com/, got {s!r}")


def checked(validate, prefix=""):
    """argparse type that runs `validate` on the string, so bad input is a usage error before Chrome is touched."""
    def convert(s):
        try:
            validate(s)
        except ValueError as e:
            raise argparse.ArgumentTypeError(prefix + str(e))
        return s
    return convert


def parser():
    p = argparse.ArgumentParser(prog="abx", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    act = argparse.ArgumentParser(add_help=False)  # options of commands that act on the page
    act.add_argument("--dialog", choices=["accept", "dismiss"], default="dismiss",
                     help="answer to a JS alert/confirm/prompt this command opens (default dismiss = Cancel)")
    s = sub.add_parser("snapshot", help="outline of the page with refs")
    s.add_argument("--all", action="store_true", help="every named node, not just interactive ones")
    s.add_argument("--max", type=int, default=12000)
    s.add_argument("--find", metavar="TEXT",
                   help="only elements whose role, name or value has TEXT, plus their ancestors")
    s = sub.add_parser("text", help="visible text of the page, or of one element: a ref (e12; f2e5 in an iframe)")
    s.add_argument("ref", nargs="?", type=ref_arg)
    s.add_argument("--max", type=int, default=20000)
    sub.add_parser("screenshot", help="PNG of the viewport").add_argument("path", nargs="?")
    sub.add_parser("open", help="navigate to a URL", parents=[act]).add_argument("url", type=url_arg)
    sub.add_parser("click", help="click a ref (e12; f2e5 inside an iframe) or a point (300,200)", parents=[act]).add_argument(
        "target", type=target_arg)
    sub.add_parser("hover", help="move the pointer onto a ref and leave it there (opens hover menus)", parents=[act]).add_argument(
        "ref", type=ref_arg)
    s = sub.add_parser("drag", help="press a ref, move the pointer with the button held, release: onto another ref, "
                                    "or DX, DY px away (reorder a list, pan a map, move a slider)", parents=[act])
    s.add_argument("ref", type=ref_arg)
    to = s.add_mutually_exclusive_group(required=True)
    to.add_argument("--to", type=ref_arg, metavar="REF", help="release over this ref")
    to.add_argument("--by", type=float, nargs=2, metavar=("DX", "DY"),
                    help="release DX px right and DY px down from the press (negative: left, up)")
    s = sub.add_parser("type", help="click a field and type text", parents=[act])
    s.add_argument("ref", type=ref_arg)
    s.add_argument("text", type=checked(lambda s: [human.key_for_char(c) for c in s], "cannot type: "))
    s.add_argument("--clear", action="store_true", help="select all and delete first")
    s.add_argument("--settle", action="store_true", help="then wait for the page to settle (1.5 s or more), so the "
                                                         "next snapshot shows the suggestions it lists")
    s = sub.add_parser("select", help="choose an option of a dropdown (<select>) by its text", parents=[act])
    s.add_argument("ref", type=ref_arg)
    s.add_argument("option")
    sub.add_parser("press", help="press a key, e.g. Enter, Tab, Shift+Tab", parents=[act]).add_argument("key", type=checked(human.press_key_events))
    s = sub.add_parser("scroll", help="wheel-scroll the page (after hover: the pane under the hovered element)",
                       parents=[act])
    s.add_argument("direction", choices=["down", "up"])
    s.add_argument("px", nargs="?", type=int, default=600)
    s = sub.add_parser("upload", help="click a file input (or the button/label that opens the file chooser) and "
                                      "choose files in it", parents=[act])
    s.add_argument("ref", type=ref_arg)
    s.add_argument("files", nargs="+", type=file_arg, metavar="file")
    sub.add_parser("back", help="go back one page", parents=[act])
    s = sub.add_parser("wait", help="wait until the page text contains a string, or no longer does, or a ref is in a "
                                    "state", argument_default=argparse.SUPPRESS)
    until = s.add_mutually_exclusive_group(required=True)
    until.add_argument("--text", help="until the page or a frame shows TEXT")
    until.add_argument("--gone", metavar="TEXT", help="until neither the page nor any frame shows TEXT")
    until.add_argument("--state", choices=WAIT_STATES, help="until the --ref node is in STATE, as snapshot reads it")
    s.add_argument("--ref", type=ref_arg, help="the snapshot ref --state waits on (e12; f2e5 in an iframe)")
    s.add_argument("--timeout", type=float, default=15)
    return p


def resolved(path):
    return Path(path).expanduser().resolve()


def is_default_data_dir(path):
    """`path` is the everyday Chrome's data dir or inside it. macOS folder names ignore case, and the same folder can
    have another path (the /System/Volumes/Data firmlink) that resolve() keeps, so compare casefolded and on disk."""
    default, chain = chrome.DEFAULT_DATA_DIR.resolve(), (resolved(path), *resolved(path).parents)
    if str(default).casefold() in (str(p).casefold() for p in chain):
        return True
    with suppress(OSError):
        return any(p.exists() and p.samefile(default) for p in chain)
    return False


def profile_settings(env):
    """(absolute profile dir, port) from ABX_PROFILE / ABX_PORT. Fail(code 2) on a non-numeric ABX_PORT, an empty
    profile dir, or the everyday Chrome's data dir."""
    if "ABX_PORT" in env and not env["ABX_PORT"].isdecimal():
        raise Fail(f"ABX_PORT={env['ABX_PORT']} is not a port number", 2)
    if not (profile := env.get("ABX_PROFILE", "~/.agent-chrome")):
        raise Fail("the profile dir is empty; set ABX_PROFILE to a path", 2)
    profile = Path(profile).expanduser().absolute()
    if is_default_data_dir(profile):
        raise Fail(f"{profile} is the default Chrome data dir (your everyday Chrome); abx needs its own profile dir", 2)
    return profile, int(env.get("ABX_PORT", "9222"))


def max_wait(env):
    """ABX_MAX_WAIT, the longest pacing wait an act sleeps (#189). Fail(code 2) on anything but a number of seconds
    >= 0, such as 10m, nan or -1."""
    value = env.get("ABX_MAX_WAIT", str(pace.MAX_WAIT_S))
    with suppress(ValueError):
        if (seconds := float(value)) >= 0:
            return seconds
    raise Fail(f"ABX_MAX_WAIT must be a number of seconds, 0 or more, not {value!r}", 2)


class Run:
    def __init__(self, args, env):
        self.args, self.env = args, env
        self.home = Path(env.get("ABX_HOME", "~/.abx")).expanduser()
        self.profile, self.port = profile_settings(env)
        self.agent = env.get("ABX_AGENT", "main")
        self.state_path = self.home / "agents" / f"{self.agent}.json"
        self.state = {}
        self.pacer = pace.Pacer(self.home / "pacing.json", env=env, max_wait=max_wait(env))
        self.cdp = self.tab = None
        self.frame_tabs = {}  # frame key of the last snapshot -> its Tab, this command (Run.frame_tab)
        self.ref_checked = False  # this command acts on a snapshot ref: `act` checks it again after its wait (#309)
        self.listed = {}  # (frame id, out of process) -> its Tab, kept across this command's listings (read_frames)
        self.known = []  # page targets open when this command attached; with the current tab they become `seen`
        self.lines, self.url, self.domain, self.waited, self.status = [], "", "", 0.0, None
        self.started = time.monotonic()  # a document begun before this was not fetched by this command (check_status)
        self.unready = False  # the act could not ready the tab (crashed #289, loading #235): `open`/`back` do it later
        self.downloads = []  # (Page.downloadWillBegin params, session id) of each file Chrome began to save (#290)

    async def main(self):
        with suppress(OSError, ValueError):
            self.state = json.loads(self.state_path.read_text())
        try:
            with open(self.home / "chrome.lock", "w") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)  # only one agent may launch Chrome
                url = chrome.ensure(self.port, self.profile)
            self.check_profile()
            self.cdp = await CDP.connect(url)
            self.cdp.handlers["Page.javascriptDialogOpening"] = self.on_dialog
            self.cdp.handlers["Page.downloadWillBegin"] = self.on_download
            await self.attach()
            await getattr(self, "cmd_" + self.args.command)()
            return ["ok"] + self.lines, 0
        except Fail as e:
            code, msg = e.code, str(e)
            if not e.shot:
                return [f"error: {msg}"] + self.lines, code
        except pace.TooLong as e:  # nothing reached the page, so no screenshot
            return [f"error: {e}"] + self.lines, 1
        except chrome.Unavailable as e:
            code, msg = 1, str(e)
        except Loading:
            msg = "the page is still loading (the site has not answered yet) — run abx snapshot in a moment"
            return [f"error: {msg}"] + self.lines, 1
        except Crashed:
            return ['error: the tab crashed ("Aw, Snap!") — run abx open <url> to load the page again'] + self.lines, 1
        except TimeoutError:  # e.g. a JS dialog opened while no action was running (abx only answers its own, #11)
            return [f'error: page not responding (JS dialog open, or page hung) — ask the user to check the '
                    f'"{self.agent}" window, then continue'] + self.lines, 3
        except TabClosed:
            return ["error: this tab closed; the next command continues in the tab that opened it (a new window if "
                    "that is closed too)"] + self.lines, 1
        except Exception as e:  # anything unexpected still gets an `error:` line, exit 1 and a log row
            code, msg = 1, f"{type(e).__name__}: {e}"
        await self.error_shot()
        return [f"error: {msg}"] + self.lines, code

    def check_profile(self):
        """Something else may already answer on the port (a Chrome started by hand or for another profile): say so."""
        actual = chrome.user_data_dir(self.port)
        if actual and resolved(actual) != resolved(self.profile):
            self.lines.append(f"warning: the Chrome on port {self.port} runs profile {actual}, not {self.profile}; "
                              f"commands go to that Chrome — check ABX_PORT / ABX_PROFILE")

    async def close(self):
        if self.tab:
            if self.tab.mouse:
                self.state["mouse"] = list(self.tab.mouse)
            if self.url:
                self.state["url"] = self.url
            # not the tabs open now: one the page opened during this command must look new to the next one (#34)
            self.state["seen"] = list(dict.fromkeys([*self.known, self.tab.target_id]))
        with suppress(Exception):
            await self.cdp.close()
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state))
        os.replace(tmp, self.state_path)

    async def error_shot(self):
        with suppress(Exception):
            self.url = self.url or (await self.tab.location())[0]
            path = self.home / "runs" / time.strftime("%Y-%m-%d") / f"{time.strftime('%H%M%S')}-{self.args.command}.png"
            self.lines.append(f"screenshot: {await self.tab.screenshot(path)}")

    async def attach(self):
        infos = (await self.cdp.send("Target.getTargets"))["targetInfos"]
        self.known = [t["targetId"] for t in infos if t["type"] == "page"]
        tid = self.state.get("targetId")
        if tid not in self.known and self.state.get("opener") in self.known:  # it closed since the last command (#146)
            self.lines.append(f"closed tab: {self.state.get('url', '?')}")
            tid = self.state["opener"]
            self.remember(next(t for t in infos if t["targetId"] == tid))
        elif tid not in self.known:
            front = chrome.frontmost()
            tid = await chrome.create_agent_target(self.cdp.send)
            chrome.restore_front(front, self.port)
            self.state = {"targetId": tid}
        mouse = tuple(self.state["mouse"]) if "mouse" in self.state else None
        self.tab = Tab(self.cdp, tid, await self.cdp.attach(tid), mouse)
        # a page our tab opened after the last command ended (late window.open) becomes the current tab
        if late := chrome.pick_new_tab([{"targetId": t} for t in self.state.get("seen", [])], infos, tid):
            await self.switch_to(late)

    # ---- shared act machinery -------------------------------------------------------------------------------------
    async def act(self, kind, fn, domain=None):
        """Pace, run `fn`, adopt a tab it opened, give focus back, report url/title, check for a 429/503 in its tab or
        one it opened (never in an opener its tab closed back to: that page came before the act, #146), then for a
        challenge. The pointer rests in the document it last moved in (`mouse_doc`); any other has not seen it (#183).
        In a crashed tab ("Aw, Snap!", #289), or one Chrome holds while a slow site's page is on its way (#235), nothing
        in the page answers, but the browser still navigates it, so `open` and `back` go on there without the old page
        (#334). A tab that closes before `fn` reaches its settle closed while abx was still sending the action: abx
        continues in the opener but cannot tell how much of the action reached the page, so it never reports `ok`
        (#146). A ref act's ref is checked again once the pacing wait is over (`check_ref`, #309)."""
        self.domain = domain if domain is not None else pace.domain_of((await self.tab.location())[0])
        self.waited = self.pacer.before(self.domain)
        if self.ref_checked:
            await self.check_ref()
        tab = self.tab
        try:
            doc, start_status = await tab.read(DOC_JS, [None, 0], 0)
            await self.ready_tab()
        except (Crashed, Loading):
            if self.args.command not in ("open", "back"):
                raise
            doc, start_status, self.unready = None, 0, True
        tab.new_doc = doc is None or doc != self.state.get("mouse_doc")
        front = chrome.frontmost()
        before = (await self.cdp.send("Target.getTargets"))["targetInfos"]
        try:
            try:
                await fn()
            except TabClosed:
                await self.to_opener()
                raise Fail(f"the tab closed before {self.args.command} finished: it may have happened in part or not "
                           f"at all; snapshot to check")
            await self.adopt_new_tab(before)
            await self.report_downloads()
            self.url, title = await self.tab.location()
        finally:
            chrome.restore_front(front, self.port)
            self.pacer.after(kind, self.domain, pace.domain_of(self.url))
            if not tab.new_doc:
                self.state["mouse_doc"] = doc
        self.lines.append(f"url={self.url} title={title}" if self.url else "url=? (page still loading; run snapshot)")
        self.point_at_site_notes()
        if self.tab.target_id == tab.target_id or self.tab.target_id not in {t["targetId"] for t in before}:
            await self.check_status(doc, kind, start_status)
        await self.check_challenge()

    async def on_download(self, d, session_id):
        self.downloads.append((d, session_id))

    async def report_downloads(self):
        """`download: <name> (<state>)` for each file Chrome began to save during this act (a link to an attachment, or
        `open` of one: the tab keeps its page). The state is the one it ended in, `completed` or `canceled`, or
        `inProgress` if it has not ended within the CDP timeout (15 s). The name is the one the site suggested."""
        for d, session_id in self.downloads:
            end = await self.cdp.event("Page.downloadProgress", session_id=session_id,
                                       where=lambda p: p["guid"] == d["guid"] and p["state"] != "inProgress")
            self.lines.append(f"download: {d['suggestedFilename']} ({end['state'] if end else 'inProgress'})")

    def point_at_site_notes(self):
        told, host = self.state.setdefault("site_notes", []), pace.domain_of(self.url)
        if host and host not in told and (path := SITES / f"{host}.md").is_file():
            told.append(host)
            self.lines.append(f"site notes: {path}")

    async def ready_tab(self):
        await self.tab.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
        # #11: Chrome reports a JS dialog only to a session that enabled Page before it opened (spike evidence)
        await self.tab.send("Page.enable")

    async def on_dialog(self, d, session_id):
        """Answer a JS dialog after a human pause (the page can time it), per --dialog; report it. A dismissed "Leave
        site?" keeps the page, and leaving would drop what it holds, so the act ends in the user's hand-off (#284)."""
        await asyncio.sleep(human.dialog_ms(len(d["message"]), random.Random()) / 1000)
        accept = getattr(self.args, "dialog", "dismiss") == "accept"
        params = {"accept": accept}
        if accept and d["type"] == "prompt":
            params["promptText"] = d.get("defaultPrompt", "")
        await self.cdp.post("Page.handleJavaScriptDialog", params, session_id=session_id)
        hint = "" if accept or d["type"] in ("alert", "beforeunload") else \
            " (to answer OK instead, rerun with --dialog accept)"
        self.lines.append(f"dialog: {d['type']} {json.dumps(d['message'], ensure_ascii=False)} -> "
                          f"{'accepted' if accept else 'dismissed'}{hint}")
        if d["type"] == "beforeunload" and not accept:
            raise Fail('this page asks before leaving ("Leave site?") and abx stayed on it — ask the user whether to '
                       'leave (changes made there may not be saved), then continue', 3)

    async def adopt_new_tab(self, before):
        for _ in range(10):  # a new tab may sit at about:blank briefly before its first navigation/redirect
            after = (await self.cdp.send("Target.getTargets"))["targetInfos"]
            tid = chrome.pick_new_tab(before, after, self.tab.target_id)
            if not tid:
                return
            if next(t["url"] for t in after if t["targetId"] == tid) != "about:blank":
                break
            await asyncio.sleep(0.2)
        await self.switch_to(tid)
        await self.ready_tab()
        await self.settle()

    async def switch_to(self, tid, announce=True):
        """Make `tid` the agent's tab. `new tab:` names its page's url, or while its first page has not arrived the url
        Chrome lists the tab at, which is the one it is loading (#336)."""
        infos = (await self.cdp.send("Target.getTargets"))["targetInfos"]
        self.tab = Tab(self.cdp, tid, await self.cdp.attach(tid), self.tab.mouse)
        self.remember(next(t for t in infos if t["targetId"] == tid))
        if announce:
            self.lines.append(f"new tab: {(await self.tab.location())[0] or self.state['url']}")

    def remember(self, info):
        """The page `info` describes is the agent's tab from now on: the last snapshot's refs were for another page.
        Its opener and url are kept for when it closes (#146); `?` for a url Chrome does not list, as for a tab a page
        script opened whose page has not arrived (#336)."""
        self.state.update(targetId=info["targetId"], opener=info.get("openerId"), url=info["url"] or "?")
        self.state.pop("snapshot", None)

    async def to_opener(self):
        """The agent's tab closed during this command, by its page (window.close(), as pickers and sign-in popups do)
        or by the user: continue in the tab that opened it (#146)."""
        infos = (await self.cdp.send("Target.getTargets"))["targetInfos"]
        if not any(t["targetId"] == self.state.get("opener") and t["type"] == "page" for t in infos):
            raise Fail("this tab closed and no tab that opened it is open; the next command opens a new window")
        self.lines.append(f"closed tab: {self.state.get('url', '?')}")
        await self.switch_to(self.state["opener"], announce=False)

    async def settle(self, max_s=10.0, nav_s=0.0):
        """Wait for the page to stop changing after an action, and return the note printed when it did not stop cleanly.
        A tab that closes meanwhile was closed by what the action sent, as a picker's window.close() does once you pick:
        continue in its opener (#146)."""
        try:
            done = await self.tab.settle(max_s, nav_s)
        except TabClosed:
            return await self.to_opener()
        if done == "cycling":
            self.lines.append('settle: cycling text (carousel or loading animation); '
                              'if content is missing, abx wait --text "<expected>"')
        elif not done:
            self.lines.append("settle: timeout")
        else:
            return None
        return self.lines[-1]

    async def check_challenge(self, tabs=()):
        """A challenge in the page or `tabs` is handed to the user (exit 3) on every look. It raises the pacing
        multiplier once per showing (#166): more looks at the same document while it still shows do not count; a new
        document, a check that cleared and came back, and a document whose identity cannot be read do. A showing ends
        only on a look that reads the counted document and finds no challenge: an act's look, which does not see into
        frames, or a look at another tab leaves it open. Never where pacing is off."""
        looked = (self.tab, *tabs)
        for tab in looked:
            if kind := await tab.challenge():
                break
        if kind:
            doc = await doc_of(tab)
            new = doc is None or doc != self.state.get("challenge_doc")
            if new and not pace.pace_skipped(pace.domain_of(self.url), self.env):
                self.pacer.challenge()
            self.state["challenge_doc"] = doc
            self.lines.insert(0, f'challenge: {kind} — ask the user to solve it in the "{self.agent}" window, '
                                 f'then continue')
            raise Fail("challenge", 3)
        if counted := self.state.get("challenge_doc"):
            for tab in looked:
                if await doc_of(tab) == counted:
                    del self.state["challenge_doc"]
                    break

    async def check_status(self, doc_before, kind="act", start_status=0):
        """If the act loaded a new document, log its HTTP status; on 429/503 hold its domain and the act's (a redirect
        may sit between them; pace.Pacer.response),
        print any other error status, or that the load failed with no response (Tab.location shows the URL tried).
        A document the site did not send for this act is no answer from it (#285): one at a URL with no host
        (about:blank, a file:// page; #175), one from Chrome's cache, or one the back/forward cache restored. A restore
        reads older than the document the act left; as that order spans two renderer processes, the document's own
        clock confirms it began before this command. Where `open` or `back` went on in a tab it could not read
        (`unready`, #334), that clock alone decides. Holds and streaks stay as they were."""
        doc, status = await self.tab.read(DOC_JS, [doc_before, 0])
        if doc == doc_before:
            return
        # act's url read may have timed out mid-load ("url=?"); never hold domain ""
        url = self.url or (await self.tab.location())[0]
        self.status, domain = status, pace.domain_of(url) if url else self.domain
        restored = ((self.unready or (doc_before is not None and doc < doc_before))
                    and await self.tab.read(AGE_JS, 0) > 1000 * (time.monotonic() - self.started))
        sent = domain and not restored and await self.tab.read(TRANSFER_JS, None) != 0
        if not status and (err := await self.tab.read(LOAD_ERROR_JS, "")):
            self.lines.append(f"load failed: {err}")
        elif sent and (wait := self.pacer.response(self.domain, status, domain, kind, start_status)):
            self.lines.append(f"backoff: HTTP {status} from {domain}; the next act there waits {wait:.0f}s")
        elif status >= 400:
            self.lines.append(f"HTTP {status}" + ("" if sent else " (from Chrome's cache; nothing was sent)"))

    async def check_ref(self):
        """A ref names a node of the document the last snapshot read, not of its URL: backend ids are numbered per
        renderer process, so the same URL loaded in another one gives an old id to another node (#282). Each
        out-of-process frame on a frame ref's way to its node is checked the same way: by `frame_tab` as it attaches
        the frame, and here once attached. A ref act checks before its pacing wait, which can last seconds, and `act`
        checks again after it: a load can come during the wait (#309)."""
        snap, self.ref_checked = self.state.get("snapshot") or {}, True
        docs = [(self.tab, snap.get("doc"))] + [(tab, snap["frames"][key - 1].get("doc"))
                                                for key, tab in self.frame_tabs.items() if tab.oopif]
        if snap.get("targetId") != self.tab.target_id or not all([await shows(tab, doc) for tab, doc in docs]):
            raise Fail("stale ref, run snapshot")

    async def frame_tab(self, key):
        """The Tab for frame `key` of the last snapshot (0 = the page); an out-of-process frame's session is attached
        anew in each command, once, and is stale unless it still shows the document the snapshot read (`check_ref`)."""
        if key == 0:
            return self.tab
        if key not in self.frame_tabs:
            frames = (self.state.get("snapshot") or {}).get("frames", [])
            if key > len(frames):
                raise Fail("stale ref, run snapshot")
            f = frames[key - 1]
            parent = await self.frame_tab(f["parent"])
            sid = await self.cdp.attach(f["frame"]) if f["oopif"] else parent.sid
            tab = Tab(self.cdp, f["frame"], sid, parent=parent, owner=f["owner"], oopif=f["oopif"], key=key)
            if f["oopif"] and not await shows(tab, f.get("doc")):
                raise Fail("stale ref, run snapshot")
            self.frame_tabs[key] = tab
        return self.frame_tabs[key]

    async def ref_tab(self, ref):
        """The Tab of the frame `ref` is in: every call with a ref goes through it, never straight to `self.tab`."""
        return await self.on_ref(self.frame_tab(ref.frame))

    async def on_ref(self, aw):
        """Await `aw`, which acts on a snapshot ref; a node or frame that is gone, or a node that can't be clicked,
        becomes the agent's error."""
        try:
            return await aw
        except NotClickable as e:
            raise Fail("stale ref, run snapshot" if str(e) == "detached" else f"not clickable ({e})")
        except CDPError as e:  # node gone, or its frame (no frame / no target with that id)
            if re.search(r"resolveNode|createIsolatedWorld|attachToTarget|getFullAXTree", str(e)):
                raise Fail("stale ref, run snapshot")
            raise

    async def click_ref(self, ref, **kw):
        await self.on_ref((await self.ref_tab(ref)).click_node(ref.node, **kw))

    async def read_frames(self, nodes):
        """Every frame under the page, breadth first: ([{frame, owner, parent, oopif, doc}], format_snapshot `frames`,
        [(its `- iframe` line, its Tab)]). A frame's owner is an element `Tab.frame_owners` finds holding it, whatever
        its AX role (#301), or one the AX tree calls an iframe that page script cannot reach (in a closed shadow root).
        `doc` is an out-of-process frame's identity, read before its AX tree as the page's is (cmd_snapshot): a load
        can move such a frame to a process that numbers nodes afresh. In process it is None: the parent's process
        numbers the frame's nodes, and a vendor's frame there shows only in its AX tree, so no script runs in it first.
        Captcha/vendor frames are left out, so never listed, read or acted on (third-party ones are out of process and
        not even attached to). A frame that vanishes meanwhile is skipped.
        A frame listed earlier in this command keeps its Tab, so `wait` attaches and makes its isolated world once."""
        frames, trees, tabs, targets, queue = [], {}, [], None, [(0, self.tab, nodes)]
        for key, tab, ns in queue:
            owners = await tab.frame_owners()
            for node in ns:
                owner = node.get("backendDOMNodeId")
                framed = owner in owners or node.get("role", {}).get("value") in ("Iframe", "IframePresentational")
                if node.get("ignored") or owner is None or not framed:
                    continue
                with suppress(CDPError, KeyError, IndexError):
                    fid = owners.get(owner) or \
                        (await tab.send("DOM.describeNode", {"backendNodeId": owner}))["node"]["frameId"]
                    if targets is None:  # an out-of-process frame is its own target (no auto-attach needed)
                        infos = (await self.cdp.send("Target.getTargets"))["targetInfos"]
                        targets = {t["targetId"]: t["url"] for t in infos if t["type"] == "iframe"}
                    oopif = fid in targets
                    if oopif and VENDORS.search(targets[fid]):
                        continue
                    child = self.listed.pop((fid, oopif), None) or Tab(
                        self.cdp, fid, await self.cdp.attach(fid) if oopif else tab.sid, parent=tab, owner=owner,
                        oopif=oopif)
                    doc = await doc_of(child) if oopif else None
                    sub = await child.ax_tree()
                    self.listed[fid, oopif] = child
                    if VENDORS.search(_url(sub[0]) or ""):
                        continue
                    frames.append({"frame": fid, "owner": owner, "parent": key, "oopif": oopif, "doc": doc})
                    trees[key, owner] = (len(frames), sub)
                    tabs.append((iframe_line(node, sub), child))
                    queue.append((len(frames), child, sub))
        return frames, trees, tabs

    async def listed_frames(self):
        """[(`- iframe` line, Tab)] of the frames `snapshot` would list now; none, and no AX read (it stalls a big
        page, TELLS B14), when the page shows no frame (FRAMES_SEEN_JS)."""
        if not await self.tab.read(FRAMES_SEEN_JS, "", 0):
            return []
        return (await self.read_frames((await self.tab.send("Accessibility.getFullAXTree"))["nodes"]))[2]

    # ---- observe ------------------------------------------------------------------------------------------------
    async def cmd_snapshot(self):
        # Each document's identity is read before its AX tree: a load in between makes the refs stale, never wrong.
        doc = await doc_of(self.tab)
        nodes = (await self.tab.send("Accessibility.getFullAXTree"))["nodes"]
        self.url, title = await self.tab.location()
        if not self.url:
            raise Fail(NO_PAGE, shot=False)
        frames, trees, tabs = await self.read_frames(nodes)
        self.state["snapshot"] = {"targetId": self.tab.target_id, "doc": doc}
        if frames:
            self.state["snapshot"]["frames"] = frames
        shown = await self.tab.on_screen(ids) if (ids := modal_ids(nodes)) else set()
        rows = await self.tab.rows() if {n.get("role", {}).get("value") for n in nodes} & GRIDS else {}
        self.lines.append(format_snapshot(nodes, self.url, title, all_nodes=self.args.all, max_chars=self.args.max,
                                         find=self.args.find, on_screen=shown, frames=trees, rows=rows))
        await self.check_challenge([tab for _, tab in tabs])

    async def cmd_text(self):
        """The page's text, then each listed frame's under its `- iframe` line (none for a frame with no text). With a
        ref, that node's text alone (#116), read in its own frame's document. The ref is checked after the read: a load
        before or during it makes the ref stale, so the text of a node in another document is never printed. A node the
        page removed reads as null and is a stale ref too."""
        self.url, _ = await self.tab.location()
        if not self.url:
            raise Fail(NO_PAGE, shot=False)
        if (ref := self.args.ref) is not None:
            text = await self.on_ref((await self.ref_tab(ref)).call(ref.node, SUBTREE_TEXT_JS))
            await self.check_ref()
            if text is None:
                raise Fail("stale ref, run snapshot")
        else:
            parts = [await self.tab.read(TEXT_JS, "")]
            for line, tab in await self.listed_frames():
                if inner := await tab.read(TEXT_JS, "", 0):
                    parts += [line, inner]
            text = "\n".join(filter(None, parts))
        self.lines.append(text[:self.args.max])
        if len(text) > self.args.max:
            self.lines.append(f"… truncated ({len(text) - self.args.max} more chars; use --max)")

    async def cmd_screenshot(self):
        self.url, _ = await self.tab.location()
        path = Path(self.args.path or self.home / "shots" / f"{time.strftime('%Y%m%d-%H%M%S')}.png").expanduser()
        self.lines.append(str(await self.tab.screenshot(path)))

    async def cmd_wait(self):
        """Until the page's text or a listed frame's has the string (`--text`), or until none of them has it (`--gone`,
        #348). Text matches with any run of whitespace on either side counting as one space, as `snapshot` prints names
        (#273). Once the page's own text misses, frames are listed, then again as soon as FRAMES_SEEN_JS changes (a
        widget's iframe that comes late), and otherwise after max(1 s, 9 × the last listing's time) for what it cannot
        see (a frame inside a frame), so on a big page the AX reads take at most about a tenth of the wait. A page that
        cannot be read (between two documents, or held while a slow site's page is on its way: each read then takes the
        whole call timeout, #235) ends no wait, has no frames to read, nor a screenshot to take if the wait times out
        there. A listed frame that cannot be read ends no wait either. Only the option given is in `args`, so the action
        log's row of a wait names only that option.
        `--ref` with `--state` (#349): until the ref's AX node is in the state (`page.in_state`), as `snapshot` reads
        it. The ref is checked as an act checks it, before the wait and on each poll after the read, so a load during
        the wait makes it stale and no other document's node is taken for it. The AX tree is read at the start, then
        again only once 9 × the last read's time has passed, so the reads (TELLS B14) take at most about a tenth of the
        wait past the first. A read that would be the last before the timeout comes at the timeout instead, so a change
        just before it is seen and the timeout names the node's state then. A node the page hides is in no state; one
        that has left its document, or whose frame has gone, is a stale ref."""
        text, gone, ref, state = (getattr(self.args, k, None) for k in ("text", "gone", "ref", "state"))
        want, node = gone is None, None
        has = (f"(' ' + {TEXT_JS} + ' ').replace(/\\s+/g, ' ')"
               f".includes({json.dumps(text if want else gone)}.replace(/\\s+/g, ' '))")
        end, relist, frames, seen = time.monotonic() + self.args.timeout, 0.0, [], ""
        if ref is not None:
            await self.check_ref()
            tab = await self.ref_tab(ref)
        while True:
            if ref is not None:
                if time.monotonic() >= relist:
                    start = time.monotonic()
                    node = await self.on_ref(tab.ax_node(ref.node))
                    took = time.monotonic() - start
                    relist = start + 10 * took if start + 20 * took <= end else end
                await self.check_ref()
                found = node is not None and in_state(node, state)
            elif (found := await self.tab.read(has, None, 0)) is False:
                shown, start = await self.tab.read(FRAMES_SEEN_JS, "", 0), time.monotonic()
                if shown != seen or start >= relist:
                    frames, seen = await self.listed_frames(), shown
                    relist = time.monotonic() + max(1, 9 * (time.monotonic() - start))
                found = any([await tab.read(has, not want, 0) for _, tab in frames])
            if found == want:
                break
            if time.monotonic() > end:
                why = (f"{ref} not {state}" if ref is not None else
                       f"text {text!r} not on the page" if want else f'"{gone}" still on the page')
                now = f"; now: {node_line(node) if node else 'hidden'}" if ref is not None else ""
                raise Fail(f"timeout: {why} after {self.args.timeout:g} s{now}", shot=found is not None)
            await asyncio.sleep(0.3)
        self.url, title = await self.tab.location()
        self.lines.append(f"url={self.url} title={title}")

    # ---- act ----------------------------------------------------------------------------------------------------
    async def cmd_open(self):
        async def go():
            # transitionType=typed is load-bearing: link/address_bar drop Sec-Fetch-User (TELLS B8, t_abx "nav headers")
            r = await self.tab.send("Page.navigate", {"url": self.args.url, "transitionType": "typed"}, timeout=30)
            if self.unready:  # unreadied, the new page would start hidden, its window 0x0 (#289, TELLS A12)
                await self.ready_tab()
            # ERR_HTTP_RESPONSE_CODE_FAILURE: an error status with an empty body, shown as Chrome's own error page;
            # it loaded, and the act's status check reports it (and backs off on 429/503). isDownload (with
            # ERR_ABORTED): Chrome saves the URL as a file and the tab keeps its page; the act reports it (#290)
            if r.get("errorText") not in (None, "", "net::ERR_HTTP_RESPONSE_CODE_FAILURE") and not r.get("isDownload"):
                raise Fail(f"navigation failed: {r['errorText']}")
            await self.settle(max_s=20)
        await self.act("open", go, pace.domain_of(self.args.url))

    async def cmd_click(self):
        t = self.args.target
        if isinstance(t, Ref):
            await self.check_ref()
        elif not (0 <= t[0] < (v := await self.tab.viewport())[0] and 0 <= t[1] < v[1]):
            raise Fail(f"point {t[0]:g},{t[1]:g} is outside the viewport ({v[0]:g}x{v[1]:g})")

        async def go():
            await (self.click_ref(t) if isinstance(t, Ref) else self.tab.click_at(*t))
            await self.settle(nav_s=1.5)
        await self.act("act", go)

    async def cmd_hover(self):
        await self.check_ref()

        async def go():
            ref = self.args.ref
            await self.on_ref((await self.ref_tab(ref)).hover_node(ref.node))
            self.state["hovered"] = list(self.tab.mouse)
            await self.settle()  # a menu that opens on hover (maybe after a delay) is in the page before we return
        await self.act("act", go)

    async def cmd_drag(self):
        """Press the ref as `click` would, move with the button held, release (#347): over `--to`'s ref at its
        `drop_point`, read once the source is in view, or `--by` px from the press, which comes from a part of the
        source that leaves room for it. A source the page made an HTML5 drag source is refused before any input. A drop
        point off screen or on a target that is covered is refused before the press. A drag Chrome takes over as its
        own (on a link, an image or selected text: the page gets a pointercancel, no release) fails after it."""
        await self.check_ref()
        ref, to, by = self.args.ref, self.args.to, self.args.by
        el = await self.ref_tab(ref)
        if await self.on_ref(el.call(ref.node, HTML5_DRAG_JS)):
            raise Fail("drag: this page uses HTML5 drag-and-drop, which abx does not drive")
        target = await self.ref_tab(to) if to is not None else None

        async def drop(x, y):
            if target is not None:
                try:
                    return await target.drop_point(to.node)
                except NotClickable as e:
                    raise Fail(f"drag: the drop target {to} is not clickable ({e}); nothing was pressed")
            vw, vh = (await self.tab.viewport())[:2]
            ex, ey = x + by[0], y + by[1]
            if not (0 <= ex < vw and 0 <= ey < vh):
                raise Fail(f"drag: the drop point {ex:g},{ey:g} is outside the viewport ({vw:g}x{vh:g}); "
                           f"nothing was pressed")
            return ex, ey

        async def go():
            await self.on_ref(el.eval(DRAG_WATCH_JS))
            await self.on_ref(el.click_node(ref.node, then=lambda x, y: self.tab.drag(x, y, drop), room=by))
            if await el.read(DRAG_TAKEN_JS, False, 0):
                raise Fail("drag: Chrome took the drag over as its own (a link, an image or selected text is under "
                           "the pointer), so the page got no release; drag from another part of the element")
            await self.settle(nav_s=1.5)
        await self.act("act", go)

    async def cmd_type(self):
        await self.check_ref()
        ref = self.args.ref
        el = await self.ref_tab(ref)
        if why := await self.on_ref(el.call(ref.node, NO_TEXT_JS)):
            raise Fail(f"cannot type into {ref} ({why})")

        async def go():
            parts = await self.on_ref(el.date_parts(ref.node))
            if (part := await self.on_ref(el.first_part(ref.node, parts))) is None:
                raise Fail(f"cannot type into {ref} (date or time field shows no part)")
            await self.on_ref(el.click_node(part, text=False))  # keys need a focusable element, not its text
            for _ in range(10):  # an icon may focus its field a moment after the click (a timer, an animation)
                if not (where := await self.on_ref(el.call(ref.node, FOCUS_JS))):
                    break
                await asyncio.sleep(0.05)
            if where:
                raise Fail(f"nothing typed (focus is on {where})")
            if self.args.clear:
                await self.tab.keys(human.clear_key_events())
            elif chord := await self.on_ref(el.call(ref.node, END_KEY_JS)):
                await self.tab.keys(human.press_key_events(chord))
            stuck = await self.on_ref(el.call(ref.node, CHIP_CARET_JS))
            await self.on_ref(self.type_parts(el, parts) if parts else self.tab.type_text(self.args.text))
            if stuck is not None and stuck == await self.on_ref(el.call(ref.node, CHIP_CARET_JS)):
                raise Fail("nothing typed (focus is on a part of the field that takes no text)")
            if self.args.settle:
                await self.settle(nav_s=1.5)
        await self.act("act", go)

    async def type_parts(self, el, parts):
        """Type the text into a date or time <input> from its focused part (`parts`: its parts in order). Chrome
        leaves a part by itself only once it is full, so a Year took "2029 10" as 202910 (#311): at a run of
        characters that are not letters or digits, if the part that kept the last letter or digit still has focus,
        ArrowRight moves to the next part, unless a letter follows a name that part shows (the m of "a.m."). A number
        part drops letters, so the "Week" of "Week 05" moves nothing. Each part must then show what it took: the
        number its digits make after any letters it dropped, or a name its letters begin. An Hours part with AM/PM
        shows the hour 13 as 1 PM and 0 as 12 AM. The input must then have a value: Chrome keeps none for February 31
        or while a part is empty."""
        def shows_name(part):
            return bool(part[2]) and not part[2].isdecimal()

        ref, text = self.args.ref, self.args.text
        took, last = {}, None  # part index -> the letters and digits typed into it; the part that kept the last one
        at, shown = await el.call(parts[0], PARTS_JS)
        for i, ch in enumerate(text):
            if not ch.isalnum():
                await self.tab.type_text(ch)
                continue
            if at == last and not text[i - 1].isalnum() and (ch.isdecimal() or not shows_name(shown[at])):
                await self.tab.keys(human.press_key_events("ArrowRight"))
                if (at := (await el.call(parts[0], PARTS_JS))[0]) == last:
                    raise Fail(f'{ref} has no part after {shown[last][0]} for "{text[i:]}"')
            if at < 0:
                raise Fail(f'no part of {ref} has focus (typed "{text[:i]}")')
            await self.tab.type_text(ch)
            took[at] = took.get(at, "") + ch
            now, shown = await el.call(parts[0], PARTS_JS)
            if ch.isdecimal() or shows_name(shown[at]):
                last = at
            at = now
        pm = any(name == "AM/PM" and value == "2" for name, value, _ in shown)
        for at, typed in took.items():
            name, value, said = shown[at]
            if digits := re.fullmatch(r"[^\W\d_]*(\d+)", typed):
                fits = value is not None and int(digits[1]) in (
                    {int(value), int(value) % 12 + 12 * pm} if name == "Hours" else {int(value)})
            else:
                fits = typed.isalpha() and (said or "").casefold().startswith(typed.casefold())
            if not fits:
                raise Fail(f'the {name} part of {ref} shows "{said or ""}" after "{typed}" was typed into it')
        if took and await el.call(ref.node, BAD_INPUT_JS):
            raise Fail(f'{ref} has no value after "{text}" (a part is empty, or the parts name no real date)')

    async def cmd_select(self):
        """Like a keyboard user: click the dropdown (focus; on macOS this opens its menu, which CDP keys can't drive),
        type the option's text until type-ahead selects it, click again to close the menu. Never set from script."""
        await self.check_ref()
        ref = self.args.ref
        el = await self.ref_tab(ref)  # the select's frame; keys still go to the page, which routes them to the focus
        info = await self.on_ref(el.call(ref.node, SELECT_JS))
        if isinstance(info, str):
            raise Fail(f"cannot select ({info})")
        try:
            i = pick_option(info["options"], self.args.option)
        except ValueError as e:
            raise Fail(str(e))
        label = " ".join(info["options"][i][0].split())
        typed = re.match(r"[ -~]*", label).group()  # type-ahead matches a prefix: the US-keyboard part will do
        if info["selected"] != i and not typed:
            raise Fail(f"cannot select {label!r} by typing: it does not start with a US-keyboard character")

        async def go():
            done = f'selected: "{label}"'  # what to report
            if info["selected"] != i:
                await self.click_ref(ref)
                keys, moved = 0, False  # keys sent so far; whether one was seen to select another option

                async def selected():  # runs after each key
                    nonlocal keys, moved, done
                    keys += 1
                    try:
                        now = await el.call(ref.node, SELECTED_JS, {"value": i})
                    except CDPError:
                        # The select went with its document. If nothing else was seen selected and these keys can
                        # select only the wanted option, its change handler likely navigated (a jump menu); but a page
                        # can also navigate on a key alone with nothing selected, so never claim it was.
                        if moved or type_ahead_target(info["options"], info["selected"], typed[:keys]) != i:
                            raise
                        done = (f'not read back: the page changed after typing "{typed[:keys]}", which can select '
                                f'only "{label}" here; snapshot to check')
                        return True
                    if now is None:  # a change handler replaced the select; more keys would go to the page
                        raise Fail("the page replaced the dropdown while selecting; run snapshot")
                    moved = moved or now != info["selected"]
                    return now == i

                try:
                    reached = await self.tab.type_text(typed, until=selected)
                    if not reached:
                        # A lone or repeated character jumps to the next option starting with it ("11" selects 1, then
                        # 10): once type-ahead forgets the text (1 s), press the first character again for each such option.
                        await asyncio.sleep(self.tab.rng.uniform(1.2, 1.6))
                        n = sum(o.split()[0][0].lower() == typed[0].lower() for o, _ in info["options"] if o.split())
                        reached = await self.tab.type_text(typed[0] * n, until=selected)
                except CDPError:
                    # an option passed on the way ran a change handler that navigated (a jump menu)
                    raise Fail(f"the page changed while selecting (now {(await self.tab.location())[0]}); run snapshot")
                finally:
                    if await el.expanded(ref.node):
                        await self.click_ref(ref)
                if not reached:
                    now = info["options"][await el.call(ref.node, SELECTED_JS)][0]
                    raise Fail(f"could not select {label!r} by typing (selected: {now!r})")
            self.lines.append(done)
            await self.settle(nav_s=1.5)
        await self.act("act", go)

    async def cmd_press(self):
        async def go():
            await self.tab.keys(human.press_key_events(self.args.key))
            await self.settle(nav_s=1.5)
        await self.act("act", go)

    async def cmd_scroll(self):
        """Wheel where `hover` left the pointer on this document if a wheel there scrolls a pane that holds no focused
        number field, so a list in its own pane scrolls (#288); else from mid-page, never where a click left it (a
        sidebar item, a focused number field that steps on a wheel)."""
        async def go():
            if (self.tab.new_doc or list(self.tab.mouse or ()) != self.state.get("hovered")
                    or await self.tab.off_pane(*self.tab.mouse)):
                await self.tab.move_to(*human.initial_pointer(*(await self.tab.viewport())[:2], self.tab.rng))
            await self.tab.wheel(self.args.px if self.args.direction == "down" else -self.args.px)
            await asyncio.sleep(0.3)
        await self.act("act", go)

    async def cmd_upload(self):
        """Click the ref like a person; the chooser it opens is intercepted (no native dialog) and answered with the
        files, so the page sees a trusted click, then input/change on the input Chrome names (DECISIONS.md D-8).
        Page is already enabled by the act (#11), which Page.fileChooserOpened needs; it stays on for dialogs."""
        await self.check_ref()
        ref, files = self.args.ref, self.args.files
        el = await self.ref_tab(ref)
        if el.root().oopif:  # an out-of-process frame's session, where Page is not enabled: no chooser event comes
            raise Fail("upload inside a cross-site iframe is not supported")

        async def go():
            await el.send("Page.setInterceptFileChooserDialog", {"enabled": True})
            try:
                await self.click_ref(ref, file_ok=True)
                chooser = await el.event("Page.fileChooserOpened", timeout=3)
                if chooser is None:
                    raise Fail("no file chooser opened; upload needs the file input, or the button/label that opens it")
                if chooser["mode"] == "selectSingle" and len(files) > 1:
                    raise Fail(f"this input takes one file, got {len(files)}")
                if await el.call(chooser["backendNodeId"], "function() { return this.webkitdirectory }"):
                    raise Fail("this input takes a folder; upload sends files only")  # Chrome drops files there
                await asyncio.sleep(self.tab.rng.uniform(1.0, 3.0))  # a person picking the file in the dialog
                await el.send("DOM.setFileInputFiles", {"files": files, "backendNodeId": chooser["backendNodeId"]})
            finally:
                await el.send("Page.setInterceptFileChooserDialog", {"enabled": False})
            self.lines.append("uploaded: " + ", ".join(Path(f).name for f in files))
            await self.settle(nav_s=1.5)
        await self.act("act", go)

    async def cmd_back(self):
        """Load the previous page in the tab's history, paced on its page's domain (#275). The entry is read again
        after the pacing wait: a page may add entries meanwhile (R106-1), and one that navigates or goes back on its own
        can leave no previous entry, so nothing loads. With no previous page, `back` closes an adopted tab instead
        (#106). Chrome answers Page.navigateToHistoryEntry when it takes the back, but the page being left stays live,
        calm and complete until the back commits: Chrome first runs every frame's beforeunload (a cross-site iframe's
        can take seconds while this page answers), then waits for the server (#171). So when settle stops on the page
        being left while a back to another URL is still pending, wait until the page no longer answers as the document
        and URL it was (a read that fails: the document is gone) or Chrome's history no longer shows the URL the back
        goes to (Chrome dropped the back, as when the previous page answers 204; or the back committed and a
        single-page app's popstate handler put back the URL it left), then delete the first settle's note, which was
        about the page left, and settle again. If the back is still pending 10 s after it started, back says it is
        still on its way and reports the page being left with that note. A back to an entry with the same URL (one the
        page pushed, or an iframe's) prints the same url= either way and may change nothing the page shows, so it never
        waits; nor does a back from a page abx could not read (still loading or crashed, #334)."""
        if not (entry := await self.previous_entry()):
            return await self.close_to_opener()

        async def go():
            left = None if self.unready else await self.tab.read(ENTRY_JS, None, 0)
            if not (now := await self.previous_entry()):
                raise Fail("no previous page in this tab")

            async def pending():
                if await self.tab.read(ENTRY_JS, None, 0) != left:
                    return False
                h = await self.tab.send("Page.getNavigationHistory")
                return h["entries"][h["currentIndex"]]["url"] == now["url"]
            await self.tab.send("Page.navigateToHistoryEntry", {"entryId": now["id"]})
            if self.unready:
                await self.ready_tab()
            end = time.monotonic() + 10
            note = await self.settle()
            if left and left[1] != now["url"] and await pending():
                while time.monotonic() < end:
                    await asyncio.sleep(0.2)
                    if not await pending():
                        if note:
                            self.lines.remove(note)
                        return await self.settle()
                self.lines.append(f"back: still on its way to {now['url']}; run abx snapshot in a moment before you "
                                  f"act (another back now goes one page further back)")
        await self.act("act", go, pace.domain_of(entry["url"]))

    async def previous_entry(self):
        """The entry before the current one in the tab's history, None at the oldest."""
        h = await self.tab.send("Page.getNavigationHistory")
        return h["entries"][h["currentIndex"] - 1] if h["currentIndex"] > 0 else None

    async def close_to_opener(self):
        """No previous page in this tab: if the tab that opened it is still open, close this one as a person would
        (Cmd+W: its beforeunload runs first) and continue there (#106). abx only adopts tabs its own tab opened, so the
        opener is the agent's; the agent's own window has no opener and is never closed. A tab still open after the wait
        (the page asked "Leave site?", or it is slow to close) is the user's call: exit 3, still on this tab; if it
        closes after all, the next command continues in the opener (#146). Not paced: closing sends nothing to the
        site beyond what the page itself does on leaving."""
        infos = (await self.cdp.send("Target.getTargets"))["targetInfos"]
        opener = next((t.get("openerId") for t in infos if t["targetId"] == self.tab.target_id), None)
        if not any(t["targetId"] == opener and t["type"] == "page" for t in infos):
            raise Fail("no previous page in this tab")
        closed, front = (await self.tab.location())[0] or self.state.get("url", "?"), chrome.frontmost()
        try:
            # Page.close runs the page's beforeunload first, as Cmd+W does; a browser-side close skips it (V106-1)
            await self.tab.send("Page.close")
            gone = await self.target_gone(self.tab.target_id)
        finally:
            chrome.restore_front(front, self.port)
        if not gone:
            self.url = closed
            raise Fail(f'this tab did not close: it asks before leaving ("Leave site?"), or it is slow to close — ask '
                       f'the user to check the "{self.agent}" window, then continue', 3, shot=False)
        self.lines.append(f"closed tab: {closed}")
        await self.switch_to(opener, announce=False)
        self.url, title = await self.tab.location()
        self.lines.append(f"url={self.url} title={title}")

    async def target_gone(self, tid, wait_s=2.0):
        for _ in range(int(wait_s / 0.1)):
            if all(t["targetId"] != tid for t in (await self.cdp.send("Target.getTargets"))["targetInfos"]):
                return True
            await asyncio.sleep(0.1)
        return False


def log_row(run, line1, t0):
    args = {k: str(v) if isinstance(v, Ref) else v for k, v in vars(run.args).items()
            if k not in ("command", "profile")}
    if run.args.command == "type":
        args["text"] = f"<{len(args['text'])} chars>"
    row = {"ts": t0, "agent": run.agent, "command": run.args.command, "args": args,
           "domain": run.domain or pace.domain_of(run.url), "waited_s": round(run.waited, 3), "cap": run.pacer.cap,
           "duration_s": round(time.time() - t0, 3), "result": line1, "url": run.url, "status": run.status}
    path = run.home / "runs" / time.strftime("%Y-%m-%d") / "actions.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(row) + "\n")


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    if args.command == "wait" and hasattr(args, "ref") != hasattr(args, "state"):
        p.error("wait: --ref goes with --state, and --state with --ref")
    if sys.platform != "darwin":  # launch and focus restore use open/lsappinfo/lsof/JXA (#24)
        print(f"error: abx supports macOS only (this is {sys.platform}); see issue #24")
        sys.exit(1)
    try:
        t0, run = time.time(), Run(args, os.environ)
    except Fail as e:  # bad profile settings: a usage error, Chrome untouched
        print(f"error: {e}")
        sys.exit(e.code)
    run.state_path.parent.mkdir(parents=True, exist_ok=True)
    with open(run.state_path.with_suffix(".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)  # one command at a time per agent

        async def go():
            try:
                return await run.main()
            finally:
                await run.close()
        out, code = asyncio.run(go())
    # half an emoji the page cut off (a lone surrogate) has no UTF-8 form: it prints as \ud83d instead of raising (#163)
    print("\n".join(out).encode(errors="backslashreplace").decode())
    log_row(run, out[0], t0)
    sys.exit(code)
