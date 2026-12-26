#!/usr/bin/env python3
"""Integration test: real `abx` commands against the local probe page on a throwaway Chrome.

DESIGN-abx.md v2.1 "Tests -> Integration". Run from the project root:

    uv run --project abx python stealth-check/t_abx.py [--out DIR]

- Three environment variables let two runs share one machine (defaults in brackets):
  ABX_IT_CDP_PORT [9335] is the throwaway Chrome's CDP port; ABX_IT_WEB_PORT [8771] is the first of the local server
  ports (the run uses it and up to six above it); ABX_IT_BASE [$TMPDIR/abx-it] is the scratch folder for runs.
  The run refuses 9222/9333/9334, a CDP port inside its own web-port range, and a scratch folder inside a real profile.
- Starts stealth-check/server.py on 127.0.0.1:ABX_IT_WEB_PORT (the page POSTs its own measurements to the probe log; the
  server logs every GET's request headers to headers.jsonl, for the B8 navigation-header checks).
- Starts NO Chrome itself: the first `abx open` must launch one (ABX_PORT=ABX_IT_CDP_PORT, ABX_PROFILE/ABX_HOME in the
  scratch folder, ABX_PACE=0, ABX_AGENT=it). Never touches 9222/9333/9334 or any real profile.
- Every abx command is `uv run --project abx abx ...`; its argv, exit code, stdout, stderr go to transcript.txt.
- Prints one `PASS|FAIL|NOT-EXERCISED|INFO <check> — detail` line per check, then a SUMMARY line with the counts;
  exit 1 if any gating check fails, 2 on setup error. NOT-EXERCISED (focus/front-app checks on a locked screen, where
  Chrome cannot come forward) never counts as a pass and does not by itself set exit 1.
- Each ALL_CHECKS name that no line reported (the run never reached its check) gets a FAIL line at the end, also on a
  locked screen.
- B6 (focus/blur at command boundaries) is printed as INFO, never gating (DESIGN: "measured and reported").
- Kills the Chrome it caused (matched by the throwaway profile path) and the server on exit.
- Talks to the test Chrome (`/json/*` and its websockets) and the probe server directly, never through a proxy (#307).
"""
import argparse
import http.server
import json
import math
import os
import re
import shutil
import signal
import socket
import statistics
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from contextlib import suppress
from pathlib import Path

from abx import chrome, pace

ROOT = Path(__file__).resolve().parents[1]
SC = ROOT / "stealth-check"
ABX = ROOT / "abx"
SCRATCH = Path(os.environ.get("ABX_IT_BASE", Path(tempfile.gettempdir()) / "abx-it"))
CDP_PORT = int(os.environ.get("ABX_IT_CDP_PORT", "9335"))
WEB_PORT = int(os.environ.get("ABX_IT_WEB_PORT", "8771"))
BASE = f"http://127.0.0.1:{WEB_PORT}"
POPUP_BASE = f"http://localhost:{WEB_PORT}"
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))
AGENT = "it"
FORBIDDEN_PORTS = {9222, 9333, 9334}

ap = argparse.ArgumentParser()
ap.add_argument("--out", help="copy transcript, probe log, results here (e.g. evidence/03-verify-r1/)")
args = ap.parse_args()
# Refuse before writing anything: a forbidden CDP port, or a scratch folder inside a real Chrome profile
assert CDP_PORT not in FORBIDDEN_PORTS and not WEB_PORT <= CDP_PORT <= WEB_PORT + 6, f"refusing CDP port {CDP_PORT}"
assert not any(p in (Path("~/.agent-chrome").expanduser(), chrome.DEFAULT_DATA_DIR) for p in (SCRATCH.resolve(), *SCRATCH.resolve().parents)), "ABX_IT_BASE is inside a real profile"

RUN = SCRATCH / time.strftime("run-%Y%m%d-%H%M%S")
PROFILE = RUN / "profile"
HOME = RUN / "home"
LOG = RUN / "probe.jsonl"
HDRLOG = RUN / "headers.jsonl"
TRANSCRIPT = RUN / "transcript.txt"
DOWNLOADS = RUN / "downloads"
for d in (PROFILE, HOME):
    d.mkdir(parents=True, exist_ok=True)
# #290: Chrome reads the profile's Preferences at launch, so the throwaway Chrome saves downloads here, never ~/Downloads
# #149: it allows popups on POPUP_BASE alone (the #34 page's late tab): a BASE page's tab needs the click's activation
for d in (PROFILE / "Default", DOWNLOADS):
    d.mkdir(parents=True, exist_ok=True)
(PROFILE / "Default" / "Preferences").write_text(json.dumps(
    {"download": {"default_directory": str(DOWNLOADS), "prompt_for_download": False},
     "profile": {"content_settings": {"exceptions": {"popups": {f"{POPUP_BASE},*": {"setting": 1}}}}}}))
LOG.touch()
HDRLOG.touch()

ENV = dict(os.environ, ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0",
           ABX_AGENT=AGENT)

# ---------------------------------------------------------------------------------------------------------------
RESULTS = []  # (status, name, detail, design)


def check(name, ok, detail="", design="", gating=True, locked_out=False):
    # Focus checks pass vacuously while the screen is locked (Chrome can't come forward): not exercised, never a pass.
    # `locked_out`: the lock kept the check's precondition from holding (#233: a hidden window prerenders nothing).
    if gating and PRE_FRONT.get("bundle") == "com.apple.loginwindow" and (
            locked_out or name.startswith("focus:") or "frontmost" in name):
        ok, status, detail = False, "NOT-EXERCISED", f"screen locked (frontmost=loginwindow); {detail}"
    else:
        status = ("PASS" if ok else "FAIL") if gating else "INFO"
    record(status, name, detail, design)
    return ok


def record(status, name, detail, design):
    RESULTS.append((status, name, str(detail), design))
    print(f"{status} {name} — {detail}" + (f"  [{design}]" if design else ""), flush=True)


def fail_unreported():
    reported = {name for _, name, *_ in RESULTS}
    for name in ALL_CHECKS:
        if name not in reported:
            record("FAIL", name, "not reported: nothing in the run checked it", "#270")


def exit_code(results):
    return 1 if any(st == "FAIL" for st, *_ in results) else 0


def summary(results, rc):
    n = {k: sum(1 for st, *_ in results if st == k) for k in ("PASS", "FAIL", "NOT-EXERCISED", "INFO")}
    return f"SUMMARY: {n['PASS']} PASS, {n['FAIL']} FAIL, {n['NOT-EXERCISED']} not exercised, {n['INFO']} INFO; exit {rc}"


def port_open(port):
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


# ---- focus monitor (lsappinfo), as in t_focus2.py ---------------------------------------------------------------
def chrome_main_pid():
    out = subprocess.run(["pgrep", "-f", f"MacOS/Google Chrome --.*user-data-dir={PROFILE}"], capture_output=True,
                         text=True).stdout.split()
    return int(out[0]) if out else None


SAMPLES = []  # (t, front_pid, chrome_pid)
_stop = threading.Event()


def monitor():
    cp = None
    while not _stop.is_set():
        cp = cp or chrome_main_pid()
        fp, _ = chrome.frontmost()
        SAMPLES.append((time.time(), fp, cp))
        time.sleep(0.1)


# ---- abx runner -------------------------------------------------------------------------------------------------
class R:
    def __init__(self, argv, code, out, err, t0, t1):
        self.argv, self.code, self.out, self.err, self.t0, self.t1 = argv, code, out, err, t0, t1

    @property
    def line1(self):
        return self.out.split("\n", 1)[0].strip()

    @property
    def secs(self):
        return self.t1 - self.t0


CMDS = []


PRE_FRONT = {"pid": None, "bundle": None}  # app that was frontmost before launch (set in run_checks)
HARNESS_RESTORES = []  # times the harness, not abx, gave the front back to that app


def restore_front_if_chrome():
    """Harness precondition (as t_focus2.py): Chrome must not already be frontmost when a command starts,
    otherwise a steal by that command is unobservable. Re-activates the pre-launch app if needed, by PID when it is
    the operator's Chrome (same bundle id as the test Chrome)."""
    cp = chrome_main_pid()
    if cp and chrome.frontmost()[0] == cp and PRE_FRONT["pid"]:
        HARNESS_RESTORES.append(time.time())
        subprocess.run(chrome.activate_cmd(PRE_FRONT["pid"], PRE_FRONT["bundle"]), capture_output=True)
        time.sleep(1.0)


def abx(*a, timeout=120, env=None):
    argv = ["uv", "run", "--project", str(ABX), "abx", *a]
    if CMDS:
        restore_front_if_chrome()
    t0 = time.time()
    try:
        p = subprocess.run(argv, env=env or ENV, capture_output=True, text=True, timeout=timeout, cwd=ROOT)
        code, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        code, out, err = -9, (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), \
            f"TIMEOUT after {timeout}s"
    t1 = time.time()
    r = R(a, code, out, err, t0, t1)
    CMDS.append(r)
    with TRANSCRIPT.open("a") as f:
        f.write(f"$ abx {' '.join(repr(x) if ' ' in x else x for x in a)}\n[exit {code}] [{t1 - t0:.2f}s] "
                f"[t0={t0:.3f}]\n--- stdout\n{out}--- stderr\n{err}\n")
    return r


# ---- probe log ----------------------------------------------------------------------------------------------------
def lines():
    res = []
    for ln in LOG.read_text().splitlines():
        try:
            res.append(json.loads(ln))
        except ValueError:
            pass
    return res


def latest_per_page():
    """Latest snapshot per page load (pid). Fields in `x` are cumulative per load."""
    best = {}
    for l in lines():
        if "pid" not in l:
            continue
        if l["pid"] not in best or l["wall"] >= best[l["pid"]]["wall"]:
            best[l["pid"]] = l
    return list(best.values())


def in_window(items, r, pad_ms=300):
    return [i for i in items if r.t0 * 1000 <= i.get("wall", 0) <= r.t1 * 1000 + pad_ms]


def clicks_in(r):
    return [dict(c, page=l["page"]) for l in latest_per_page() for c in in_window(l["x"]["clicks"], r)]


def keys_in(r):
    out = []
    for l in latest_per_page():
        out += in_window(l["x"]["keys"], r)
    return sorted(out, key=lambda k: k["t"])


def wait_for(fn, timeout=5.0):
    end = time.time() + timeout
    while True:
        v = fn()
        if v or time.time() > end:
            return v
        time.sleep(0.25)


def page_line(page_name, tag=None):
    ls = [l for l in latest_per_page() if l.get("page", "").endswith(page_name) and (tag is None or l["tag"] == tag)]
    return max(ls, key=lambda l: l["wall"]) if ls else None


# ---- request headers (B8) ---------------------------------------------------------------------------------------
def doc_request(path):
    """Header list [[name, value], ...] (order as sent) of the first GET for `path`, or None."""
    for ln in HDRLOG.read_text().splitlines():
        with suppress(ValueError):
            rec = json.loads(ln)
            if rec.get("path") == path:
                return rec["headers"]
    return None


def hget(headers, name):
    return next((v for k, v in headers or [] if k.lower() == name.lower()), None)


def nav_profile(headers):
    return {k: hget(headers, k) for k in ("Sec-Fetch-Site", "Sec-Fetch-Mode", "Sec-Fetch-Dest", "Sec-Fetch-User",
                                          "Upgrade-Insecure-Requests", "Referer")}


def nav_headers_checks():
    """B8: `abx open` must look like a typed URL; `abx click` on a link like a person's link click."""
    typed = {"Sec-Fetch-Site": "none", "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Dest": "document",
             "Sec-Fetch-User": "?1", "Upgrade-Insecure-Requests": "1", "Referer": None}
    opened = doc_request("/index.html?tag=it")
    check("nav headers: open sends the typed-URL profile (Sec-Fetch-Site none, User ?1, no Referer)",
          opened is not None and nav_profile(opened) == typed,
          f"open={nav_profile(opened) if opened else None} want={typed}", "B8 hdr.fetch_meta (Fetch Metadata: user-typed)")
    clicks = {"/page2.html?tag=p2": BASE + "/index.html?tag=it",       # target=_blank link (new tab)
              "/index.html?tag=p2link": BASE + "/page2.html?tag=p2"}   # same-tab link
    got = {p: doc_request(p) for p in clicks}
    bad = {p: nav_profile(h) if h else None for p, h in got.items()
           if not h or nav_profile(h) != dict(typed, **{"Sec-Fetch-Site": "same-origin", "Referer": clicks[p]})}
    check("nav headers: link click sends the link profile (same-origin, User ?1, Referer = page clicked on)",
          not bad, f"mismatched={bad}", "B8 beh.nav.referer_broken")
    names = lambda h: [k.lower() for k, _ in h or [] if k.lower() != "referer"]
    same = opened is not None and all(h and names(h) == names(opened) for h in got.values())
    check("nav headers: open and link click send the same header names in the same order, apart from Referer",
          same, f"open={names(opened)} clicks={[names(h) for h in got.values()]}",
          "B8 hdr.fetch_meta: same network stack for open and click")
    for label, h in [("open", opened)] + list(got.items()):
        check(f"nav headers (raw): {label}", True, json.dumps(h), "B8 evidence", gating=False)


# ---- snapshot parsing ----------------------------------------------------------------------------------------------
# #105: a line may carry a value and states between name and ref: `- textbox "Date" = "12/07/2026" (focused) [e17]`
REF = re.compile(r'^\s*- (\S+) "(.*?)"(?: = ".*?")?(?: \([a-z, ]+\))? \[(e\d+)\](?: -> (\S+))?\s*$')


def refs(out):
    return [m.groups() for m in (REF.match(l) for l in out.splitlines()) if m]


def ref(out, role, name):
    for ro, na, rf, _ in refs(out):
        if ro == role and na == name:
            return rf
    return None


def link_url(out, name):
    for ro, na, rf, u in refs(out):
        if ro == "link" and na == name:
            return u
    return None


# ---- PNG (issue #73, TELLS C14) --------------------------------------------------------------------------------------
def png_size(path):
    """(width, height) from the IHDR chunk."""
    return struct.unpack(">II", Path(path).read_bytes()[16:24])


# ================================================================================================================
def main():
    if port_open(CDP_PORT):
        print(f"SETUP ERROR: port {CDP_PORT} already in use (stale Chrome?)", flush=True)
        return 2
    if port_open(WEB_PORT):
        print(f"SETUP ERROR: web port {WEB_PORT} already in use", flush=True)
        return 2
    srv = subprocess.Popen([sys.executable, str(SC / "server.py"), str(SC / "www"), str(LOG), str(WEB_PORT), str(HDRLOG)])
    try:
        for _ in range(50):
            try:
                DIRECT.open(BASE + "/index.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        threading.Thread(target=monitor, daemon=True).start()
        time.sleep(0.5)
        return run_checks()
    finally:
        _stop.set()
        subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
        if args.out:
            o = Path(args.out)
            o.mkdir(parents=True, exist_ok=True)
            shutil.copy(TRANSCRIPT if TRANSCRIPT.exists() else LOG, o / "transcript.txt")
            shutil.copy(LOG, o / "probe-abx.jsonl")
            shutil.copy(HDRLOG, o / "headers.jsonl")
            (o / "focus-samples.json").write_text(json.dumps(SAMPLES))
            (o / "results.json").write_text(json.dumps(RESULTS, indent=1))
        print(f"run dir: {RUN}")


ALL_CHECKS = [
    "launch: abx open launches Chrome and loads the probe page", "launch: frontmost app restored after launch",
    "launch: exact Chrome flags", "snapshot: header + refs + link urls", "snapshot: display:none honeypot not listed",
    "click: >=10 mousemoves before the click", "click: mousedown buttons==1, mouseup buttons==0, hold>=30ms",
    "click: act output ends with url=/title=", "type: value and keydowns == chars typed", "type: key code/keyCode set",
    "type: Shift around capitals and shifted symbols", "type: key timing sd > 5 ms (dwell, flight)",
    "type: field clicked before typing (no programmatic focus)", "type --clear empties the field", "press Enter fields",
    "honeypot: opacity-0 link refused", "honeypot: off-screen input refused", "honeypot: covered button refused",
    "scroll container: inner button clicked via wheel", "far target: page wheel-scrolled then clicked",
    "scroll command: wheel steps", "delayed render: wait --text", "delayed render: wait --text timeout -> exit 1",
    "new tab: target=_blank rel=noopener adopted", "new tab: act on adopted tab", "stale ref refused after navigation",
    "back", "settle: progressive page complete before snapshot", "text", "screenshot", "usage error exit 2",
    "challenge: block page -> exit 3 + handoff message", "challenge: multiplier bumped + screenshot",
    "action log: one JSON line per command, typed text redacted", "probe: webdriver false everywhere",
    "probe: no cdpNow/cdpEver", "probe: no untrusted input", "probe: no automation globals",
    "probe: no input while hidden/unfocused (B5)", "probe: no scroll without wheel (C7/C11)",
    "probe: every mousedown preceded by >=10 moves, buttons==1", "probe: never a mousemove at (0,0) (C10)",
    "focus: no focus steal during commands (lsappinfo)",
    "type: non-ASCII lands; one trusted keydown per char; insertText, no composition",
    "429: open reports backoff, logs status 429, holds the domain >= 120 s",
    "429: next act on that domain waits (announced), no early retry reaches the server",
    "probe: no headless traits (A4): GPU WebGL renderer, screen != 800x600, outer > inner, notifications consistent",
    "probe: iframe and worker agree with the main frame (A11)",
    "probe control: main frame tampered -> A11 disagreement reported",
    "probe: no foreign stack frames in hooked DOM APIs (B3)",
    "probe control: raw main-world Runtime.evaluate -> B3 foreign frame reported",
    "caps: third open under a 2/30s cap waits (announced on stderr), logged with waited_s and cap",
    "caps: the server sees the third request >= 30 s after the first",
    "StaticText: clicking a label's text clicks it (checkbox toggled)",
    "honeypot: covered StaticText refused", "honeypot: opacity-0 StaticText refused",
    "StaticText: clicking text directly under a shadow root clicks it",
    "StaticText: type on a text ref is refused (not an element), no click or keys",
    "click: refused behind a showModal() dialog, nothing clicked (#42)",
    "click: button inside the showModal() dialog still clicked (#42)",
    "click: element in an inert subtree refused, nothing clicked (#42)",
    "click: button in the topmost of two stacked modal dialogs still clicked (#42)",
    "click: button in the modal dialog under the topmost one refused, nothing clicked (#42)",
    "wait: tab the page opened during `wait --text` is adopted by the next command (#34)",
    "snapshot: field values and states shown (value, checked, mixed, expanded, disabled, focused), password masked (#105)",
    "snapshot: after type and click, the next snapshot shows the typed value and the ticked checkbox (#105)",
    "settle: carousel page (text rotating forever) settles fast on open and click",
    "settle: carousel open prints the `settle: cycling` line (#1)",
    "settle: same-length tenths ticker opens in < 4 s with no `settle:` line (#1, V3-1)",
    "snapshot: open dialog listed first, survives --max 2000",
    "snapshot: off-screen aria-modal drawer stays in the page; the open modal is listed first (#3, #40)",
    "snapshot: Headless-shaped (zero-area wrapper) closed drawer stays in the page; open modal listed first (#3 V5-1)",
    "select: option chosen by trusted keys, trusted input+change", "select: multi-word option via type-ahead",
    "select: unknown option refused, nothing changed",
    "back: no previous page in an adopted tab closes it, url= is its opener (#106)",
    "back: click in the opener after the close lands visible and focused (#106)",
    "back: closing an adopted tab runs its beforeunload first, as a person's close does (#106 V106-1)",
    "back: a tab kept open by \"Leave site?\" is handed to the user (exit 3), not reported closed (#106 V106-1)",
    "hover: menu items absent before hover", "hover: no press, CSS :hover menu listed after hover",
    "hover: click on CSS menu item lands", "hover: JS mouseenter menu listed after hover and item click lands",
    "frames: snapshot lists same-origin and cross-site (out-of-process) iframe content with frame refs",
    "frames: click lands in both iframes (trusted)",
    "frames: type lands in both iframes",
    "frames: captcha frame inside an iframe -> exit 3, its content not listed",
    "dialog: alert closed and reported", "dialog: confirm dismissed by default, text reported",
    "dialog: confirm --dialog accept", "dialog: prompt --dialog accept returns its default text",
    "dialog: open for a human-like time (page-measured >= 500 ms)",
    "cover: error names the backdrop's dialog and its close ref (#2)", "cover: that close ref closes the modal (#2)",
    "cover: link clickable once the modal is closed (#2)",
    "cover: aria-modal dialog beside a backdrop named with its close ref (#2)",
    "cover: aria-modal close ref closes it (#2)", "cover: link clickable once the aria-modal dialog is closed (#2)",
    "cover: pointer-events:none link keeps main's `covered by div`, the open modal is not named (#2 F1)",
    "nav headers: open sends the typed-URL profile (Sec-Fetch-Site none, User ?1, no Referer)",
    "nav headers: link click sends the link profile (same-origin, User ?1, Referer = page clicked on)",
    "nav headers: open and link click send the same header names in the same order, apart from Referer",
    "screenshot: PNG size == innerWidth x innerHeight (CSS px, C14)",
    "click x,y: point read off the screenshot lands on that button (C14)",
    "cut emoji in the page text: open, snapshot, text, click each print ok, exit 0, log one row; one click (#163)",
    "cut emoji in document.title: open, snapshot, text, click each print ok, exit 0, log one row; one click (#163)",
    "type: on a button refused before any click (`cannot type into <ref> (button)`), no click, no key (#164)",
    "type: into a disabled field refused, no click, no key reaches the page (#164)",
    "type: into a read-only field refused, no click, no key, value unchanged (#164)",
    "snapshot: a read-only field is marked (readonly) (#164)",
    "type: a ref whose click leaves focus on <body> is clicked once, then `nothing typed`, no key (#164)",
    "type: a focusable role=button div is clicked once, then `nothing typed (focus is on button)`, no key (#164)",
    "type: an icon that focuses its field 100 ms after the click: every key lands in that field, exit 0 (#164 V1)",
    "type: a focusable icon that focuses its field 100 ms after the click: every key lands in that field (#164 V1)",
    "type: a <button role=combobox> (custom select) is clicked once and its type-ahead gets the keys, exit 0 (#164 RV1)",
    "challenge: a block page where pacing is off (127.0.0.1, ABX_PACE=0), opened then snapshotted, hands off both times "
    "and leaves the multiplier at 1 (#166)",
    "challenge: a paced block page ([::1]) opened then snapshotted twice hands off all three times and counts once: "
    "pacing.json mult 2.0 (#166)",
    "frames: wait --text finds each iframe's click result, which only that iframe shows (#167)",
    "frames: wait --text finds an iframe the page adds 1.5 s after loading, and late text in another (#167)",
    "frames: text prints each iframe's text under its `- iframe` line, not in the page's text (#167)",
    "shadow: wait --text finds text an open shadow root renders 1.5 s after loading, a nested one's too (#167)",
    "shadow: text prints the open shadow roots' text, not their <style> or the text they replaced (#167)",
    "press: Meta+ArrowUp after `scroll down 2000` brings the page to the top (#169)",
    "press: Meta+ArrowLeft in a textarea moves the caret to the line start (#169)",
    "press: Meta+Enter shows the page keydown and keyup with metaKey, no keypress (#169)",
    "type: three runs of ` near me` into an input holding `San Francisco golf courses` each read back "
    "`San Francisco golf courses near me` (#170)",
    "type: three runs into a textarea and a contenteditable whose text fills the box each append at the end (#170)",
    "type: three runs of `0` into a number field holding 1234567 each read back 12345670, never stepped (#170)",
    "type: three runs into an ARIA combobox whose ArrowDown picks a suggestion each append, no suggestion picked (#170)",
    "type: `hello` then ` world` into one empty field reads back `hello world` (#170)",
    "type: three runs of ` ok` into right-to-left inputs (dir=rtl, CSS direction:rtl) each append after the text, "
    "not before it (#170)",
    "sticky: a row under the sticky header (after `scroll down 300`) is clicked after abx's own wheel, the press below "
    "the header (#174)",
    "sticky: a row under the fixed footer (fresh load) is clicked after abx's own wheel, the press above the footer "
    "(#174)",
    "sticky: a link in the footer band under a full-page backdrop is refused (`covered by div`) with no wheel and no "
    "mousedown (#174)",
    "snapshot: a date grid, a menu, a tree and <details> list their own lines with their states (disabled, selected, "
    "checked, expanded) (#178)",
    "snapshot: links named by aria-label keep their visible text on a line under them (#178)",
    "snapshot: after a click on a closed <details> summary the next snapshot shows it (expanded) (#178)",
    "strip: `Dec 8`, past the right edge of a 700 px overflow-x:auto strip inside the viewport, is clicked after abx "
    "wheels the strip sideways: the page shows `picked 8` and saw wheel input on x only (#182)",
    "strip: `Dec 25`, past the viewport's right edge, is clicked after a sideways wheel: the page shows `picked 25` and "
    "saw wheel input on x only (#182)",
    "strip: `Dec 3`, by then past the strip's left edge, is clicked after a leftward sideways wheel: the page shows "
    "`picked 3` (#182)",
    "strip: a button pushed off screen (left:-400px) with no scroller around it is refused (`off-screen`): no mousedown, "
    "no sideways wheel (#182)",
    "strip: a position:fixed menu item inside the strip, shown past its edge, is clicked with no sideways wheel (#182)",
    "topbar: ten clicks alternating between two links 12-32 px below the viewport's top edge all land, and the page "
    "logs no document mouseleave and no mouseout to no element while they run (#183)",
    "rest: `click 350,255`, then `open` a new page and `click 350,255` again: the new page sees >=10 mousemoves before "
    "its mousedown, the first not at the click point (it never saw the pointer rest there) (#183)",
    "frames: the same-origin and the cross-site iframe documents each post probe rows showing abx's clicks and keys, "
    "so the probe-wide checks cover them (#187)",
    "frames: `open` of frames.html from a page on another site reports frames.html's url and title, not its "
    "same-origin iframe's (#187)",
    "upload: upload.html opens; the snapshot lists the file input, the chooser button, the decoy and the off-screen "
    "file input (#8)",
    "upload: into an <input type=file>: exit 0, `uploaded: resume.txt` (#8)",
    "upload: the page received the file (name, size, contents) (#8)",
    "upload: the page saw a trusted click -> input -> change on the input (#8)",
    "upload: the change comes >= 1 s after a mousedown on that input (#8)",
    "upload: the click on the input was a human click (>=10 moves, buttons==1) (#8)",
    "upload: probe on that page: webdriver false, no cdpNow/cdpEver, no untrusted input, no automation globals (#8)",
    "upload: via a button whose handler clicks a hidden multiple input: exit 0, both names (#8)",
    "upload: the hidden input received both files (#8)",
    "upload: two files into a single-file input: exit 1, `takes one file` (#8)",
    "upload: a ref that opens no chooser: exit 1, `no file chooser opened` (#8)",
    "upload: an off-screen honeypot file input is refused (`not clickable`) (#8)",
    "upload: a folder (webkitdirectory) input: exit 1, `takes a folder`, no `uploaded:` (#8)",
    "upload: a missing file is a usage error, exit 2 (#8)",
    "upload: the refusals delivered no file to the page (#8)",
    "upload: a later click on that page works (interception left off) (#8)",
    "upload: opacity:0 input over a button, ref 'Upload photo': exit 0, `uploaded: resume.txt` (#8)",
    "upload: overlay (Upload photo): trusted click -> input -> change on the overlay input, with the file (#8)",
    "upload: opacity:0 input over a button, ref 'Photo overlay': exit 0, `uploaded: resume.txt` (#8)",
    "upload: overlay (Photo overlay): trusted click -> input -> change on the overlay input, with the file (#8)",
    "upload: a file input under a transparent file input: exit 1 `not clickable (covered`, no `uploaded:` (#8)",
    "upload: a file input inside an opacity:0 section: exit 1 `not clickable (hidden)`, as `click` refuses it (#8)",
    "upload: neither the covered input, its cover nor the hidden one received a file or a click (#8)",
    "upload: a change handler that alerts 300 ms later: exit 0, `uploaded:` and `dialog: alert \"Receipt received\"` "
    "(#8)",
    "upload: the page answers after that upload (no dialog left open) (#8)",
    "upload: a label's text ref under a foreign transparent file input: exit 1 `not clickable (covered`, no "
    "`uploaded:` (#8 R1-2)",
    "upload: neither the label's own input nor the foreign one received a file or a click (#8 R1-2)",
    "upload: a file input in a same-origin iframe gets the file after a trusted click (#161)",
    "upload: a file input in a cross-site iframe is refused before any click, no file (#161)",
    "upload: a file input in a same-site frame inside a cross-site iframe is refused before any click, no file (#161)",
    "snapshot: after a submit Chrome refuses (its invalid events fire, the url stays), the empty required Name, the "
    "invalid email and the unticked required box are marked (required)/(invalid); an optional field is not (#274)",
    "429: back from a 127.0.0.1 page into the held ::1 page paces on ::1: past ABX_MAX_WAIT=5 it is refused naming "
    "::1, and the server sees no second /first (#275)",
    "429: a block page (`Just a moment...`) served with 429 on [::1] hands off (exit 3) and prints the backoff line; "
    "pacing.json backoff {::1: 1}, ::1 held >= 115 s, log row status 429 (#276)",
    "disabled: a click on a disabled button, a disabled checkbox and a button in a disabled fieldset each exits 1 "
    "`not clickable (disabled)`; the page sees no mousemove and no mousedown during it (#277)",
    "disabled: hover on the disabled button prints ok and the page sees the pointer move (#277)",
    "disabled: a click on an aria-disabled link still navigates (#277)",
    "frames: wait --text finds the text inside a role=presentation iframe (Chrome role IframePresentational) (#278)",
    "frames: snapshot lists a role=presentation iframe's button with a frame ref under its `- iframe \"\"` line (#278)",
    "frames: text prints a role=presentation iframe's text under its `- iframe` line, not in the page's text (#278)",
    "frames: click on a role=presentation iframe's button lands in that frame, trusted (#278)",
    "challenge: a paced [::1] page titled `mysql - Access denied for user ... - Stack Overflow` is not a block page: "
    "open prints ok (exit 0), snapshot exits 0, pacing.json mult stays 1 (#280)",
    "stale ref: a ref from rows.html is refused (`stale ref, run snapshot`, exit 1) after a link to the other site and "
    "an `open` of the same URL in a new renderer process, and the page shows nothing clicked (#282)",
    "stale ref: a ref from before a click that only calls history.replaceState still clicks its button (#282)",
    "stale ref: a ref from step 1 of booking.html's cross-site widget is refused after the frame goes to step 2 on "
    "another site, and step 2 shows nothing clicked (#282)",
    "type: `type <Date ref from snapshot --all> \"MM/DD/YYYY\" --clear` on dates.html sets that date, 5 of 5 runs, a "
    "fresh load each (#283)",
    "type: the same text typed into the date field's `spinbutton \"Month Month\"` ref sets the full date, with and "
    "without --clear (#283)",
    "back: in the agent's own window, a \"Leave site?\" that going back raises is handed to the user (exit 3, no `ok`) "
    "and the tab stays on the page (#284)",
    "open: in the agent's own window, a \"Leave site?\" that the open raises is handed to the user (exit 3, no `ok`) "
    "and the tab stays on the page (#284)",
    "429: `back` to a [::1] 429 page Chrome kept in its cache (no cache header) sends nothing, prints no `backoff:` line "
    "and leaves pacing.json's backoff {::1: 1} and no new hold (#285)",
    "429: `back` from a no-store [::1] 429 page to the 200 page before it, restored from Chrome's back/forward cache "
    "(its pageshow says so), sends nothing and keeps the backoff streak {::1: 1} (#285)",
    "429: a fresh empty-body 429 on [::1] (Chrome's own error page, transferSize 0) still prints `backoff:`, adds one to "
    "the streak and holds ::1 >= 115 s (#285)",
    "snapshot: on fields.html a role-less contenteditable div, an empty Quill-shaped editor and the contenteditable body "
    "of an iframe each get a `textbox` line, the iframe one right under its `- iframe` line, 3 of 3 runs (#286)",
    "type: `type <ref> \"hello\"` into each of those three editors exits 0 with `ok` and the next snapshot shows the "
    "text as that line's value, 3 of 3 runs, a fresh load each (#286)",
    "wheel: after a click on a row inside a 70vh data grid mid-page (grid.html), `Export all` 150vh below is clicked in "
    "one command, the page scrolled and the grid's scrollTop still 0, 3 of 3 runs, a fresh load each (#287)",
    "wheel: after a click on a section in a fixed scrolling sidebar (sidenav.html), `Next page: Install` 220vh down the "
    "article is clicked in one command, the page scrolled and the sidebar's scrollTop still 0, 3 of 3 runs (#287)",
    "wheel: `type` 12 into a number field, then `type` Ana into a text field 150vh below it (longform.html): both exit 0, "
    "the page scrolled and the number field still holds 12, 3 of 3 runs (#287)",
    "wheel: after a click on the `Zoom in` button of a map that zooms on a wheel (map.html), `Show all stores` 200vh "
    "below is clicked in one command and the page scrolled, 3 of 3 runs (#287)",
    "wheel: after a click on a row of a data grid inside a focused `<main tabindex=-1>` that also holds the target "
    "(skipmain.html), `Export all` below is clicked in one command, the page scrolled and the grid's scrollTop still "
    "0, 3 of 3 runs (#287 V287-2)",
    "wheel: after a click on a row of a data grid 88vh tall across the width (grid90.html), `Export all` below is "
    "clicked in one command, the page scrolled and the grid's scrollTop still 0, 3 of 3 runs (#287 V287-3)",
    "wheel: after a click on `Zoom in` of a map 80vh tall that zooms on a wheel (map.html?tall), `Show all stores` "
    "below is clicked in one command, the page scrolled and the zoom moved one wheel step at most (11, then 10 or 11), "
    "3 of 3 runs (#287 V287-4)",
    "wheel: after a click on a row of a data grid that fills the viewport (gridfull.html), `Export all` below is "
    "refused `off-screen`, as on main, and the grid's scrollTop is at most one wheel burst (0.7 of the viewport), "
    "3 of 3 runs (#287 V287-1)",
    "scroll: `hover` on a result in a list in its own pane (panes.html), then `scroll down 1500`, scrolls that list and "
    "loads more rows, and the map beside it sees no wheel, 3 of 3 runs, a fresh load each (#288)",
    "scroll: `type` 12 into a number field (longform.html), `hover` that field or the heading above it, then `scroll down "
    "600`: all exit 0, the field still holds 12 and the page scrolled, 3 of 3 runs each, a fresh load each (#288 V288-1)",
    "scroll: in a results pane holding a number field (panefield.html), `type` 12 into the field, `hover` a result above "
    "it, `scroll down 600`: all exit 0 and the field still holds 12; after `type` into Search, outside the pane, the "
    "same `hover` and `scroll` scroll the list and the map sees no wheel, 3 of 3 runs each (#288 V288-1)",
    "scroll: on panes.html, `click` a result (Chrome focuses the clicked button), `hover` another result, then `scroll "
    "down 1500`: all exit 0, the list scrolls and loads more rows, and the map sees no wheel, 3 of 3 runs, a fresh load "
    "each (#288 V288-2)",
    "crash: after the agent tab's renderer crashes (CDP Page.crash from the harness, as an out-of-memory kill would), "
    "`snapshot` exits 1 with `error: the tab crashed (\"Aw, Snap!\")` and the `abx open` hint, not the JS-dialog "
    "hand-off (#289)",
    "crash: then `abx open <probe url>` in that tab prints ok and `url=<probe url>`, the server gets the request, and "
    "the next snapshot reads that page (#289)",
    "crash: a JS alert a page opens on its own while `abx wait` reads it stays up and hands that wait and the next "
    "`abx open` off (exit 3, `page not responding`): the alert is still up, and the tab neither navigates nor sends the "
    "request (#289)",
    "download: a click on dl.html's link to statement.csv (sent as an attachment) prints ok, `download: statement.csv "
    "(completed)` and the url of dl.html, exit 0; the server gets one request and exactly one 26-byte file is saved, in "
    "the run's download folder, none in ~/Downloads (#290)",
    "download: `abx open` of statement.csv prints ok, `download: statement.csv (completed)` and the url of dl.html, exit "
    "0 (main: `navigation failed: net::ERR_ABORTED`, exit 1); the server gets one request and exactly one 26-byte file "
    "is saved, in the run's download folder, none in ~/Downloads (#290)",
    "prerender: prerender-list.html loads while no abx command runs and Chrome prerenders its first link (speculation "
    "rules); `click` on that link prints the detail page's url and title with no `settle:` line, and the page says it "
    "was prerendered and activated; then `text` prints its list, `snapshot` heads with its url and title, and `click` on "
    "its Save button lands as a trusted click (#233; main: `settle: timeout`, `url=?`, empty text, `stale ref`)",
    "type --settle: `type <combobox ref> \"San F\" --settle` on typesettle.html, then `snapshot` at once, lists the three "
    "suggestions the page shows 900 ms after the last key, 3 of 3 fresh loads (#345)",
    "type --settle: in those runs the page saw one mousedown and the keydowns of `San F` from `type`, no other input "
    "during the settle (#345)",
    "range: `click <slider ref>` on each of rangethumb.html's five ranges (0-1000: at 0, 500 and 1000, a vertical one at "
    "250, a 44 px custom thumb at 750) exits 0, and the next snapshot shows the value it had, with no input or change "
    "event, 5 of 5 fresh loads (#346)",
    "range: in those runs the snapshot right after each click marks the clicked range (focused) (#346)",
    "range: in those runs each click is one trusted mousedown whose point lies inside the range's thumb box, read from "
    "its user-agent shadow tree before the click (#346)",
    "tabs: after `click` on target=_blank links through tabs.html, tabs2.html and tabs3.html, `abx tabs` prints three "
    "lines, tabs.html first and each tab under the tab that opened it, tabs3.html marked (current); after one `back` "
    "(it closes tabs3.html) it prints two, tabs2.html marked (current) (#350)",
    "tabs: a page the harness opened through Chrome's /json/new (no opener) is open during both listings and in neither "
    "(#350)",
    "tabs: the probe on tabs3.html counts no mousedown, mouseup, click, key, mousemove or wheel during `abx tabs` (#350)",
    "tabs: the frontmost app stays the same app, never the test Chrome, during each `abx tabs` (#350)",
    "slow page: `click` on a link to a page whose site answers after 17 s (past abx's 15 s call timeout) exits 0 with "
    "a url= or url=? line, not the exit-3 `page not responding` hand-off (#235)",
    "slow page: then `click` the next page (it sets a cookie, so Chrome must fetch the slow page again) and `back`: back "
    "exits 0 with `url=<slow page>` or `settle: timeout` after more than 15 s, and the server sees the slow page twice "
    "(#235)",
    "slow page: `abx open` of a page whose site answers after 33 s (past open's 30 s) exits 1 with `the page is still "
    "loading`, not 3; then `wait --text` for its text exits 0, and the server sees the page once (#235)",
    "slow page: while a page whose site never answers is still on its way (`abx open` of it exits 1 `the page is still "
    "loading`), `abx open` of another page leaves it: exit 0 with that page's url= line (#235)",
    "wait: --text finds within 1 s each name `snapshot` prints for words a no-break space or a <br> keeps apart, and two "
    "table cells' text joined by a space (#273)",
    "close: a click whose tab closes itself (window.close()) returns in < 5 s with `closed tab:` and url= of its "
    "opener; the next snapshot is the opener with the picked seat and the typed notes, and no page was added (#146)",
    "close: a tab that closes itself 6 s after the click: the next command prints `closed tab:` and continues in its "
    "opener with the picked seat, and no page was added (#146)",
    "pacing: back-to-back acts on one site wait (waited_s > 0)",
    "pacing: acts on one site >= FLOOR_S apart (action log and page keydowns)",
    "settings: on settings.html, `click` a switch (a checkbox input, a button and a div, each role=switch), then "
    "`snapshot` marks it (checked); `click` Save, then `wait --text \"Saved\"` prints ok within 1 s and `text` shows the "
    "change in #saved, 3 of 3 fresh loads per switch (#363)",
    "settings: after a `click` on a switch and none on Save, `wait --text \"Saved\" --timeout 3` exits 1 (#363)",
    "press: on shortcuts.html the page sees `k`, `?`, `/`, `Meta+k`, `Delete` and `Control+Shift+T` with the expected "
    "key, code and keyCode, `?` wrapped in Shift, a keypress for `k` and none for the Meta and Control chords (#360)",
    "press: with nothing focused, `/` focuses the empty search box, `?` opens the help, `Meta+k` opens the palette (a "
    "dialog in the snapshot) and `Delete` removes the selected row; `Meta+b` and `Meta+i` bold and italicise a word "
    "selected in the editor (#360)",
    "press: the eight browser shortcuts (Meta+T, Meta+W, Meta+L, Meta+N, Meta+Q, Meta+R, Meta+Shift+T, Meta+,), their "
    "lowercase forms and the unknown key `Foo` each exit 2 and send nothing: the page sees no keydown (#360)",
    "clipped: 6 clicks each on a link cut by an ellipsis in its list item and one in a fixed-width table cell all land "
    "on the link (#181)",
    "clipped: 6 clicks on a button a third shown at the right end of a horizontal scroller all land on it (#181)",
    "clipped: a button wholly past the end of a strip that clips and does not scroll (overflow:hidden) is refused "
    "(`scrolled out of its container`) with no wheel and no mousedown (#181)",
    "clipped: buttons an overflow:hidden box does not cut (absolute with its containing block outside it, fixed) are "
    "clicked; 6 clicks on an absolute link two thirds outside its own positioned overflow:hidden box land on it (#181)",
    "clipped: a link in an inline span with overflow:hidden, which cuts nothing on an inline box, is clicked (#181)",
    "clipped: 6 clicks on a link in an absolute dropdown below a header with overflow-x:clip (its overflow-y stays "
    "visible) all land on it (#181)",
    "clipped: a link below the fold of a scrolling list inside an overflow:hidden app shell is wheeled into view and "
    "clicked, from 3 fresh loads (#181)",
    "clipped: a button below the fold of an iframe inside an overflow:hidden card is wheeled into view and clicked, "
    "from 3 fresh loads (#181)",
    "clipped: 3 clicks each on a button wholly shown in an overflow:hidden box scaled 2x, one zoomed 2x, one inside a "
    "zoom:1.5 wrapper, and near the far end of a vertical scroller turned -90deg all land on it (#181)",
    "clipped: 3 clicks each on a button wholly shown at the mirrored end of an overflow:hidden box with a left border, "
    "mirrored by transform:scaleX(-1), by scale:-1 1 and by transform:rotateY(180deg), all land on it (#181)",
    "calendar: on calendar.html, `click` the read-only `Check-in – Check-out` field, `snapshot`, `click` Next month, "
    "`snapshot`, then `click` the refs that snapshot gave `Choose Monday, February 15th, 2027` and `Choose Thursday, "
    "February 18th, 2027`: the page shows checkin=2027-02-15 checkout=2027-02-18 and the field reads back "
    "`Feb 15, 2027 – Feb 18, 2027`, 3 of 3 fresh loads (#358)",
    "calendar: in those runs the page's click log holds the field, Next month and the two days, nothing else (no "
    "disabled day), and the months changed once, through Next month (#358)",
    "calendar: in those runs the snapshot after the field click marks Previous month and the past days (disabled), "
    "not today, and `snapshot --find \"February 15\"` lists one button, `Choose Monday, February 15th, 2027`, with the "
    "ref the full snapshot gave it (#358)",
    "calendar: on calendar.html?typed, `type` 02/15/2027 into Check-in and 02/18/2027 into Check-out: the page shows "
    "checkin=2027-02-15 checkout=2027-02-18, 3 of 3 fresh loads (#358)",
    "wizard: on wizard.html, `type` Full name and Email, `select` Country United States and State California, Next, "
    "`click` Other, `type` A podcast into `Tell us where`, `click` the `Email me updates` switch and `I agree to the "
    "terms`, Next: the review step lists exactly those values, 2 of 2 fresh loads (#362)",
    "wizard: in those runs the snapshot lists the State dropdown only after `select` chose United States, and the "
    "`Tell us where` box only after the click on Other (#362)",
    "wizard: after those runs the server's request log holds no request for wizard-done.html; a `click` on Submit "
    "application then sends one GET for it with the reviewed values (#362)",
    "wizard: after `type` taken@example.test into Email the snapshot shows no error; after `press Tab` it marks the "
    "Email line (invalid) and lists `This email is already registered` on the next line (#362)",
    "type: on hiddendate.html, whose date and time fields show no part (::-webkit-datetime-edit display:none), "
    "`type <field ref> <text> --clear` exits 1 `cannot type into <ref> (date or time field shows no part)`; the page "
    "sees no mousemove, mousedown or key, and `snapshot --all` still shows 2027-01-02 and 10:05 (#312)",
    "new tab: `click` on a target=_blank link to a page its site has not sent yet exits 0 with `new tab: <that url>` "
    "and `url=? (page still loading; run snapshot)`, and no line of its output names about:blank (#336)",
    "new tab: then `snapshot` in that tab exits 1 with `the page is still loading`; once the site sends the page, "
    "`wait --text` for its text exits 0 with its url= line (#336)",
    "shop: on shop/index.html, `type` hiking boots into Search and `press Enter`, `click` Waterproof, Show more and 10 "
    "in the facet pane, `type` 150 into Maximum price and `click` Go, `select` Sort by Price: low to high, `click` "
    "Page 2, then `click` Esker Ridgeline Mid WP: every command exits 0, the snapshots between them read 60, 30, 20, "
    "20, 16, 12, 12 and 12 results, and the last click prints url= on shop/product.html?id=37, 2 of 2 fresh loads "
    "(#359)",
    "shop: after those runs the server's request log holds no request for shop/cart.html; `select` Size 10 and a "
    "`click` on Add to cart then send one GET for it with product=37 and size=10 (#359)",
    "shop: in each of those runs actions.jsonl holds one row per command and one `open`, the first row, of the start "
    "URL; each row whose url differs from the row before it is a click, press or select (#359)",
    "shop: shop/index.html (both runs), shop/product.html (both runs) and shop/cart.html each post probe rows, so the "
    "probe-wide checks cover them (#359)",
    "back while loading: after `open` /a and `open` /b, `open` of a page whose site never answers exits 1 `the page "
    "is still loading`; then `back` exits 0 with url= of /a, the entry before /b, the page the tab still shows (#334)",
    "type: on chip.html, `type` into Reply and into Shadow reply (in an open shadow root), whose `@Robert "
    "Johnson-Smith` chip (a contenteditable=false span) spans the band a click lands in, exits 1 `nothing typed (focus "
    "is on a part of the field that takes no text)`; the page sees the keys and the field still reads `Hi @Robert "
    "Johnson-Smith`, 3 of 3 fresh loads (#228)",
    "type: on chip.html, ` tomorrow` typed into Note and into Shadow note, whose `@Bob` chip comes first so the click "
    "lands on their text, reads back `@Bob see you at the golf course tomorrow`, 3 of 3 fresh loads (#228)",
    "type: on chip.html, ` yo` typed into Chip (`Hi there ` then an `@Bob` chip; the click can land on either) exits 0 "
    "and reads back `Hi there @Bob yo`, or exits 1 `nothing typed (…)` once the page has seen the keys, with the "
    "field unchanged; never exit 0 with the field unchanged, 6 of 6 fresh loads (#228)",
    "type: on chip.html, ` thanks` typed into Keys (Reply's chip, on a page that inserts each printable key itself "
    "from keydown) exits 0 `ok`, the page sees the keys and the field reads `Hi @Robert Johnson-Smith thanks`, 3 of 3 "
    "fresh loads (#228)",
    "autocomplete: on autocomplete.html, `type` San F into From (an ARIA combobox) and into To (a react-select style "
    "combobox whose options have no role), `wait --text \"San Francisco\"`, `snapshot`, then `click` the `San "
    "Francisco, CA (SFO)` line that snapshot lists (an option, a StaticText): every command exits 0, the page shows "
    "`SFO / San Francisco, CA` for the field, and the next snapshot shows the field holding `San Francisco, CA (SFO)` "
    "with no suggestion left, 3 of 3 fresh loads each (#356)",
    "autocomplete: on From, `type` San F --settle, then `snapshot` lists the three San F airports; `press ArrowDown`, "
    "`snapshot` marks `San Francisco, CA (SFO)` (selected), and `press Enter` makes the page show `SFO / San "
    "Francisco, CA` with From holding `San Francisco, CA (SFO)`, 3 of 3 fresh loads (#356)",
    "autocomplete: on Stopover (an <input list> with a <datalist>), the snapshot after `type` San F --settle lists no "
    "suggestion; `type` of the full `San Francisco, CA (SFO)` with --clear makes the page show `SFO / San Francisco, "
    "CA`, 3 of 3 fresh loads (#356)",
    "autocomplete: in those 12 loads the probe saw only trusted input, the page's keydowns (Shift aside) are the typed "
    "characters and the keys pressed, and the page logged no pick in the snapshot before the click, the Enter or the "
    "full value, and exactly one pick at the end (#356)",
    "slider: on slider.html, `click` the Minimum distance thumb (a role=slider div), `press Home`, then `press PageUp` "
    "while 100 or more short and `ArrowRight` while less until its snapshot value reads 100; the same on Maximum "
    "distance up to 400: every command exits 0, the snapshot reads 100 and 400, and the page shows min=100 max=400, 3 "
    "of 3 fresh loads (#357)",
    "slider: in those loads, `click` Max price (a native range), `press Home`, then `PageUp` and `ArrowRight` the same "
    "way until its snapshot value reads 200: every command exits 0 and the page shows price=200, the value the "
    "snapshot reads, 3 of 3 fresh loads (#357)",
    "slider: in those loads the probe saw only trusted input; the page's keydowns are the keys pressed, in order, each "
    "on the slider being set, each with its own keyup 30 to 250 ms later, no repeat, the hold times varying (sd > 5 "
    "ms); and the page logged one value change per key, each by a trusted keydown of that key, none by a click "
    "(#357)",
    "slider: slider.html's sliders sit below the first screen, so in those loads `click` wheels the page down to them "
    "(scrollY > 0), and Home and PageUp on a focused slider move it and scroll nothing: the probe counts no scroll "
    "without a wheel (#357)",
    "tabs journey: on tabsjourney.html, for each of the three `View deal` links (target=_blank) `click` prints `new "
    "tab:` with that deal's tabsdetail.html URL (for the deal that redirects, the URL it lands on), `wait --text "
    "\"per night\"` and `snapshot` read the price and rating the deal shows (one draws its price 5 s after load, one "
    "first redirects with location.replace), and `back` prints `closed tab:` with the same URL and then url= of "
    "tabsjourney.html, 2 of 2 fresh loads (#361)",
    "tabs journey: four `click`s on Next tab (target=_blank) from chain.html?n=1 each print `new tab:` with the next "
    "chain page, and four `back`s from chain.html?n=5 each print `closed tab:` and then url= of the page before it, the "
    "last chain.html?n=1; `abx tabs` after each of them lists the chain, 2 to 5 tabs and back to 1, the last one "
    "marked (current) (#361)",
    "focus: in the tabs journey (#361), the app frontmost before each command is frontmost again 0.7 to 1.0 s after "
    "it returns, and it is never the test Chrome",
    "tabs journey: tabsjourney.html (both loads), tabsdetail.html (six loads; the redirect's first page loads no probe) "
    "and chain.html (five loads) each post probe rows, so the probe-wide checks cover them (#361)",
    "frames: wait --text finds the button text inside a role=region iframe, a cross-site role=application one, a "
    "cross-site role=none one, an <object> and an <embed> (roleframes.html), and on a page whose only frame is the "
    "<object> or the <embed> (#301)",
    "frames: snapshot lists the button inside each of those five frames with a frame ref, under an `- iframe` line "
    "naming the frame's url (#301)",
    "frames: text prints each of those five frames' text under its `- iframe` line, not in the page's text (#301)",
    "frames: click on the button inside each of those five frames lands in that frame, trusted (#301)",
    "frames: on a PDF tab (doc.pdf), once Chrome has made the PDF content frame inside the viewer, snapshot records "
    "exactly one frame, the viewer's chrome-extension:// frame (#301; the owner has not ruled on the attach, #393)",
    "wait --gone: on spinner.html, after `click` Search, `wait --gone \"Searching…\"` starts while the overlay shows "
    "and exits 0 no earlier than the page's logged removal of it and at most 0.5 s after, 3 of 3 fresh loads (#348)",
    "wait --url: after `click` Sort by price, `wait --url \"sort=price\"` starts before the page's logged pushState "
    "and exits 0 with url= the pushed ?sort=price URL 0 to 0.5 s after it, 3 of 3 fresh loads (#348)",
    "wait --gone/--url: text that stays on the page and a url that never comes each time out with exit 1, naming the "
    "text or the url the tab has; `wait` with no option, or with two, exits 2 (#348)",
    "wait --gone/--url: the probe counts no click, key, mouse move or wheel during either wait (#348)",
    "forward: open hist-a.html, click to hist-b.html, click to hist-c.html, `back`, `forward`: `back` prints url= of "
    "hist-b, `forward` exits 0 with url= of hist-c, and hist-c then shows navigation type `back_forward`, 3 of 3 fresh "
    "runs (#351)",
    "forward: at the newest entry (hist-c) `forward` exits 1 `error: no next page in this tab`, Chrome requests no "
    "page, the probe counts no input on hist-c, and the tab still shows hist-c (#351)",
    "forward: on leaveguard.html after a click on it, with page2.html after it in the tab's history, `forward` exits 3 "
    "with the \"Leave site?\" hand-off and no `ok`, and the next snapshot still reads leaveguard.html (#351)",
    "table sort: on 3 of 3 fresh loads of table.html no snapshot line says sorted before any click; after one click on "
    "the Points header's button only the Points button line says `sorted ascending`, after a second click only it says "
    "`sorted descending` (#353)",
    "table sort: on each of those loads the 10 Points values `text` prints after the first click rise, and after the "
    "second click fall from a value at least the largest the first click showed (#353)",
    "table sort: on table.html sorted by Points on load, with the table in a <form> holding two hidden inputs named "
    "shadowRoot, and on another load one named parentNode, the snapshot exits 0 and only the Points button line says "
    "`sorted ascending` (#353)",
    "grid rows: on 3 of 3 fresh loads of table.html the default snapshot lists the Players grid (aria-rowcount=500) as "
    "`- grid \"Players\" (rows 1-30 of 500) [eN]` (#354)",
    "grid rows: on each of those loads, after `hover` on the grid's cell \"1\" and `scroll down 1500`, the grid's line "
    "shows a later range: its header row 1, then the player rows the page's `Drawn: rows a-b` line names (#354)",
    "wait --ref: on waitstate.html, `wait --ref <From> --value SFO`, `wait --ref <Continue> --state enabled` and, "
    "after `click` Fare details, `wait --ref <Fare details> --state expanded` each start before the page's logged "
    "change and exit 0 at most 0.5 s after it, 3 of 3 fresh loads (#349)",
    "wait --ref: a wait that times out exits 1 naming the state the ref is in (`--state collapsed` on the expanded "
    "Fare details the click focused, `--value LAX` on the filled From field); `wait --ref` with neither `--state` nor "
    "`--value` exits 2 (#349)",
    "wait --ref: after the page reloads, `wait --ref` and `click` on a ref from before the reload each exit 1 with "
    "`error: stale ref, run snapshot` (#349)",
    "wait --ref: the probe counts no click, key, mouse move or wheel during any `wait --ref` (#349)",
    "drag: on drag.html, `drag <Task 3> --to <Task 1>` on a To do list sorted with pointer events only exits 0 and the "
    "page shows `Order: 3, 1, 2, 4`, 3 of 3 fresh loads (#347)",
    "drag: in those drags the probe saw one trusted pointerdown, then 10 or more trusted pointermoves with buttons=1 "
    "on a curve (more than 1 px off the straight line) over 150 ms or more at under 3000 px/s, then one trusted "
    "pointerup, and no pointercancel (#347)",
    "drag: in those loads `drag <map hint> --by 150 -60` and then `--by -200 40` exit 0, and the map's offset changes "
    "by each delta within 10 px (#347)",
    "drag: in those loads `drag <Volume> --by 200 0` on a slider thumb that takes no keys exits 0, and its value goes "
    "from 20 to 70 within one step (#347)",
    "drag: in those loads `drag <Errand A> --to <Errand C>` on a list sorted with HTML5 drag-and-drop (draggable=true) "
    "exits 1 with `error: drag: this page uses HTML5 drag-and-drop, which abx does not drive`, and the probe saw no "
    "mousedown and no pointerdown during it (#347)",
    "drag: in those loads `drag <Meeting notes> --by 0 80` on a link exits 1 with `error: drag: Chrome …`; the probe "
    "saw one pointerdown, a pointercancel and no pointerup during it, and the next snapshot still reads drag.html (#347)",
    "drag: on drag.html?confirm the drop asks `Move Task 3 here?`: `drag <Task 3> --to <Task 1>` prints the confirm "
    "dismissed and the order stays 1, 2, 3, 4; the same drag with `--dialog accept` prints it accepted and the order "
    "becomes 3, 1, 2, 4 (#347)",
    "drag: on drag.html, `drag <Box> --to <Shelf B>`, with 12 px of Shelf B's 36 shown by its scroll box, exits 0 and "
    "the page shows `Dropped on: shelf-b`, 3 of 3 fresh loads (#347 V347-1)",
    "drag: in those loads `drag <Box> --to <Tray>`, with a Sale banner over all of the Tray, exits 1 with "
    "`error: drag: the drop target <ref> is not clickable (covered …); nothing was pressed`, the probe saw no "
    "pointerdown, pointerup or move with a button held during it, and the page still shows `Dropped on: shelf-b` "
    "(#347 V347-1)",
]
CONTROL_TAGS = {"a11ctl", "b3ctl"}  # pages that deliberately trip a probe; excluded from the probe-wide checks
FRAME_PAGE = "/frame.html"


# issue #13: a server on [::1] (domain "::1": not localhost/127.0.0.1, so pacing applies) that always answers 429.
BUSY_PORT = WEB_PORT + 1
BUSY_HITS = []  # (time, path) of document requests (favicon excluded)


class BusyServer(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6


class Busy(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/favicon.ico":
            BUSY_HITS.append((time.time(), self.path))
        self.send_response(429)
        self.send_header("Retry-After", "120")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<title>Too Many Requests</title><p>slow down</p>")

    def log_message(self, *a):
        pass


def check_429():
    """Run with pacing on (no ABX_PACE=0): open the busy server, then check the next open on that domain waits."""
    env = {k: v for k, v in ENV.items() if k != "ABX_PACE"}
    busy = f"http://[::1]:{BUSY_PORT}"
    srv = BusyServer(("::1", BUSY_PORT), Busy)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        r = abx("open", busy + "/first", env=env)
        nxt = json.loads((HOME / "pacing.json").read_text())["next"].get("::1", 0)
        row = next((json.loads(l) for f in (HOME / "runs").glob("*/actions.jsonl") for l in f.read_text().splitlines()
                    if "/first" in l), {})
        check("429: open reports backoff, logs status 429, holds the domain >= 120 s",
              r.code == 0 and "backoff: HTTP 429 from ::1" in r.out and row.get("status") == 429
              and nxt - r.t1 >= 115, f"exit={r.code} out={r.out.strip()[-200:]!r} log status={row.get('status')} "
              f"held {nxt - r.t1:.0f}s after exit", "Issue #13; TELLS D12")
        out, err = RUN / "busy2.out", RUN / "busy2.err"
        argv = ["uv", "run", "--project", str(ABX), "abx", "open", busy + "/second"]
        t0 = time.time()
        with out.open("w") as fo, err.open("w") as fe:
            p = subprocess.Popen(argv, env=env, stdout=fo, stderr=fe, cwd=ROOT, start_new_session=True)
        time.sleep(6)
        running = p.poll() is None
        with suppress(ProcessLookupError):
            os.killpg(p.pid, signal.SIGKILL)
        p.wait()
        e = err.read_text()
        with TRANSCRIPT.open("a") as f:
            f.write(f"$ abx open {busy}/second   (pacing on; killed after 6 s)\n[running at 6 s: {running}] "
                    f"[t0={t0:.3f}]\n--- stdout\n{out.read_text()}--- stderr\n{e}\n--- busy server hits\n{BUSY_HITS}\n")
        check("429: next act on that domain waits (announced), no early retry reaches the server",
              running and "paced: waiting" in e and [h for _, h in BUSY_HITS] == ["/first"],
              f"still waiting at 6 s={running} stderr={e.strip()[-120:]!r} server hits={[h for _, h in BUSY_HITS]}",
              "Issue #13; TELLS D12")
        check_back_into_hold(env)
    finally:
        srv.shutdown()


def check_back_into_hold(env):
    """#275: while the 429 server's hold on ::1 runs, `back` from a 127.0.0.1 page to /first is an act on ::1, not on
    the page it leaves: with pacing on and ABX_MAX_WAIT=5 it is refused, naming ::1, and sends the server nothing."""
    o = abx("open", BASE + "/index.html?tag=back429")
    b = abx("back", env=dict(env, ABX_MAX_WAIT="5"))
    hits = [h for _, h in BUSY_HITS]
    check("429: back from a 127.0.0.1 page into the held ::1 page paces on ::1: past ABX_MAX_WAIT=5 it is refused "
          "naming ::1, and the server sees no second /first (#275)",
          o.code == 0 and b.code == 1 and hits == ["/first"] and re.fullmatch(
          r"error: paced: next act on ::1 allowed in \d+s \(backoff after HTTP 429/503\); not waiting", b.line1),
          f"open exit={o.code} back exit={b.code} line1={b.line1!r} server hits={hits}", "Issue #275; TELLS D12")


def cdp_main_world_eval(url_part, expr):
    """B3 control only (test code, not abx): one raw Runtime.evaluate in the page's MAIN world, no Runtime.enable,
    the way a naive driver would. abx itself evaluates only in its isolated world."""
    from websockets.sync.client import connect
    tabs = json.loads(DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=5).read())
    ws = next(t["webSocketDebuggerUrl"] for t in tabs if t.get("type") == "page" and url_part in t.get("url", ""))
    with connect(ws, max_size=None, proxy=None) as c:
        c.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {"expression": expr, "returnByValue": True}}))
        return json.loads(c.recv())


def thumb_boxes(url_part):
    """#346 (test code, not abx): {input id: [x, y, w, h]} of each range's thumb on the page, read over the harness's own
    CDP connection from the input's user-agent shadow tree, where Chrome draws the thumb as a DIV with id "thumb"."""
    from websockets.sync.client import connect
    tabs = json.loads(DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=5).read())
    ws = next(t["webSocketDebuggerUrl"] for t in tabs if t.get("type") == "page" and url_part in t.get("url", ""))

    def thumbs(node, host=None):
        attrs = dict(zip(node.get("attributes", [])[::2], node.get("attributes", [])[1::2]))
        host = attrs.get("id") if node.get("nodeName") == "INPUT" else host
        if host and attrs.get("id") == "thumb":
            yield host, node["backendNodeId"]
        for child in node.get("shadowRoots", []) + node.get("children", []):
            yield from thumbs(child, host)

    with connect(ws, max_size=None, proxy=None) as c:
        def send(i, method, params):
            c.send(json.dumps({"id": i, "method": method, "params": params}))
            while (m := json.loads(c.recv())).get("id") != i:
                pass
            return m["result"]

        out = {}
        for i, (host, thumb) in enumerate(thumbs(send(1, "DOM.getDocument", {"depth": -1, "pierce": True})["root"]), 2):
            q = send(i, "DOM.getContentQuads", {"backendNodeId": thumb})["quads"][0]
            out[host] = [q[0], q[1], q[2] - q[0], q[5] - q[1]]
        return out


WAIT_POPUP = {}  # the `wait` command during which the page opened a tab (#34); Chrome activates itself for it


def check_wait_popup():
    """Issue #34: the page opens a tab ~6 s after the click, i.e. while `abx wait --text` runs (a non-act command). That
    wait must not adopt it (it was not open when wait started) and the next command must. The click's user activation
    has ended by then (~5 s), so the tab opens only because the profile allows popups on POPUP_BASE (#149: at 4 s it
    was blocked whenever the hidden page's timer fired past the activation, and no tab opened). Chrome opens this late
    window.open as a popup window and comes to the front during the wait; abx moves focus only inside the command that
    caused it (DECISIONS, #4), so that is measured as INFO in step 14, not counted as a steal."""
    o = abx("open", POPUP_BASE + "/waitpopup.html")
    s = abx("snapshot")
    c = abx("click", ref(s.out, "button", "Open during wait") or "e0")
    w = WAIT_POPUP["cmd"] = abx("wait", "--text", "Opener done", "--timeout", "15")
    n = abx("snapshot")
    want = f"new tab: {POPUP_BASE}/waitpopup.html?popup=1"
    opened = any(t.get("url") == f"{POPUP_BASE}/waitpopup.html?popup=1" for t in json.loads(DIRECT.open(
        f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=5).read()))
    check("wait: tab the page opened during `wait --text` is adopted by the next command (#34)",
          o.code == 0 and c.code == 0 and "new tab:" not in c.out and w.code == 0
          and "new tab:" not in w.out and n.code == 0 and want in n.out,
          f"page's tab opened={opened}; "
          f"click exit={c.code} ({c.secs:.1f}s) new tab={'new tab:' in c.out}; wait exit={w.code} ({w.secs:.1f}s) "
          f"new tab={'new tab:' in w.out}; next snapshot exit={n.code} out={n.out.strip()[:160]!r}",
          "#34; Run.close() seen = targets at command start")


def check_leave_guard():
    """#106 V106-1: `back` closes an adopted tab the way a person's close does, running its beforeunload first. Without
    user activation on the page Chrome closes it; after a click on it Chrome shows "Leave site?" and keeps it open, and
    abx must hand that to the user instead of reporting the tab closed. Own agent (own window) and ABX_HOME, run after
    the action-log check: the "it" agent's window and log stay untouched. The tab left behind the dialog is closed by
    the harness afterwards."""
    env = dict(ENV, ABX_AGENT="lg", ABX_HOME=str(RUN / "home-lg"))

    def guard_tabs():
        return [t for t in json.loads(DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=5).read())
                if t.get("type") == "page" and "leaveguard.html" in t.get("url", "")]

    abx("open", BASE + "/tabs.html", env=env)
    s = abx("snapshot", env=env)
    abx("click", ref(s.out, "link", "Open leave guard") or "e0", env=env)
    r = abx("back", env=env)
    ran = wait_for(lambda: "pagehide" in (t := abx("text", env=env).out) and t) or ""
    ran = next((ln.strip() for ln in ran.splitlines() if "leave guard ran:" in ln), ran.strip()[-120:])
    check("back: closing an adopted tab runs its beforeunload first, as a person's close does (#106 V106-1)",
          r.code == 0 and f"closed tab: {BASE}/leaveguard.html" in r.out and not guard_tabs()
          and ran.endswith("leave guard ran: beforeunload pagehide"),
          f"exit={r.code} out={r.out.strip()[-160:]!r} guard tabs left={len(guard_tabs())} tabs.html: {ran!r}",
          "#106 V106-1; Page.close")

    s = abx("snapshot", env=env)
    abx("click", ref(s.out, "link", "Open leave guard") or "e0", env=env)
    s = abx("snapshot", env=env)
    abx("click", ref(s.out, "button", "Arm") or "e0", env=env)  # user activation: a close now shows "Leave site?"
    r = abx("back", env=env)
    time.sleep(1)
    left = guard_tabs()
    check("back: a tab kept open by \"Leave site?\" is handed to the user (exit 3), not reported closed (#106 V106-1)",
          r.code == 3 and "Leave site?" in r.line1 and "closed tab:" not in r.out and len(left) == 1,
          f"exit={r.code} out={r.out.strip()[-200:]!r} guard tabs left={len(left)}", "#106 V106-1")
    for t in json.loads(DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=5).read()):
        if t.get("type") == "page" and re.search(r"/(leaveguard|tabs)\.html", t.get("url", "")):  # test cleanup only
            DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/close/{t['id']}", timeout=5).read()


def check_self_close():
    """#146: a tab that closes itself, as a seat or sign-in picker does with window.close(). On the click that closes it,
    abx must continue in the tab that opened it at once, not wait out settle on the dead tab and then open a new window
    on the next command. A tab that closes after its click returned is followed by a command that continues in the
    opener. Own agent (own window) and ABX_HOME, after the action-log check, like check_leave_guard."""
    env = dict(ENV, ABX_AGENT="sc", ABX_HOME=str(RUN / "home-sc"))
    opener, popup = f"{BASE}/selfclose.html", f"{BASE}/selfclose-popup.html"

    def page_ids():
        return {t["id"] for t in json.loads(DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/list",
                                                        timeout=5).read()) if t.get("type") == "page"}

    def header(r):
        return r.out.splitlines()[1] if len(r.out.splitlines()) > 1 else ""

    abx("open", opener, env=env)
    s = abx("snapshot", env=env)
    abx("type", ref(s.out, "textbox", "Notes") or "e0", "aisle please", env=env)
    s = abx("snapshot", env=env)
    abx("click", ref(s.out, "button", "Choose seat") or "e0", env=env)
    s = abx("snapshot", env=env)
    before = page_ids()
    r = abx("click", ref(s.out, "button", "Seat 12A") or "e0", env=env)
    n = abx("snapshot", env=env)
    after = page_ids()
    last = r.out.strip().splitlines()[-1] if r.out.strip() else ""
    check("close: a click whose tab closes itself (window.close()) returns in < 5 s with `closed tab:` and url= of "
          "its opener; the next snapshot is the opener with the picked seat and the typed notes, and no page was "
          "added (#146)",
          r.code == 0 and r.secs < 5 and f"closed tab: {popup}" in r.out
          and last.startswith(f"url={opener}") and n.code == 0 and header(n).startswith(opener)
          and "picked: 12A" in n.out and '"aisle please"' in n.out and after < before and len(after) == len(before) - 1,
          f"click exit={r.code} ({r.secs:.1f}s) out={r.out.strip()[-200:]!r}; next snapshot exit={n.code} "
          f"header={header(n)!r} picked={'picked: 12A' in n.out} notes={'aisle please' in n.out}; "
          f"pages {len(before)} -> {len(after)}, added={sorted(after - before)}", "#146 TabClosed in act")

    abx("click", ref(n.out, "button", "Choose seat") or "e0", env=env)
    s = abx("snapshot", env=env)
    c = abx("click", ref(s.out, "button", "Seat 14C") or "e0", env=env)
    gone = wait_for(lambda: not any(t.get("url") == popup for t in json.loads(DIRECT.open(
        f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=5).read())), timeout=10)
    before = page_ids()
    n = abx("snapshot", env=env)
    after = page_ids()
    check("close: a tab that closes itself 6 s after the click: the next command prints `closed tab:` and continues "
          "in its opener with the picked seat, and no page was added (#146)",
          c.code == 0 and "closed tab:" not in c.out and gone and n.code == 0
          and n.out.splitlines()[1:3] == [f"closed tab: {popup}", f"{opener} · Seat"] and "picked: 14C" in n.out
          and after == before,
          f"click exit={c.code} ({c.secs:.1f}s) closed in click={'closed tab:' in c.out}; popup gone={gone}; next "
          f"snapshot exit={n.code} out={n.out.strip()[:200]!r}; added={sorted(after - before)}",
          "#146 attach continues in the opener")


def check_leave_site_stays():
    """#284: in the agent's own window (no tab to close), `back` through history and `open` on a page whose beforeunload
    asks "Leave site?" (after a click on it) each end in the user's hand-off, exit 3 and no `ok`, and the next snapshot
    still reads that page. Own agent and ABX_HOME, run after the action-log check; its window is closed afterwards."""
    env = dict(ENV, ABX_AGENT="ls", ABX_HOME=str(RUN / "home-ls"))
    abx("open", BASE + "/page2.html", env=env)
    abx("open", BASE + "/leaveguard.html", env=env)
    s = abx("snapshot", env=env)
    abx("click", ref(s.out, "button", "Arm") or "e0", env=env)  # user activation: leaving now asks "Leave site?"
    for name, cmd in (("back: in the agent's own window, a \"Leave site?\" that going back raises is handed to the "
                       "user (exit 3, no `ok`) and the tab stays on the page (#284)", ["back"]),
                      ("open: in the agent's own window, a \"Leave site?\" that the open raises is handed to the user "
                       "(exit 3, no `ok`) and the tab stays on the page (#284)", ["open", BASE + "/page2.html"])):
        r = abx(*cmd, env=env)
        on = abx("snapshot", env=env).out.splitlines()[1:2]
        check(name, r.code == 3 and "Leave site?" in r.line1 and "ok" not in r.out.splitlines()
              and on == [f"{BASE}/leaveguard.html · Leave guard"],
              f"exit={r.code} out={r.out.strip()[-240:]!r} then snapshot={on}", "#284")
    with suppress(OSError, ValueError, KeyError):  # test cleanup only
        tid = json.loads((RUN / "home-ls" / "agents" / "ls.json").read_text())["targetId"]
        DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/close/{tid}", timeout=5).read()


def check_forward():
    """#351: `forward` loads the next page in the tab's history, as Cmd+] does. hist-a.html links to hist-b.html, which
    links to hist-c.html; each shows its navigation entry's type, which a history step reads `back_forward` and a
    fresh load `navigate`. Own agent and ABX_HOME, after the action-log check; its window is closed afterwards."""
    env = dict(ENV, ABX_AGENT="fw", ABX_HOME=str(RUN / "home-fw"))
    runs = []
    for i in range(3):
        tag = f"fw{i}"
        o = abx("open", f"{BASE}/hist-a.html?tag={tag}", env=env)
        s = abx("snapshot", env=env)
        c1 = abx("click", ref(s.out, "link", "Next: History B") or "e0", env=env)
        s2 = abx("snapshot", env=env)
        c2 = abx("click", ref(s2.out, "link", "Next: History C") or "e0", env=env)
        b = abx("back", env=env)
        f = abx("forward", env=env)
        t = abx("text", env=env)
        runs.append({"tag": tag, "exits": [x.code for x in (o, s, c1, s2, c2, b, f, t)],
                     "back": f"url={BASE}/hist-b.html?tag={tag} title=History B" in b.out,
                     "forward": f.out.strip().splitlines()[-1:],
                     "nav": re.findall(r"navigation type: .*", t.out)})
    check("forward: open hist-a.html, click to hist-b.html, click to hist-c.html, `back`, `forward`: `back` prints "
          "url= of hist-b, `forward` exits 0 with url= of hist-c, and hist-c then shows navigation type "
          "`back_forward`, 3 of 3 fresh runs (#351)",
          all(r["exits"] == [0] * 8 and r["back"]
              and r["forward"] == [f"url={BASE}/hist-c.html?tag={r['tag']} title=History C"]
              and r["nav"] == ["navigation type: back_forward"] for r in runs),
          f"runs={runs}", "#351 forward")

    gets = len(HDRLOG.read_text().splitlines())
    before = page_line("/hist-c.html", "fw2") or {"inputs": None, "x": {}}
    n = abx("forward", env=env)
    time.sleep(1.5)  # the probe posts within 150 ms of an input
    after = page_line("/hist-c.html", "fw2") or {"inputs": None, "x": {}}
    t = abx("text", env=env)
    counts = [[l["inputs"], l["x"].get("mmRaw"), l["x"].get("wheels"), len(l["x"].get("keys", []))]
              for l in (before, after)]
    new_gets = HDRLOG.read_text().splitlines()[gets:]
    check("forward: at the newest entry (hist-c) `forward` exits 1 `error: no next page in this tab`, Chrome requests "
          "no page, the probe counts no input on hist-c, and the tab still shows hist-c (#351)",
          n.code == 1 and n.line1 == "error: no next page in this tab" and new_gets == []
          and counts[0][0] is not None and counts[0] == counts[1] and t.code == 0
          and t.out.splitlines()[1:2] == ["History C"],
          f"exit={n.code} out={n.out.strip()[:200]!r} new GETs={new_gets[:3]} [inputs, mousemoves, wheels, keys] "
          f"before/after={counts} then text={t.out.splitlines()[1:2]}", "#351 forward at the newest entry")

    abx("open", BASE + "/leaveguard.html", env=env)
    abx("open", BASE + "/page2.html", env=env)
    lb = abx("back", env=env)
    s = abx("snapshot", env=env)
    abx("click", ref(s.out, "button", "Arm") or "e0", env=env)  # user activation: leaving now asks "Leave site?"
    r = abx("forward", env=env)
    on = abx("snapshot", env=env).out.splitlines()[1:2]
    check("forward: on leaveguard.html after a click on it, with page2.html after it in the tab's history, `forward` "
          "exits 3 with the \"Leave site?\" hand-off and no `ok`, and the next snapshot still reads leaveguard.html "
          "(#351)",
          lb.code == 0 and r.code == 3 and "Leave site?" in r.line1 and "ok" not in r.out.splitlines()
          and on == [f"{BASE}/leaveguard.html · Leave guard"],
          f"back exit={lb.code} forward exit={r.code} out={r.out.strip()[-240:]!r} then snapshot={on}",
          "#351 forward; #284")
    with suppress(OSError, ValueError, KeyError):  # test cleanup only
        tid = json.loads((RUN / "home-fw" / "agents" / "fw.json").read_text())["targetId"]
        DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/close/{tid}", timeout=5).read()


def check_probe_controls():
    """The A11 and B3 probes must be able to fail: trip each on a page of its own (excluded from the gating checks)."""
    r = abx("open", BASE + "/index.html?tag=a11ctl&tamper=1")
    pl = wait_for(lambda: (lambda l: l if l and l.get("ctx") else None)(page_line("index.html", "a11ctl")))
    ctx = (pl or {}).get("ctx") or {}
    check("probe control: main frame tampered -> A11 disagreement reported",
          r.code == 0 and "hardwareConcurrency" in (ctx.get("diff") or []),
          f"exit={r.code} ctx={ctx}", "A11 control (env.tamper.context)")
    r = abx("open", BASE + "/index.html?tag=b3ctl")
    try:
        resp = cdp_main_world_eval("tag=b3ctl", "document.querySelector('h1').textContent")
    except Exception as e:  # noqa: BLE001 - reported in the check detail
        resp = {"error": repr(e)}
    pl = wait_for(lambda: (lambda l: l if l and (l.get("b3") or {}).get("foreign") else None)(page_line("index.html", "b3ctl")))
    b3 = (pl or {}).get("b3") or {}
    with TRANSCRIPT.open("a") as f:
        f.write(f"$ (test, not abx) raw CDP Runtime.evaluate in the main world of tag=b3ctl\n--- response\n{resp}\n")
    check("probe control: raw main-world Runtime.evaluate -> B3 foreign frame reported",
          r.code == 0 and (resp.get("result") or {}).get("result", {}).get("value") == "Probe page"
          and b3.get("foreign", 0) >= 1, f"exit={r.code} eval={resp} b3={b3}", "B3 control (stack signatures)")


# issue #12: per-window caps. A 200-answering server on [::1] (paced, like the 429 one); pacing.json caps ::1 to 2 acts
# per 30 s, so the third open must wait until the first leaves the window. Before each open the check drops ::1's next
# slot, so no open gap can outlast the cap (#140) and only the cap can make an open wait.
OK_PORT = WEB_PORT + 2
OK_HITS = []  # (time, path)


class Ok(Busy):
    def do_GET(self):
        if self.path != "/favicon.ico":
            OK_HITS.append((time.time(), self.path))
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<title>ok</title><p>ok</p>")


def check_caps():
    env = {k: v for k, v in ENV.items() if k != "ABX_PACE"}
    pacing = HOME / "pacing.json"
    st = json.loads(pacing.read_text()) if pacing.exists() else {}
    st["caps"] = {"::1": {"30s": 2}}
    pacing.write_text(json.dumps(st))
    srv = BusyServer(("::1", OK_PORT), Ok)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        rs = []
        for i in (1, 2, 3):
            st = json.loads(pacing.read_text())
            st.get("next", {}).pop("::1", None)
            pacing.write_text(json.dumps(st))
            rs.append(abx("open", f"http://[::1]:{OK_PORT}/cap{i}", env=env))
        rows = {}
        for f in (HOME / "runs").glob("*/actions.jsonl"):
            for ln in f.read_text().splitlines():
                row = json.loads(ln)
                if "/cap" in row["args"].get("url", ""):
                    rows[row["args"]["url"].rsplit("/", 1)[-1]] = row
        r3, row3 = rs[2], rows.get("cap3", {})
        check("caps: third open under a 2/30s cap waits (announced on stderr), logged with waited_s and cap",
              all(r.code == 0 for r in rs) and "(cap 2 per 30s on ::1)" in r3.err
              and "paced: waiting" in r3.err and row3.get("waited_s", 0) > 0 and row3.get("cap") == "2/30s"
              and rows.get("cap1", {}).get("cap", "x") is None,
              f"exits={[r.code for r in rs]} stderr3={r3.err.strip()[-120:]!r} "
              f"log={[(k, v.get('waited_s'), v.get('cap')) for k, v in sorted(rows.items())]}", "Issue #12; TELLS D1")
        hits = dict((h, t) for t, h in OK_HITS)
        span = hits.get("/cap3", 0) - hits.get("/cap1", 0)
        check("caps: the server sees the third request >= 30 s after the first",
              [h for _, h in OK_HITS] == ["/cap1", "/cap2", "/cap3"] and span >= 29,
              f"server hits={[(h, round(t - OK_HITS[0][0], 2)) for t, h in OK_HITS]} first->third {span:.1f}s",
              "Issue #12; TELLS D1")
    finally:
        srv.shutdown()
        st = json.loads(pacing.read_text())
        st.pop("caps", None)  # leave ::1 to the 429 check with default caps
        pacing.write_text(json.dumps(st))


# issue #166: a challenge counts once per document. A block page on [::1] (paced, like the 429 server): the snapshots
# the skill prescribes after the hand-off look at the same document and must not double the multiplier again. On
# 127.0.0.1 (pacing off) a challenge never counts.
CHAL_PORT = WEB_PORT + 3


class Chal(Busy):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<title>Just a moment...</title><p>local fake block page</p>")


def mult():
    """The multiplier as pacing.json holds it (1.0 until a challenge counts)."""
    pacing = HOME / "pacing.json"
    return json.loads(pacing.read_text()).get("mult", 1.0) if pacing.exists() else 1.0


def check_challenge_once():
    """Runs right after `open` of the 127.0.0.1 block page (`challenge: block page -> exit 3 + handoff message`);
    `challenge: multiplier bumped + screenshot` reads the multiplier after it."""
    look = abx("snapshot")
    check("challenge: a block page where pacing is off (127.0.0.1, ABX_PACE=0), opened then snapshotted, hands off "
          "both times and leaves the multiplier at 1 (#166)",
          look.code == 3 and "challenge:" in look.out and mult() == 1.0,
          f"snapshot exit={look.code} out={look.out.strip()[:120]!r} mult={mult()}", "Issue #166; TELLS D7")
    env = {k: v for k, v in ENV.items() if k != "ABX_PACE"}
    srv = BusyServer(("::1", CHAL_PORT), Chal)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        rs = [abx("open", f"http://[::1]:{CHAL_PORT}/chal", env=env)] + [abx("snapshot", env=env) for _ in range(2)]
    finally:
        srv.shutdown()
    check("challenge: a paced block page ([::1]) opened then snapshotted twice hands off all three times and counts "
          "once: pacing.json mult 2.0 (#166)",
          all(r.code == 3 and "challenge:" in r.out for r in rs) and mult() == 2.0,
          f"exits={[r.code for r in rs]} mult={mult()} outs={[r.out.strip()[:80] for r in rs]}", "Issue #166; TELLS D7")


# issue #276: a block page that came with a 429 (Cloudflare's rate-limit page is reportedly one) must still hold the
# site. Own agent and ABX_HOME with pacing on, run after the action-log check: ::1 starts free of the 429 check's hold,
# and the "it" agent's window and log stay untouched. The harness closes the agent's window afterwards.
CHAL429_PORT = WEB_PORT + 4


class Chal429(Busy):
    def do_GET(self):
        self.send_response(429)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<title>Just a moment...</title><p>local fake block page, rate limited</p>")


def check_429_challenge():
    home = RUN / "home-429chal"
    env = dict({k: v for k, v in ENV.items() if k != "ABX_PACE"}, ABX_AGENT="chal429", ABX_HOME=str(home))
    srv = BusyServer(("::1", CHAL429_PORT), Chal429)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        r = abx("open", f"http://[::1]:{CHAL429_PORT}/chal429", env=env)
    finally:
        srv.shutdown()
    st = json.loads((home / "pacing.json").read_text()) if (home / "pacing.json").exists() else {}
    held = st.get("next", {}).get("::1", 0) - r.t1
    statuses = [json.loads(l).get("status") for f in home.glob("runs/*/actions.jsonl")
                for l in f.read_text().splitlines()]
    check("429: a block page (`Just a moment...`) served with 429 on [::1] hands off (exit 3) and prints the backoff "
          "line; pacing.json backoff {::1: 1}, ::1 held >= 115 s, log row status 429 (#276)",
          r.code == 3 and r.line1 == "error: challenge" and "backoff: HTTP 429 from ::1" in r.out
          and st.get("backoff") == {"::1": 1} and held >= 115 and statuses == [429],
          f"exit={r.code} out={r.out.strip()[:300]!r} backoff={st.get('backoff')} held {held:.0f}s after exit "
          f"log statuses={statuses}", "Issue #276; TELLS D12")
    for t in json.loads(DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=5).read()):
        if t.get("type") == "page" and f":{CHAL429_PORT}/" in t.get("url", ""):  # test cleanup only
            DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/close/{t['id']}", timeout=5).read()


# issue #280: a block page is a vendor's whole title, not a page whose title mentions "Access denied". Paced ([::1]),
# own agent and ABX_HOME, so a wrong hand-off shows as a doubled multiplier.
SO_PORT = WEB_PORT + 5
SO_TITLE = "mysql - Access denied for user 'root'@'localhost' (using password: YES) - Stack Overflow"


class SoQuestion(Busy):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(f"<title>{SO_TITLE}</title><p>local page asking about a MySQL error</p>".encode())


def check_ordinary_title():
    home = RUN / "home-so"
    env = dict({k: v for k, v in ENV.items() if k != "ABX_PACE"}, ABX_AGENT="so", ABX_HOME=str(home))
    srv = BusyServer(("::1", SO_PORT), SoQuestion)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        o = abx("open", f"http://[::1]:{SO_PORT}/so", env=env)
        s = abx("snapshot", env=env)
    finally:
        srv.shutdown()
    st = json.loads((home / "pacing.json").read_text()) if (home / "pacing.json").exists() else {}
    check("challenge: a paced [::1] page titled `mysql - Access denied for user ... - Stack Overflow` is not a block "
          "page: open prints ok (exit 0), snapshot exits 0, pacing.json mult stays 1 (#280)",
          o.code == 0 and o.line1 == "ok" and s.code == 0 and SO_TITLE in s.out
          and st.get("mult", 1.0) == 1.0,
          f"open exit={o.code} out={o.out.strip()[:200]!r} snapshot exit={s.code} line1={s.line1!r} "
          f"mult={st.get('mult', 1.0)}", "Issue #280; Challenge / block detection")
    for t in json.loads(DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=5).read()):
        if t.get("type") == "page" and f":{SO_PORT}/" in t.get("url", ""):  # test cleanup only
            DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/close/{t['id']}", timeout=5).read()


# issue #285: a page Chrome shows again from its cache sent nothing to the site, so it is no answer from it: neither a
# 429 that doubles the hold nor a 200 that ends the streak. Paced ([::1]), own agent and ABX_HOME, after the action-log
# check. Before each `back` the test lifts the hold the last 429 set, as if it had run out, so the back runs at once and
# only its own effect on pacing.json shows.
CACHED_PORT = WEB_PORT + 6
CACHED_HITS = []  # paths of document requests (favicon excluded)


class Cached(Busy):
    """/busy: 429 with no cache header, so Chrome shows it again from its cache on `back` (Busy is no-store since #275).
    /busy-ns: the same, no-store. /ok: a 200 whose text says when the back/forward cache restored it (a no-store page
    never enters that cache in the headed Chrome: MainResourceHasCacheControlNoStore,
    evidence/issues/285-cached-entry-pacing/r1-coder/repro/replay195-nostore.txt). /empty: a no-store 429 with an empty
    body (Chrome's own error page)."""
    OK_PAGE = (b"<title>ok</title><p id=m>loaded</p><script>addEventListener('pageshow', e => { if (e.persisted) "
               b"document.getElementById('m').textContent = 'restored from the back/forward cache' })</script>")

    def do_GET(self):
        if self.path != "/favicon.ico":
            CACHED_HITS.append(self.path)
        ok = self.path.startswith("/ok")
        self.send_response(200 if ok else 429)
        if self.path in ("/busy-ns", "/empty"):
            self.send_header("Cache-Control", "no-store")
        if self.path == "/empty":
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(self.OK_PAGE if ok else b"<title>Too Many Requests</title><p>slow down</p>")


def check_cached_429():
    home = RUN / "home-cached"
    env = dict({k: v for k, v in ENV.items() if k != "ABX_PACE"}, ABX_AGENT="cached", ABX_HOME=str(home))
    pacing, site = home / "pacing.json", f"http://[::1]:{CACHED_PORT}"

    def lift():
        """Test only: the hold on ::1 has run out; the streak stays. Returns the streak."""
        st = json.loads(pacing.read_text())
        st["next"]["::1"] = time.time()
        pacing.write_text(json.dumps(st))
        return st.get("backoff")

    srv = BusyServer(("::1", CACHED_PORT), Cached)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        o = abx("open", site + "/busy", env=env)
        abx("open", BASE + "/step.html", env=env)  # 127.0.0.1: not paced
        before, n = lift(), len(CACHED_HITS)
        b = abx("back", env=env)
        st = json.loads(pacing.read_text())
        wait = st["next"]["::1"] - b.t1
        check("429: `back` to a [::1] 429 page Chrome kept in its cache (no cache header) sends nothing, prints no "
              "`backoff:` line and leaves pacing.json's backoff {::1: 1} and no new hold (#285)",
              "backoff: HTTP 429 from ::1" in o.out and b.code == 0 and f"url={site}/busy " in b.out
              and "backoff:" not in b.out and before == st.get("backoff") == {"::1": 1} and wait < 60
              and CACHED_HITS[n:] == [],
              f"open out={o.out.strip()[-120:]!r} back exit={b.code} out={b.out.strip()[-200:]!r} backoff {before} -> "
              f"{st.get('backoff')}, ::1 next {wait:.0f}s after exit, server hits during back={CACHED_HITS[n:]}",
              "Issue #285; TELLS D12")
        abx("open", site + "/ok", env=env)
        abx("open", site + "/busy-ns", env=env)
        before, n = lift(), len(CACHED_HITS)
        b = abx("back", env=env)
        after = json.loads(pacing.read_text()).get("backoff")
        t = abx("text", env=env)
        check("429: `back` from a no-store [::1] 429 page to the 200 page before it, restored from Chrome's "
              "back/forward cache (its pageshow says so), sends nothing and keeps the backoff streak {::1: 1} (#285)",
              b.code == 0 and f"url={site}/ok " in b.out and CACHED_HITS[n:] == []
              and "restored from the back/forward cache" in t.out and before == after == {"::1": 1},
              f"back exit={b.code} out={b.out.strip()[-200:]!r} backoff {before} -> {after}, server hits during "
              f"back={CACHED_HITS[n:]}, page text={t.out.strip()[-80:]!r}", "Issue #285; TELLS D12")
        before, n = lift(), len(CACHED_HITS)
        e = abx("open", site + "/empty", env=env)
        st = json.loads(pacing.read_text())
        held = st["next"]["::1"] - e.t1
        check("429: a fresh empty-body 429 on [::1] (Chrome's own error page, transferSize 0) still prints "
              "`backoff:`, adds one to the streak and holds ::1 >= 115 s (#285)",
              e.code == 0 and "backoff: HTTP 429 from ::1" in e.out and CACHED_HITS[n:] == ["/empty"]
              and st.get("backoff", {}).get("::1") == (before or {}).get("::1", 0) + 1 and held >= 115,
              f"exit={e.code} out={e.out.strip()[-200:]!r} backoff {before} -> {st.get('backoff')}, held {held:.0f}s "
              f"after exit, server hits={CACHED_HITS[n:]}", "Issue #285; TELLS D12")
    finally:
        srv.shutdown()
    with suppress(OSError, ValueError, KeyError):  # test cleanup only
        tid = json.loads((home / "agents" / "cached.json").read_text())["targetId"]
        DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/close/{tid}", timeout=5).read()


def crash_renderer(tid):
    """#289, test code only (not abx): crash the renderer of page target `tid` with CDP Page.crash on its own websocket,
    as a heavy page that runs out of memory does; Chrome then shows "Aw, Snap!" in that tab. Page.crash never answers."""
    from websockets.sync.client import connect
    with connect(f"ws://127.0.0.1:{CDP_PORT}/devtools/page/{tid}", max_size=None, proxy=None) as c:
        c.send(json.dumps({"id": 1, "method": "Page.crash"}))
        time.sleep(1.0)


def page_target(tid):
    """Page target `tid` as /json/list lists it (the browser's view: url and title, also while the page is blocked)."""
    return next((t for t in json.loads(DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=5).read())
                 if t.get("id") == tid), {})


def check_crashed_tab():
    """#289: a crashed tab answers nothing in the page, yet the browser still navigates it, so `open` loads the URL
    there and other commands say the tab crashed. The page is on its own site (crash.localhost), so the crash takes no
    other agent's tab with it. Own agent and ABX_HOME, after the action-log check; its window is closed afterwards."""
    home = RUN / "home-cr"
    env = dict(ENV, ABX_AGENT="cr", ABX_HOME=str(home))
    probe = BASE + "/index.html?tag=crashopen"
    o = abx("open", f"http://crash.localhost:{WEB_PORT}/page2.html?tag=crash", env=env)
    tid = json.loads((home / "agents" / "cr.json").read_text())["targetId"]
    crash_renderer(tid)
    s = abx("snapshot", env=env)
    check("crash: after the agent tab's renderer crashes (CDP Page.crash from the harness, as an out-of-memory kill "
          "would), `snapshot` exits 1 with `error: the tab crashed (\"Aw, Snap!\")` and the `abx open` hint, not the "
          "JS-dialog hand-off (#289)",
          o.code == 0 and s.code == 1 and s.line1.startswith('error: the tab crashed ("Aw, Snap!")')
          and "abx open" in s.line1,
          f"open exit={o.code}; snapshot after the crash exit={s.code} ({s.secs:.1f}s) out={s.out.strip()[:200]!r}",
          "#289")
    r = abx("open", probe, env=env)
    after = abx("snapshot", env=env)
    check("crash: then `abx open <probe url>` in that tab prints ok and `url=<probe url>`, the server gets the "
          "request, and the next snapshot reads that page (#289)",
          r.code == 0 and r.line1 == "ok" and f"url={probe} " in r.out
          and doc_request("/index.html?tag=crashopen") is not None and after.code == 0 and probe in after.out,
          f"open exit={r.code} ({r.secs:.1f}s) out={r.out.strip()[:200]!r}; next snapshot exit={after.code} "
          f"header={after.out.splitlines()[1:2]}", "#289")
    with suppress(OSError):  # test cleanup only
        DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/close/{tid}", timeout=5).read()


def check_alert_blocks_open():
    """#289: a JS alert the page opens on its own while `wait` reads it (no act, so abx does not answer it) stays up
    after that command. With no DevTools session on the tab, Chrome 158 answers a background window's alert at once
    (`evidence/issues/289-crashed-tab-open/r1-coder/repro/spike_late.txt`, `spike_late_wait.txt`). It is no crash:
    Chrome's navigation would close it unseen, so `open` still hands it to the user and sends nothing. Own agent and
    ABX_HOME, after the action-log check; its window is closed afterwards."""
    home = RUN / "home-dl"
    env = dict(ENV, ABX_AGENT="dl", ABX_HOME=str(home))
    o = abx("open", BASE + "/latealert.html", env=env)
    tid = json.loads((home / "agents" / "dl.json").read_text())["targetId"]
    w = abx("wait", "--text", "never on this page", "--timeout", "8", env=env)  # the page alerts 4 s after loading
    r = abx("open", BASE + "/page2.html?tag=pastalert", env=env)
    t = page_target(tid)
    check("crash: a JS alert a page opens on its own while `abx wait` reads it stays up and hands that wait and the "
          "next `abx open` off (exit 3, `page not responding`): the alert is still up, and the tab neither navigates "
          "nor sends the request (#289)",
          o.code == 0 and "dialog:" not in o.out and w.code == 3 and r.code == 3
          and r.line1.startswith("error: page not responding (JS dialog open, or page hung)")
          and t.get("title") == "Late alert" and t.get("url", "").endswith("/latealert.html")
          and doc_request("/page2.html?tag=pastalert") is None,
          f"first open exit={o.code} out={o.out.strip()[:120]!r}; wait exit={w.code} ({w.secs:.1f}s) line1={w.line1!r}; "
          f"open with the alert up exit={r.code} ({r.secs:.1f}s) "
          f"line1={r.line1!r}; tab after: title={t.get('title')!r} url={t.get('url')!r}", "#289; #11")
    with suppress(OSError):  # test cleanup only
        DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/close/{tid}", timeout=5).read()


def requests_in(path, r):
    """GETs of `path` the server logged while command `r` ran."""
    return [rec for rec in map(json.loads, HDRLOG.read_text().splitlines())
            if rec.get("path") == path and r.t0 * 1000 <= rec["wall"] <= r.t1 * 1000]


def check_download():
    """#290: a click on a link to an attachment, then an `open` of its URL, each make Chrome save the file and leave the
    tab on dl.html. Each says so, exits 0 and saves one file, in the throwaway profile's download folder (DOWNLOADS),
    never ~/Downloads. Own agent and ABX_HOME, after the action-log check; its window is closed afterwards."""
    home = RUN / "home-save"
    env = dict(ENV, ABX_AGENT="save", ABX_HOME=str(home))
    page = BASE + "/dl.html"

    def users():
        return sorted(p.name for p in Path("~/Downloads").expanduser().iterdir() if p.name.startswith("statement"))
    theirs = users()
    abx("open", page, env=env)
    s = abx("snapshot", env=env)
    tid = json.loads((home / "agents" / "save.json").read_text())["targetId"]
    for name, argv in (("download: a click on dl.html's link to statement.csv (sent as an attachment) prints ok, "
                        "`download: statement.csv (completed)` and the url of dl.html, exit 0; the server gets one "
                        "request and exactly one 26-byte file is saved, in the run's download folder, none in "
                        "~/Downloads (#290)", ("click", ref(s.out, "link", "Download statement") or "e0")),
                       ("download: `abx open` of statement.csv prints ok, `download: statement.csv (completed)` and "
                        "the url of dl.html, exit 0 (main: `navigation failed: net::ERR_ABORTED`, exit 1); the server "
                        "gets one request and exactly one 26-byte file is saved, in the run's download folder, none "
                        "in ~/Downloads (#290)", ("open", BASE + "/statement.csv"))):
        before = set(os.listdir(DOWNLOADS))
        r = abx(*argv, env=env)
        new = sorted(set(os.listdir(DOWNLOADS)) - before)
        sizes = [(DOWNLOADS / n).stat().st_size for n in new]
        gets = requests_in("/statement.csv", r)
        check(name, r.code == 0 and r.line1 == "ok"
              and "download: statement.csv (completed)" in r.out.splitlines() and f"url={page} " in r.out
              and len(gets) == 1 and len(new) == 1 and sizes == [26] and users() == theirs,
              f"{argv[0]} exit={r.code} ({r.secs:.1f}s) out={r.out.strip()[:240]!r}; server GETs={len(gets)}; "
              f"new files={new} sizes={sizes}; ~/Downloads statement* {theirs} -> {users()}", "#290")
    with suppress(OSError):  # test cleanup only
        DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/close/{tid}", timeout=5).read()


def check_prerender():
    """#233: Chrome shows a page it prerendered (speculation rules) in the agent tab. The tab keeps its target id, and its
    main frame keeps the prerendered page's id. Chrome prerenders only for a tab with no DevTools session, so the start
    page goes to the results 4 s after the click, between commands. Nor does it for a hidden window: with the screen
    locked it starts no prerender, and the check is not exercised (`evidence/issues/233-prerender-frame-id/r1-coder/
    repro/spike_headful_*.txt`). Own agent and ABX_HOME, after the action-log check; its window is closed afterwards."""
    home = RUN / "home-pre"
    env = dict(ENV, ABX_AGENT="pre", ABX_HOME=str(home))
    detail = BASE + "/prerender-detail.html"
    abx("open", BASE + "/prerender.html", env=env)
    abx("click", ref(abx("snapshot", env=env).out, "button", "Search") or "e0", env=env)
    time.sleep(8)  # the page goes to the results 4 s after the click, while no abx command runs
    s = abx("snapshot", env=env)
    c = abx("click", ref(s.out, "link", "First result") or "e0", env=env)
    t = abx("text", env=env)
    s2 = abx("snapshot", env=env)
    k = abx("click", ref(s2.out, "button", "Save") or "e0", env=env)
    t2 = abx("text", env=env)
    tid = json.loads((home / "agents" / "pre.json").read_text())["targetId"]
    head = s2.out.splitlines()[1:2]
    purpose = hget(doc_request("/prerender-detail.html"), "Sec-Purpose") or ""
    check("prerender: prerender-list.html loads while no abx command runs and Chrome prerenders its first link "
          "(speculation rules); `click` on that link prints the detail page's url and title with no `settle:` line, "
          "and the page says it was prerendered and activated; then `text` prints its list, `snapshot` heads with its "
          "url and title, and `click` on its Save button lands as a trusted click (#233; main: `settle: timeout`, "
          "`url=?`, empty text, `stale ref`)",
          s.code == 0 and "/prerender-list.html · Prerender results" in s.out and c.code == 0
          and f"url={detail} title=Prerender detail" in c.out.splitlines() and "settle:" not in c.out
          and t.code == 0 and "prerendered: true, activated" in t.out and "Fare 210 EUR" in t.out
          and s2.code == 0 and head == [f"{detail} · Prerender detail"] and k.code == 0 and k.line1 == "ok"
          and "Saved (trusted)" in t2.out,
          f"results snapshot exit={s.code}; click exit={c.code} ({c.secs:.1f}s) out={c.out.strip()[:200]!r}; "
          f"text exit={t.code} out={t.out.strip()[:160]!r}; snapshot exit={s2.code} head={head}; Save click "
          f"exit={k.code} line1={k.line1!r}; text after it={t2.out.strip()[-60:]!r}; detail GET Sec-Purpose="
          f"{purpose!r}", "#233", locked_out="prerender" not in purpose)
    with suppress(OSError):  # test cleanup only
        DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/close/{tid}", timeout=5).read()


# issue #235: a site that answers slowly. Once a navigation to it has started, Chrome holds abx's calls to the page until
# the page arrives; that is a slow page, not a hung one.
SLOW_PORT = WEB_PORT + 7
SLOW_HITS = []  # (time, path) of document requests (favicon excluded)


class Slow(http.server.BaseHTTPRequestHandler):
    """/start links to /slow17, which answers after 17 s and links to /next; /next sets a cookie, so Chrome drops the
    no-store /slow17 from its back/forward cache and `back` must fetch it again (#171). /slow33 answers after 33 s."""

    def do_GET(self):
        if self.path == "/favicon.ico":
            return self.send_error(404)
        SLOW_HITS.append((time.time(), self.path))
        secs = {"/slow17": 17, "/slow33": 33}.get(self.path, 0)
        time.sleep(secs)
        link = {"/start": ("/slow17", "Slow page"), "/slow17": ("/next", "Next page")}.get(self.path)
        body = (f"<!doctype html><title>{self.path}</title><p>took {secs} s</p>"
                + (f'<a href="{link[0]}">{link[1]}</a>' if link else "")).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        if self.path == "/next":
            self.send_header("Set-Cookie", f"seen={time.time()}")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def check_slow_page():
    """#235: a click to a page that answers after 17 s, then `back` to it after Chrome dropped it from its cache, ride
    out the 15 s call timeout; an `open` past its own 30 s says the page is still loading, and `wait` gets the page.
    Own agent and ABX_HOME, after the action-log check; its window is closed afterwards."""
    home = RUN / "home-slow"
    env = dict(ENV, ABX_AGENT="slow", ABX_HOME=str(home))
    site = f"http://127.0.0.1:{SLOW_PORT}"
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", SLOW_PORT), Slow)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def hits(path):
        return sum(p == path for _, p in SLOW_HITS)
    try:
        o = abx("open", site + "/start", env=env)
        tid = json.loads((home / "agents" / "slow.json").read_text())["targetId"]
        s = abx("snapshot", env=env)
        c = abx("click", ref(s.out, "link", "Slow page") or "e0", env=env)
        check("slow page: `click` on a link to a page whose site answers after 17 s (past abx's 15 s call timeout) "
              "exits 0 with a url= or url=? line, not the exit-3 `page not responding` hand-off (#235)",
              o.code == 0 and c.code == 0 and c.line1 == "ok"
              and (f"url={site}/slow17 " in c.out or "url=? " in c.out),
              f"open exit={o.code}; click exit={c.code} ({c.secs:.1f}s) out={c.out.strip()[:240]!r}", "#235")
        n = abx("snapshot", env=env)
        t = abx("click", ref(n.out, "link", "Next page") or "e0", env=env)
        b = abx("back", env=env)
        check("slow page: then `click` the next page (it sets a cookie, so Chrome must fetch the slow page again) and "
              "`back`: back exits 0 with `url=<slow page>` or `settle: timeout` after more than 15 s, and the server "
              "sees the slow page twice (#235)",
              t.code == 0 and b.code == 0 and b.line1 == "ok" and b.secs > 15
              and (f"url={site}/slow17 " in b.out or "settle: timeout" in b.out) and hits("/slow17") == 2,
              f"next click exit={t.code} out={t.out.strip()[:160]!r}; back exit={b.code} ({b.secs:.1f}s) "
              f"out={b.out.strip()[:240]!r}; server GETs of /slow17={hits('/slow17')}", "#235")
        r = abx("open", site + "/slow33", env=env)
        w = abx("wait", "--text", "took 33 s", "--timeout", "60", env=env)
        check("slow page: `abx open` of a page whose site answers after 33 s (past open's 30 s) exits 1 with `the "
              "page is still loading`, not 3; then `wait --text` for its text exits 0, and the server sees the page "
              "once (#235)",
              r.code == 1 and r.line1.startswith("error: the page is still loading")
              and w.code == 0 and f"url={site}/slow33 " in w.out and hits("/slow33") == 1,
              f"open exit={r.code} ({r.secs:.1f}s) line1={r.line1!r}; wait exit={w.code} ({w.secs:.1f}s) "
              f"out={w.out.strip()[:200]!r}; server GETs of /slow33={hits('/slow33')}", "#235")
        with suppress(OSError):  # test cleanup only
            DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/close/{tid}", timeout=5).read()
    finally:
        srv.shutdown()


NEVER_PORT = WEB_PORT + 8


class Never(http.server.BaseHTTPRequestHandler):
    """#235: /never answers after 600 s, later than the run; anything else at once."""

    def do_GET(self):
        if self.path == "/never":
            time.sleep(600)
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(f"<!doctype html><title>{self.path}</title><p>{self.path}</p>".encode())

    def log_message(self, *a):
        pass


def check_leave_loading():
    """#235: a tab still loading a page whose site never answers is not a dead end: `open` of another URL navigates
    away. Own agent and ABX_HOME, after the action-log check; its window is closed afterwards."""
    home = RUN / "home-leave"
    env = dict(ENV, ABX_AGENT="leave", ABX_HOME=str(home))
    site = f"http://127.0.0.1:{NEVER_PORT}"
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", NEVER_PORT), Never)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        n = abx("open", site + "/never", env=env)
        o = abx("open", site + "/after", env=env)
        check("slow page: while a page whose site never answers is still on its way (`abx open` of it exits 1 `the "
              "page is still loading`), `abx open` of another page leaves it: exit 0 with that page's url= line (#235)",
              n.code == 1 and n.line1.startswith("error: the page is still loading")
              and o.code == 0 and o.line1 == "ok" and f"url={site}/after " in o.out,
              f"open /never exit={n.code} ({n.secs:.1f}s) line1={n.line1!r}; open /after exit={o.code} ({o.secs:.1f}s) "
              f"out={o.out.strip()[:200]!r}", "#235")
        tid = json.loads((home / "agents" / "leave.json").read_text())["targetId"]
        with suppress(OSError):  # test cleanup only
            DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/close/{tid}", timeout=5).read()
        # #334: `back` in a tab still loading goes to the entry before the one Chrome's history marks current, the page
        # the tab still shows. Own agent and ABX_HOME, so its window's history holds only /a and /b
        bhome = RUN / "home-leave-back"
        benv = dict(ENV, ABX_AGENT="leaveback", ABX_HOME=str(bhome))
        steps = [abx("open", site + path, env=benv) for path in ("/a", "/b", "/never")]
        b = abx("back", env=benv)
        check("back while loading: after `open` /a and `open` /b, `open` of a page whose site never answers exits 1 "
              "`the page is still loading`; then `back` exits 0 with url= of /a, the entry before /b, the page the "
              "tab still shows (#334)",
              [s.code for s in steps] == [0, 0, 1]
              and steps[2].line1.startswith("error: the page is still loading")
              and b.code == 0 and b.line1 == "ok" and f"url={site}/a " in b.out,
              f"open /a, /b, /never exits={[s.code for s in steps]} ({steps[2].secs:.1f}s); back exit={b.code} "
              f"({b.secs:.1f}s) out={b.out.strip()[:200]!r}", "#334")
        btid = json.loads((bhome / "agents" / "leaveback.json").read_text())["targetId"]
        with suppress(OSError):  # test cleanup only
            DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/close/{btid}", timeout=5).read()
    finally:
        srv.shutdown()


# issue #336: a link that opens a new tab on a slow site. Until the site sends the page, Chrome shows an empty document
# in the tab and answers reads there at once (it holds them only in a tab whose page has committed, #235).
NEWTAB_PORT = WEB_PORT + 9
NEWTAB_SEND = threading.Event()  # set by the check: the site may send /held


class NewTab(http.server.BaseHTTPRequestHandler):
    """/opener links target=_blank to /held, which the site sends only once NEWTAB_SEND is set (at most 120 s)."""

    def do_GET(self):
        if self.path == "/favicon.ico":
            return self.send_error(404)
        if self.path == "/held":
            NEWTAB_SEND.wait(120)
        body = '<a href="/held" target="_blank">Held page</a>' if self.path == "/opener" else "<p>held page arrived</p>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(f"<!doctype html><title>{self.path}</title>{body}".encode())

    def log_message(self, *a):
        pass


def check_new_tab_loading():
    """#336: `click` on a target=_blank link whose site has not sent the page names the URL the new tab is loading and
    says the page is still loading; `snapshot` there says so too; once the site sends it, `wait --text` finds it. Own
    agent and ABX_HOME, after the action-log check; its tabs are closed afterwards."""
    home = RUN / "home-newtab"
    env = dict(ENV, ABX_AGENT="newtab", ABX_HOME=str(home))
    site = f"http://127.0.0.1:{NEWTAB_PORT}"
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", NEWTAB_PORT), NewTab)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    tids = []
    try:
        o = abx("open", site + "/opener", env=env)
        tids.append(json.loads((home / "agents" / "newtab.json").read_text())["targetId"])
        s = abx("snapshot", env=env)
        c = abx("click", ref(s.out, "link", "Held page") or "e0", env=env)
        tids.append(json.loads((home / "agents" / "newtab.json").read_text())["targetId"])
        check("new tab: `click` on a target=_blank link to a page its site has not sent yet exits 0 with `new tab: "
              "<that url>` and `url=? (page still loading; run snapshot)`, and no line of its output names "
              "about:blank (#336)",
              o.code == 0 and c.code == 0 and c.line1 == "ok" and f"new tab: {site}/held\n" in c.out
              and "\nurl=? (page still loading; run snapshot)\n" in c.out and "about:blank" not in c.out,
              f"open exit={o.code}; click exit={c.code} ({c.secs:.1f}s) out={c.out.strip()[:240]!r}", "#336")
        n = abx("snapshot", env=env)
        NEWTAB_SEND.set()
        w = abx("wait", "--text", "held page arrived", "--timeout", "30", env=env)
        check("new tab: then `snapshot` in that tab exits 1 with `the page is still loading`; once the site sends the "
              "page, `wait --text` for its text exits 0 with its url= line (#336)",
              n.code == 1 and n.line1.startswith("error: the page is still loading")
              and w.code == 0 and f"url={site}/held " in w.out,
              f"snapshot exit={n.code} ({n.secs:.1f}s) out={n.out.strip()[:200]!r}; wait exit={w.code} ({w.secs:.1f}s) "
              f"out={w.out.strip()[:200]!r}", "#336")
    finally:
        NEWTAB_SEND.set()
        for tid in tids:
            with suppress(OSError):  # test cleanup only
                DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/close/{tid}", timeout=5).read()
        srv.shutdown()


def check_cut_emoji():
    """#163: cutemoji.html cuts a review between the two halves of an emoji (a lone surrogate), in the page text, then
    in the title. Every command there must still print ok, exit 0 and log one row, and the click land once."""
    def logged():
        return sum(len(f.read_text().splitlines()) for f in (HOME / "runs").glob("*/actions.jsonl"))

    for name, tag in (("cut emoji in the page text: open, snapshot, text, click each print ok, exit 0, log one row; "
                       "one click (#163)", "cutbody"),
                      ("cut emoji in document.title: open, snapshot, text, click each print ok, exit 0, log one row; "
                       "one click (#163)", "cuttitle")):
        before = logged()
        o = abx("open", f"{BASE}/cutemoji.html?tag={tag}")
        s = abx("snapshot")
        t = abx("text")
        c = abx("click", ref(s.out, "button", "Send reply") or "e0")
        rows = logged() - before
        clicks = wait_for(lambda: [x for x in clicks_in(c) if x["el"] == "reply"])
        rs = {"open": o, "snapshot": s, "text": t, "click": c}
        check(name, all(r.code == 0 and r.line1 == "ok" for r in rs.values()) and rows == 4
              and "Loved the noodles" in s.out and len(clicks) == 1,
              f"{ {k: (r.code, r.line1) for k, r in rs.items()} } log rows={rows} clicks on reply={len(clicks)} "
              f"cut line={next((ln.strip() for ln in s.out.splitlines() if 'noodles' in ln), None)!r} "
              f"stderr tail={[r.err.strip()[-120:] for r in rs.values() if r.code]}", "#163 lone surrogate in output")


def check_sticky():
    """#174: sticky.html has a 120 px sticky header and a 90 px fixed footer over rows. A click point under either bar
    is wheeled toward mid-screen by abx itself, then pressed clear of the bar; under a full-page backdrop (?backdrop)
    the link is refused at once: no wheel event and no mousedown reach the page."""
    def probe(tag):
        return wait_for(lambda: page_line("sticky.html", tag)) or {"x": {}, "inner": [0, 0]}

    o = abx("open", BASE + "/sticky.html?tag=hdr")
    sc = abx("scroll", "down", "300")
    s = abx("snapshot")
    time.sleep(1.2)
    w0 = probe("hdr")["x"].get("wheels")
    r = abx("click", ref(s.out, "button", "Row under header") or "e0")
    cl = wait_for(lambda: [c for c in clicks_in(r) if c["el"] == "hdrrow"])
    time.sleep(1.2)
    pl = probe("hdr")
    check("sticky: a row under the sticky header (after `scroll down 300`) is clicked after abx's own wheel, the "
          "press below the header (#174)",
          o.code == 0 and sc.code == 0 and s.code == 0 and r.code == 0 and len(cl) == 1
          and cl[0]["y"] >= 120 and (pl["x"].get("wheels") or 0) > (w0 or 0) and pl["x"].get("scrollNoWheel") == 0,
          f"exits open/scroll/snapshot/click={o.code}/{sc.code}/{s.code}/{r.code} line1={r.line1!r} "
          f"press clientY={[c['y'] for c in cl]} wheels {w0} -> {pl['x'].get('wheels')} "
          f"scrollY={pl.get('scrollY')} scrollNoWheel={pl['x'].get('scrollNoWheel')}", "#174; C7/C11")

    o = abx("open", BASE + "/sticky.html?tag=ftr")
    s = abx("snapshot")
    r = abx("click", ref(s.out, "button", "Row under footer") or "e0")
    cl = wait_for(lambda: [c for c in clicks_in(r) if c["el"] == "ftrrow"])
    time.sleep(1.2)
    pl = probe("ftr")
    check("sticky: a row under the fixed footer (fresh load) is clicked after abx's own wheel, the press above the "
          "footer (#174)",
          o.code == 0 and s.code == 0 and r.code == 0 and len(cl) == 1
          and cl[0]["y"] < pl["inner"][1] - 90 and (pl["x"].get("wheels") or 0) > 0
          and pl["x"].get("scrollNoWheel") == 0,
          f"exits open/snapshot/click={o.code}/{s.code}/{r.code} line1={r.line1!r} press clientY={[c['y'] for c in cl]} "
          f"inner={pl['inner']} wheels={pl['x'].get('wheels')} scrollY={pl.get('scrollY')} "
          f"scrollNoWheel={pl['x'].get('scrollNoWheel')}", "#174; C7/C11")

    o = abx("open", BASE + "/sticky.html?tag=bd&backdrop=1")
    s = abx("snapshot")
    r = abx("click", ref(s.out, "link", "Footer link") or "e0")
    time.sleep(1.2)
    pl = probe("bd")
    check("sticky: a link in the footer band under a full-page backdrop is refused (`covered by div`) with no wheel "
          "and no mousedown (#174)",
          o.code == 0 and s.code == 0 and r.code == 1
          and r.line1 == "error: not clickable (covered by div)" and pl["x"].get("wheels") == 0
          and pl["x"].get("clicks") == [],
          f"exits open/snapshot/click={o.code}/{s.code}/{r.code} line1={r.line1!r} wheels={pl['x'].get('wheels')} "
          f"mousedowns={pl['x'].get('clicks')}", "#174; D9")


def check_strip():
    """#182: strip.html has a 700 px overflow-x:auto strip of 30 date buttons and counts the page's wheel input per
    axis. `Dec 8` (past the strip's right edge, inside the viewport), `Dec 25` (past the viewport's right edge), then
    `Dec 3` (by then past the strip's left edge) are clicked after abx wheels the strip sideways itself: the page shows
    `picked N`, its wheel count moved on x only, the mousedown is on the button. `Away button`, off screen with no
    scroller around it, is refused with no sideways wheel and no mousedown; `Menu item`, position:fixed inside the strip
    and shown beside it, is clicked with no sideways wheel."""
    def read():
        t = abx("text")
        m, picked = re.search(r"wheel dx=(-?\d+) dy=(-?\d+)", t.out), re.search(r"picked (\S+)", t.out)
        return (int(m[1]), int(m[2])) if m else (None, None), picked[1] if picked else None

    o = abx("open", BASE + "/strip.html?tag=strip")
    s = abx("snapshot")
    (dx, dy), _ = read()
    for name, n, sign in (("strip: `Dec 8`, past the right edge of a 700 px overflow-x:auto strip inside the "
                           "viewport, is clicked after abx wheels the strip sideways: the page shows `picked 8` and "
                           "saw wheel input on x only (#182)", 8, 1),
                          ("strip: `Dec 25`, past the viewport's right edge, is clicked after a sideways wheel: the "
                           "page shows `picked 25` and saw wheel input on x only (#182)", 25, 1),
                          ("strip: `Dec 3`, by then past the strip's left edge, is clicked after a leftward sideways "
                           "wheel: the page shows `picked 3` (#182)", 3, -1)):
        r = abx("click", ref(s.out, "button", f"Dec {n}") or "e0")
        cl = wait_for(lambda: [c for c in clicks_in(r) if c["el"] == f"d{n}"])
        (dx2, dy2), picked = read()
        check(name, o.code == 0 and s.code == 0 and r.code == 0 and picked == str(n) and len(cl) == 1
              and None not in (dx, dx2) and (dx2 - dx) * sign > 0 and dy2 == dy,
              f"exits open/snapshot/click={o.code}/{s.code}/{r.code} line1={r.line1!r} picked={picked!r} "
              f"wheel dx {dx} -> {dx2}, dy {dy} -> {dy2} mousedowns={[c['el'] for c in clicks_in(r)]}",
              "#182; C7/C11")
        dx, dy = dx2, dy2

    r = abx("click", ref(s.out, "button", "Away button") or "e0")
    time.sleep(1.2)
    (dx2, dy2), picked = read()
    check("strip: a button pushed off screen (left:-400px) with no scroller around it is refused (`off-screen`): no "
          "mousedown, no sideways wheel (#182)",
          r.code == 1 and r.line1 == "error: not clickable (off-screen)" and dx2 == dx
          and picked == "3" and not clicks_in(r),
          f"exit={r.code} line1={r.line1!r} picked={picked!r} wheel dx {dx} -> {dx2}, dy {dy} -> {dy2} "
          f"mousedowns={[c['el'] for c in clicks_in(r)]}", "#182; D9")
    dx, dy = dx2, dy2

    r = abx("click", ref(s.out, "button", "Menu item") or "e0")
    cl = wait_for(lambda: [c for c in clicks_in(r) if c["el"] == "menuitem"])
    (dx2, dy2), picked = read()
    check("strip: a position:fixed menu item inside the strip, shown past its edge, is clicked with no sideways wheel "
          "(#182)",
          r.code == 0 and picked == "menuitem" and len(cl) == 1 and dx2 == dx,
          f"exit={r.code} line1={r.line1!r} picked={picked!r} wheel dx {dx} -> {dx2}, dy {dy} -> {dy2} "
          f"mousedowns={[c['el'] for c in clicks_in(r)]}", "#182")


def check_topbar():
    """#183: topbar.html has a link at each end of a fixed bar, 12-32 px below the viewport's top edge. Ten clicks
    alternate between them: every one lands, and while they run the page logs no mouseleave of the document or <html>
    and no mouseout to no element (what exit-intent scripts listen for): the pointer never left the document."""
    o = abx("open", BASE + "/topbar.html?tag=topbar")
    s = abx("snapshot")
    links = [ref(s.out, "link", "Home") or "e0", ref(s.out, "link", "Account") or "e0"]
    rs = [abx("click", links[i % 2]) for i in range(10)]
    time.sleep(1.2)
    x = (wait_for(lambda: page_line("topbar.html", "topbar")) or {}).get("x", {})
    downs = [c["el"] for c in x.get("clicks", [])]
    leaves = [e for e in x.get("leaves", []) if rs[0].t0 * 1000 <= e["wall"] <= rs[-1].t1 * 1000]
    check("topbar: ten clicks alternating between two links 12-32 px below the viewport's top edge all land, and the "
          "page logs no document mouseleave and no mouseout to no element while they run (#183)",
          o.code == 0 and s.code == 0 and all(r.code == 0 for r in rs)
          and downs == ["home", "acct"] * 5 and "leaves" in x and leaves == [],
          f"exits open/snapshot={o.code}/{s.code} clicks={[r.code for r in rs]} mousedowns={downs} "
          f"leaves={len(leaves)} first={leaves[:4]}", "#183")


def check_rest():
    """#183 r1 verifier V1: `click 350,255` (topbar.html's "Rest here" button), `open` the page again (a new document
    under the resting pointer) and `click 350,255` again. The new page never saw the pointer, so it must see it arrive:
    >=10 mousemoves before its mousedown, the first not already at the click point."""
    rs = [abx("open", BASE + "/topbar.html?tag=rest1"), abx("click", "350,255"),
          abx("open", BASE + "/topbar.html?tag=rest2"), abx("click", "350,255")]
    time.sleep(1.2)
    x = (wait_for(lambda: page_line("topbar.html", "rest2")) or {}).get("x", {})
    clicks = x.get("clicks", [])
    check("rest: `click 350,255`, then `open` a new page and `click 350,255` again: the new page sees >=10 mousemoves "
          "before its mousedown, the first not at the click point (it never saw the pointer rest there) (#183)",
          all(r.code == 0 for r in rs) and [c["el"] for c in clicks] == ["rest"]
          and clicks[0]["moves"] >= 10 and x.get("firstMove") not in (None, [350, 255]),
          f"exits={[r.code for r in rs]} mousedowns={[(c['el'], c['x'], c['y'], c['moves']) for c in clicks]} "
          f"firstMove={x.get('firstMove')} mousemoves={x.get('mmEv')}", "#183")


def check_required():
    """#274: required.html's form has an empty required Name, a required Email holding `abc`, an optional Phone and an
    unticked required box. Chrome refuses the click on Book (the page prints the fields whose `invalid` event fired,
    the url stays); the next snapshot marks the fields that stopped it."""
    o = abx("open", BASE + "/required.html")
    s = abx("snapshot")
    c = abx("click", ref(s.out, "button", "Book") or "e0")
    s2 = abx("snapshot")
    head = (s2.out.splitlines()[1:2] or [""])[0]
    want = ["Refused: name email agree", '- textbox "Name" (required', '- textbox "Email" = "abc" (required, invalid',
            '- checkbox "I agree" (invalid', '- textbox "Phone" [']
    miss = [w for w in want if w not in s2.out]
    check("snapshot: after a submit Chrome refuses (its invalid events fire, the url stays), the empty required Name, "
          "the invalid email and the unticked required box are marked (required)/(invalid); an optional field is not "
          "(#274)",
          o.code == 0 and c.code == 0 and f"url={BASE}/required.html" in c.out and s2.code == 0
          and head.startswith(f"{BASE}/required.html ") and not miss,
          f"click exit={c.code} line1={c.line1!r} snapshot exit={s2.code} header={head!r} missing={miss} lines="
          f"{[ln.strip() for ln in s2.out.splitlines() if any(k in ln for k in ('Name', 'Email', 'Phone', 'agree'))]}",
          "abx snapshot: required/invalid states; #274")


def check_disabled():
    """#277: disabled.html has a disabled button with a tooltip, a disabled checkbox, a button in a disabled fieldset
    and an aria-disabled link. A press on a natively disabled control reaches no page script, so `click` refuses those
    before any pointer input; `hover` still moves onto the button, and the aria-disabled link still navigates."""
    o = abx("open", BASE + "/disabled.html?tag=dis")
    s = abx("snapshot")
    moves = lambda: ((page_line("disabled.html", "dis") or {}).get("x") or {}).get("mmEv")
    seen = []
    for role, name in [("button", "Continue"), ("checkbox", "Opt"), ("button", "Add cart")]:
        m0 = moves()
        r = abx("click", ref(s.out, role, name) or "e0")
        time.sleep(1.2)
        seen.append((name, r.code, r.line1, m0, moves(), clicks_in(r)))
    check("disabled: a click on a disabled button, a disabled checkbox and a button in a disabled fieldset each exits "
          "1 `not clickable (disabled)`; the page sees no mousemove and no mousedown during it (#277)",
          o.code == 0 and s.code == 0 and all(
              code == 1 and line1 == "error: not clickable (disabled)" and m0 is not None and m1 == m0 and not cl
              for _, code, line1, m0, m1, cl in seen),
          f"open exit={o.code} snapshot exit={s.code} (name, exit, line1, mousemoves before, after, mousedowns)={seen}",
          "abx click guard; #277")
    m0 = moves()
    h = abx("hover", ref(s.out, "button", "Continue") or "e0")
    time.sleep(1.2)
    m1 = moves()
    check("disabled: hover on the disabled button prints ok and the page sees the pointer move (#277)",
          h.code == 0 and h.line1 == "ok" and None not in (m0, m1) and m1 > m0 and not clicks_in(h),
          f"exit={h.code} line1={h.line1!r} mousemoves before={m0} after={m1} mousedowns={clicks_in(h)}",
          "abx hover; #277")
    c = abx("click", ref(s.out, "link", "Next step") or "e0")
    check("disabled: a click on an aria-disabled link still navigates (#277)",
          c.code == 0 and f"url={BASE}/page2.html?tag=ariadis" in c.out,
          f"exit={c.code} line1={c.line1!r} out_tail={c.out.strip()[-120:]!r}", "abx click: aria-disabled; #277")


def check_stale_refs():
    """#282: a ref names a node of the document the snapshot read, not of its URL. Each *.localhost host here is used by
    no other check, so each load below starts a renderer process that numbers its nodes from 1 again, and an old
    number names another control (evidence/issues/282-ref-document-binding/r1-coder/repro-main.txt)."""
    rows = f"http://a.localhost:{WEB_PORT}/rows.html"
    o = abx("open", rows)
    s = abx("snapshot")
    away = abx("click", ref(s.out, "link", "8:10 AM details") or "e0")
    again = abx("open", rows)
    r = abx("click", ref(s.out, "button", "Cancel 9:20 AM") or "e0")
    t = abx("text")
    check("stale ref: a ref from rows.html is refused (`stale ref, run snapshot`, exit 1) after a link to the other "
          "site and an `open` of the same URL in a new renderer process, and the page shows nothing clicked (#282)",
          o.code == 0 and s.code == 0 and away.code == 0 and "url=http://b.localhost:" in away.out
          and again.code == 0 and r.code == 1 and r.line1 == "error: stale ref, run snapshot"
          and "clicked: nothing" in t.out,
          f"away={away.out.strip()[-80:]!r} open exit={again.code} click exit={r.code} line1={r.line1!r} "
          f"text={t.out.strip()[-60:]!r}", "#282 stale ref: same URL, new process")
    s = abx("snapshot")
    only = abx("click", ref(s.out, "button", "Show 9:20 AM only") or "e0")
    r = abx("click", ref(s.out, "button", "Cancel 9:20 AM") or "e0")
    t = abx("text")
    check("stale ref: a ref from before a click that only calls history.replaceState still clicks its button (#282)",
          only.code == 0 and f"url={rows}?only=920 " in only.out and r.code == 0
          and "clicked: Cancel 9:20 AM" in t.out,
          f"replaceState click={only.out.strip()[-80:]!r} click exit={r.code} line1={r.line1!r} "
          f"text={t.out.strip()[-60:]!r}", "#282 stale ref: same document, new URL")
    o = abx("open", BASE + "/booking.html")
    w = abx("wait", "--text", "Step 1: your details", "--timeout", "10")
    s = abx("snapshot")
    go = abx("click", fref(s.out, "link", "Continue to payment") or "e0")
    w2 = abx("wait", "--text", "Step 2: payment", "--timeout", "10")  # reads step 2's AX tree: its nodes get numbers
    r = abx("click", fref(s.out, "button", "Help") or "e0")
    t = abx("text")
    check("stale ref: a ref from step 1 of booking.html's cross-site widget is refused after the frame goes to step 2 "
          "on another site, and step 2 shows nothing clicked (#282)",
          o.code == 0 and w.code == 0 and go.code == 0 and w2.code == 0 and r.code == 1
          and r.line1 == "error: stale ref, run snapshot" and "Step 2: payment" in t.out and "clicked: nothing" in t.out,
          f"waits={w.code},{w2.code} continue exit={go.code} click exit={r.code} line1={r.line1!r} "
          f"text={t.out.strip()[-80:]!r}", "#282 stale ref: frame, new document in a new process")


def check_date_field():
    """#283: dates.html's Tee date holds 2027-01-02 on each load. Typed into the field's own ref, the keys must start in
    its first part (Month) wherever a click in its box would land: on main they start in the part the click hits
    (evidence/issues/283-date-field-type/r1-coder/main-repro.txt: 162029-01-02 and `ok`)."""
    def value(out):
        m = re.search(r'^\s*- Date "Tee date" = "(.*?)"', out, re.M)
        return m and m[1]

    def iso(text):
        return f"{text[6:]}-{text[:2]}-{text[3:5]}"

    runs = []
    for text in ("01/15/2028", "02/16/2029", "03/17/2030", "04/18/2031", "05/19/2032"):
        o = abx("open", BASE + "/dates.html")
        s = abx("snapshot", "--all")
        t = abx("type", ref(s.out, "Date", "Tee date") or "e0", text, "--clear")
        a = abx("snapshot", "--all")
        runs.append((text, [o.code, s.code, t.code, a.code], t.line1, value(a.out)))
    check("type: `type <Date ref from snapshot --all> \"MM/DD/YYYY\" --clear` on dates.html sets that date, 5 of 5 "
          "runs, a fresh load each (#283)",
          all(codes == [0, 0, 0, 0] and line1 == "ok" and got == iso(text)
              for text, codes, line1, got in runs),
          f"runs={runs}", "abx type: a date field's ref; #283")
    part = []
    for text, flags in (("06/20/2029", ["--clear"]), ("07/21/2030", [])):
        o = abx("open", BASE + "/dates.html")
        s = abx("snapshot")
        t = abx("type", ref(s.out, "spinbutton", "Month Month") or "e0", text, *flags)
        a = abx("snapshot", "--all")
        part.append((text, flags, [o.code, s.code, t.code, a.code], value(a.out)))
    check("type: the same text typed into the date field's `spinbutton \"Month Month\"` ref sets the full date, with "
          "and without --clear (#283)",
          all(codes == [0, 0, 0, 0] and got == iso(text) for text, _, codes, got in part),
          f"runs={part}", "abx type: a date field's Month part; #283")


def check_hidden_date_field():
    """#312: hiddendate.html hides every part of its date and time fields (::-webkit-datetime-edit display:none), as a
    page that draws its own date text can. A click on such a field focuses no part, and the keys change nothing: main
    printed `ok` and kept the value (evidence/issues/312-date-field-no-part/r1-coder/repro/repro-main.txt)."""
    o = abx("open", BASE + "/hiddendate.html?tag=hdate")
    s = abx("snapshot", "--all")
    moves = lambda: ((page_line("hiddendate.html", "hdate") or {}).get("x") or {}).get("mmEv")
    seen = []
    for role, name, text in [("Date", "Trip date", "02/16/2029"), ("InputTime", "Trip time", "11:30 PM")]:
        field = ref(s.out, role, name) or "e0"
        m0 = moves()
        t = abx("type", field, text, "--clear")
        time.sleep(1.2)
        seen.append((name, t.code, t.line1, f"error: cannot type into {field} (date or time field shows no part)", m0,
                     moves(), clicks_in(t), keys_in(t)))
    a = abx("snapshot", "--all")
    values = re.findall(r'^\s*- (?:Date|InputTime) "Trip (?:date|time)" = "(.*?)"', a.out, re.M)
    check("type: on hiddendate.html, whose date and time fields show no part (::-webkit-datetime-edit display:none), "
          "`type <field ref> <text> --clear` exits 1 `cannot type into <ref> (date or time field shows no part)`; the "
          "page sees no mousemove, mousedown or key, and `snapshot --all` still shows 2027-01-02 and 10:05 (#312)",
          o.code == 0 and s.code == 0 and a.code == 0 and values == ["2027-01-02", "10:05"]
          and all(code == 1 and line1 == want and m0 is not None and m1 == m0 and not cl and not ks
                  for _, code, line1, want, m0, m1, cl, ks in seen),
          f"open exit={o.code} snapshots={s.code},{a.code} values after={values} "
          f"(name, exit, line1, wanted line1, mousemoves before, after, mousedowns, keys)={seen}",
          "abx type: a date or time field that shows no part; #312")


def check_type_settle():
    """#345: typesettle.html's combobox lists three suggestions 900 ms after the last key (a 300 ms debounce, then a
    600 ms fake fetch). `type --settle` returns once the page has settled, so a `snapshot` at once lists them; settle
    only reads the page, so the page sees no input but the field's click and the typed keys. Main's `type` followed by
    `snapshot` lists none (evidence/issues/345-type-settle/r1-coder/)."""
    places = ["San Francisco, CA", "San Fernando, CA", "San Felipe, Baja California"]

    def typed(r):
        return "".join(k["key"] for k in keys_in(r) if k["ty"] == "d" and len(k["key"]) == 1)

    runs = []
    for i in range(3):
        o = abx("open", f"{BASE}/typesettle.html?tag=settle{i}")
        s = abx("snapshot")
        t = abx("type", ref(s.out, "combobox", "Where to?") or "e0", "San F", "--settle")
        a = abx("snapshot")
        wait_for(lambda: typed(t) == "San F")
        runs.append({"exits": [o.code, s.code, t.code, a.code], "type_s": round(t.secs, 2),
                     "options": [na for ro, na, _, _ in refs(a.out) if ro == "option"], "keys": typed(t),
                     "presses": len(clicks_in(t))})
    check("type --settle: `type <combobox ref> \"San F\" --settle` on typesettle.html, then `snapshot` at once, lists "
          "the three suggestions the page shows 900 ms after the last key, 3 of 3 fresh loads (#345)",
          all(r["exits"] == [0, 0, 0, 0] and r["options"] == places for r in runs), f"runs={runs}",
          "abx type --settle; #345")
    check("type --settle: in those runs the page saw one mousedown and the keydowns of `San F` from `type`, no other "
          "input during the settle (#345)",
          all(r["keys"] == "San F" and r["presses"] == 1 for r in runs), f"runs={runs}",
          "abx type --settle: settle sends no input; #345")


def check_range_thumb():
    """#346: rangethumb.html's ranges (0-1000) hold 0, 500 and 1000, 250 on a vertical one and 750 under a 44 px custom
    thumb, on each load. Chrome moves the thumb to a press anywhere else on the range, which sets a new value, so
    `click` must press inside the thumb: the value stays, the range takes focus, and the page sees one trusted
    mousedown inside the thumb's box."""
    ranges = [("low", "Min price", "0"), ("mid", "Mid price", "500"), ("high", "Max price", "1000"),
              ("vol", "Volume", "250"), ("big", "Budget", "750")]

    def slider(out, name):
        m = re.search(rf'^\s*- slider "{name}" = "(.*?)"(?: \(([a-z, ]+)\))? \[', out, re.M)
        return m and [m[1], m[2] or ""]

    runs = []
    for i in range(5):
        o = abx("open", f"{BASE}/rangethumb.html?tag=range{i}")
        s = abx("snapshot")
        thumbs = thumb_boxes("rangethumb.html")
        for rid, name, start in ranges:
            c = abx("click", ref(s.out, "slider", name) or "e0")
            a = abx("snapshot")
            runs.append({"load": i, "range": name, "start": start, "exits": [o.code, s.code, c.code, a.code],
                         "after": slider(a.out, name), "thumb": [round(v, 1) for v in thumbs.get(rid, [])], "cmd": c})
    time.sleep(1.5)  # the last load's probe post
    for r in runs:
        c = r.pop("cmd")
        r["downs"] = [[d["x"], d["y"], d.get("tr")] for d in clicks_in(c) if d["page"].endswith("/rangethumb.html")]
        r["events"] = [[e["ty"], e["value"]] for l in latest_per_page() if l["page"].endswith("/rangethumb.html")
                       for e in in_window(l["x"]["changes"], c)]

    def inside(r):
        (x, y, tr), (bx, by, bw, bh) = (r["downs"] or [[None] * 3])[0], r["thumb"] or [0, 0, 0, 0]
        return len(r["downs"]) == 1 and tr is True and bx <= x < bx + bw and by <= y < by + bh

    check("range: `click <slider ref>` on each of rangethumb.html's five ranges (0-1000: at 0, 500 and 1000, a "
          "vertical one at 250, a 44 px custom thumb at 750) exits 0, and the next snapshot shows the value it had, "
          "with no input or change event, 5 of 5 fresh loads (#346)",
          all(r["exits"] == [0, 0, 0, 0] and r["after"] and r["after"][0] == r["start"]
              and not r["events"] for r in runs),
          f"runs={[(r['load'], r['range'], r['exits'], r['after'], r['events']) for r in runs]}",
          "abx click: a range's thumb; #346")
    check("range: in those runs the snapshot right after each click marks the clicked range (focused) (#346)",
          all(r["after"] and "focused" in r["after"][1].split(", ") for r in runs),
          f"runs={[(r['load'], r['range'], r['after']) for r in runs]}", "abx click: a range's thumb; #346")
    check("range: in those runs each click is one trusted mousedown whose point lies inside the range's thumb box, "
          "read from its user-agent shadow tree before the click (#346)",
          all(inside(r) for r in runs),
          f"runs={[(r['load'], r['range'], r['thumb'], r['downs']) for r in runs]}", "abx click: a range's thumb; #346")


def check_settings():
    """#363: settings.html has three switches and a Save button. Save shows "Saved" in a role=status element for 3 s
    after a 400 ms fake request, and writes the saved settings to #saved, which `text` prints as `Stored settings: …`.
    Each run is a fresh load, so a "Saved" from an earlier run cannot answer its wait."""
    switches = {"weekly": "Email me weekly", "news": "Product news", "alerts": "Security alerts"}

    def states(out, name):
        m = re.search(rf'^\s*- switch "{name}"(?: = ".*?")?(?: \(([a-z, ]+)\))? \[', out, re.M)
        return m and (m[1] or "").split(", ")

    runs = []
    for key, name in switches.items():
        stored = "Stored settings: " + " ".join(f"{k}={'on' if k == key else 'off'}" for k in switches)
        for i in range(3):
            o = abx("open", f"{BASE}/settings.html?tag=set-{key}{i}")
            s = abx("snapshot")
            c = abx("click", ref(s.out, "switch", name) or "e0")
            a = abx("snapshot")
            v = abx("click", ref(a.out, "button", "Save") or "e0")
            w = abx("wait", "--text", "Saved")
            t = abx("text")
            runs.append({"switch": name, "exits": [x.code for x in (o, s, c, a, v, w, t)],
                         "before": states(s.out, name), "after": states(a.out, name),
                         "wait": [w.line1, round(w.secs, 2)], "stored": stored in t.out})
    check("settings: on settings.html, `click` a switch (a checkbox input, a button and a div, each role=switch), "
          "then `snapshot` marks it (checked); `click` Save, then `wait --text \"Saved\"` prints ok within 1 s and "
          "`text` shows the change in #saved, 3 of 3 fresh loads per switch (#363)",
          all(r["exits"] == [0] * 7 and r["before"] is not None and "checked" not in r["before"]
              and r["after"] and "checked" in r["after"] and r["wait"][0] == "ok"
              and r["wait"][1] < 1 and r["stored"] for r in runs),
          f"runs={runs}", "#363 settings journey")
    o = abx("open", f"{BASE}/settings.html?tag=set-nosave")
    s = abx("snapshot")
    c = abx("click", ref(s.out, "switch", switches["weekly"]) or "e0")
    w = abx("wait", "--text", "Saved", "--timeout", "3")
    check("settings: after a `click` on a switch and none on Save, `wait --text \"Saved\" --timeout 3` exits 1 (#363)",
          [o.code, s.code, c.code, w.code] == [0, 0, 0, 1] and w.line1.startswith("error: timeout"),
          f"exits={[o.code, s.code, c.code, w.code]} wait={w.out.strip()[:200]!r} {w.secs:.2f}s",
          "#363 settings journey")


def check_shortcuts():
    """#360: shortcuts.html's status line shows the events of the last chord, what has focus, what the search box holds,
    whether the palette and the help are open, the list's rows and the editor's bold and italic text."""
    fields = ("chord", "focus", "search", "palette", "help", "rows", "bold", "italic")

    def status():
        m = re.search(r"chord=(\S*) focus=(\S*) search=(\S*) palette=(\S+) help=(\S+) rows=(\S*) bold=(\S*) "
                      r"italic=(\S*) end", abx("text").out)
        return dict(zip(fields, m.groups())) if m else {}

    want = {"k": ["keydown:k:KeyK:75", "keyup:k:KeyK:75"],
            "?": ["keydown:Shift:ShiftLeft:16@1+shift", "keydown:?:Slash:191+shift", "keyup:?:Slash:191+shift",
                  "keyup:Shift:ShiftLeft:16@1"],
            "/": ["keydown:/:Slash:191", "keyup:/:Slash:191"],
            "Meta+k": ["keydown:Meta:MetaLeft:91@1+meta", "keydown:k:KeyK:75+meta", "keyup:k:KeyK:75+meta",
                       "keyup:Meta:MetaLeft:91@1"],
            "Delete": ["keydown:Delete:Delete:46", "keyup:Delete:Delete:46"],
            "Control+Shift+T": ["keydown:Control:ControlLeft:17@1+ctrl", "keydown:Shift:ShiftLeft:16@1+ctrl+shift",
                                "keydown:T:KeyT:84+ctrl+shift", "keyup:T:KeyT:84+ctrl+shift",
                                "keyup:Shift:ShiftLeft:16@1+ctrl", "keyup:Control:ControlLeft:17@1"]}
    o = abx("open", BASE + "/shortcuts.html?tag=sc-keys")
    got = {}
    for spec in want:
        p = abx("press", spec)
        got[spec] = [p.code, status().get("chord", "").split(",")]
    keys = {s: [t for t in c if not t.startswith("keypress:")] for s, (_, c) in got.items()}
    presses = {s: [t for t in c if t.startswith("keypress:")] for s, (_, c) in got.items()}
    check("press: on shortcuts.html the page sees `k`, `?`, `/`, `Meta+k`, `Delete` and `Control+Shift+T` with the "
          "expected key, code and keyCode, `?` wrapped in Shift, a keypress for `k` and none for the Meta and Control "
          "chords (#360)",
          o.code == 0 and all(code == 0 for code, _ in got.values()) and keys == want
          and presses["k"] and not presses["Meta+k"] and not presses["Control+Shift+T"],
          f"open exit={o.code} got={got}", "abx press; #360")

    def journey(tag, spec):
        o = abx("open", f"{BASE}/shortcuts.html?tag=sc-{tag}")
        before = status()
        p = abx("press", spec)
        return dict(status(), before=before.get("focus"), exits=[o.code, p.code])

    slash, help_, palette = journey("slash", "/"), journey("help", "?"), journey("palette", "Meta+k")
    d = abx("snapshot")
    dialog = bool(re.search(r'^\s*- dialog "Command palette"', d.out, re.M))
    delete = journey("delete", "Delete")
    s = abx("snapshot")
    t = abx("type", ref(s.out, "textbox", "Editor") or "e0", "hello")
    edits = [abx("press", k) for k in ("Meta+Shift+ArrowLeft", "Meta+b", "Meta+i")]
    editor = dict(status(), exits=[s.code, t.code] + [e.code for e in edits])
    runs = {"/": slash, "?": help_, "Meta+k": palette, "Delete": delete}
    check("press: with nothing focused, `/` focuses the empty search box, `?` opens the help, `Meta+k` opens the "
          "palette (a dialog in the snapshot) and `Delete` removes the selected row; `Meta+b` and `Meta+i` bold and "
          "italicise a word selected in the editor (#360)",
          all(r["exits"] == [0, 0] and r["before"] == "body" for r in runs.values())
          and slash.get("focus") == "search" and slash.get("search") == "" and help_.get("help") == "open"
          and palette.get("palette") == "open" and d.code == 0 and dialog
          and delete.get("rows") == "Inbox|Sent" and editor["exits"] == [0] * 5
          and editor.get("bold") == "hello" and editor.get("italic") == "hello",
          f"runs={runs} palette dialog in snapshot={dialog} editor={editor}", "abx press; #360")

    o = abx("open", BASE + "/shortcuts.html?tag=sc-refused")
    refused = {}
    for spec in ("Meta+T", "Meta+W", "Meta+L", "Meta+N", "Meta+Q", "Meta+R", "Meta+Shift+T", "Meta+,", "Meta+t",
                 "Meta+w", "Meta+l", "Meta+n", "Meta+q", "Meta+r", "Meta+Shift+t", "Foo"):
        r = abx("press", spec)
        refused[spec] = [r.code, (r.err.strip().splitlines() or [""])[-1][-90:], len(keys_in(r))]
    after = status()
    check("press: the eight browser shortcuts (Meta+T, Meta+W, Meta+L, Meta+N, Meta+Q, Meta+R, Meta+Shift+T, Meta+,), "
          "their lowercase forms and the unknown key `Foo` each exit 2 and send nothing: the page sees no keydown "
          "(#360)",
          o.code == 0 and all(c == 2 and n == 0 for c, _, n in refused.values())
          and all("browser shortcut" in m for s, (_, m, _) in refused.items() if s != "Foo")
          and "unknown key" in refused["Foo"][1] and after.get("chord") == "",
          f"open exit={o.code} refused={refused} page chord after={after.get('chord')!r}", "abx press; #360")


def check_calendar():
    """#358: calendar.html fixes today at 2026-12-18. A click on its read-only `Check-in – Check-out` field opens a
    popup with December 2026 and January 2027, Previous and Next month buttons, and one button per day named by its
    full date (`Choose Monday, February 15th, 2027`; a past day is `Not available …` and aria-disabled). The second day
    picked closes the popup, fills the field and writes the hidden checkin and checkout inputs, which the page shows
    as `checkin=… checkout=…`. Its log line shows each click's target (field, next, prev, day:<date>,
    disabled:<date> or other) and each pair of months shown (`views=2026-12,2027-01:next`). With ?typed the page shows
    two MM/DD/YYYY text fields that write the same inputs."""
    field = "Check-in – Check-out"
    d15, d18 = "Choose Monday, February 15th, 2027", "Choose Thursday, February 18th, 2027"
    past = ['- button "Previous month" (disabled) [',
            '- button "Not available Thursday, December 17th, 2026" (disabled) [',
            '- button "Choose Friday, December 18th, 2026" [']

    def page(out):
        m = re.search(r"checkin=(\S*) checkout=(\S*)\s+clicks=(\S*) views=(\S*) end", out)
        return list(m.groups()) if m else [None] * 4

    runs = []
    for i in range(3):
        o = abx("open", f"{BASE}/calendar.html?tag=cal{i}")
        s = abx("snapshot")
        f = abx("click", ref(s.out, "textbox", field) or "e0")
        s1 = abx("snapshot")
        n = abx("click", ref(s1.out, "button", "Next month") or "e0")
        s2 = abx("snapshot")
        found = abx("snapshot", "--find", "February 15")
        c15 = abx("click", ref(s2.out, "button", d15) or "e0")
        c18 = abx("click", ref(s2.out, "button", d18) or "e0")
        t = abx("text")
        a = abx("snapshot")
        value = re.search(rf'^\s*- textbox "{field}" = "(.*?)"', a.out, re.M)
        runs.append({"exits": [x.code for x in (o, s, f, s1, n, s2, found, c15, c18, t, a)], "page": page(t.out),
                     "field": value and value[1], "past": [p for p in past if p in s1.out],
                     "found": [(ro, na, rf) for ro, na, rf, _ in refs(found.out) if ro == "button"],
                     "ref": ref(s2.out, "button", d15)})
    check("calendar: on calendar.html, `click` the read-only `Check-in – Check-out` field, `snapshot`, `click` Next "
          "month, `snapshot`, then `click` the refs that snapshot gave `Choose Monday, February 15th, 2027` and "
          "`Choose Thursday, February 18th, 2027`: the page shows checkin=2027-02-15 checkout=2027-02-18 and the "
          "field reads back `Feb 15, 2027 – Feb 18, 2027`, 3 of 3 fresh loads (#358)",
          all(r["exits"] == [0] * 11 and r["page"][:2] == ["2027-02-15", "2027-02-18"]
              and r["field"] == "Feb 15, 2027 – Feb 18, 2027" for r in runs),
          f"runs={runs}", "#358 popup calendar journey")
    check("calendar: in those runs the page's click log holds the field, Next month and the two days, nothing else "
          "(no disabled day), and the months changed once, through Next month (#358)",
          all(r["page"][2:] == ["field,next,day:2027-02-15,day:2027-02-18", "2026-12,2027-01:next"]
              for r in runs),
          f"[clicks, views]={[r['page'][2:] for r in runs]}", "#358 popup calendar journey")
    check("calendar: in those runs the snapshot after the field click marks Previous month and the past days "
          "(disabled), not today, and `snapshot --find \"February 15\"` lists one button, `Choose Monday, February "
          "15th, 2027`, with the ref the full snapshot gave it (#358)",
          all(r["past"] == past and r["ref"] and r["found"] == [("button", d15, r["ref"])]
              for r in runs),
          f"[past lines, find buttons, full-snapshot ref]={[(r['past'], r['found'], r['ref']) for r in runs]}",
          "#358 popup calendar journey")
    typed = []
    for i in range(3):
        o = abx("open", f"{BASE}/calendar.html?typed&tag=caltyped{i}")
        s = abx("snapshot")
        a = abx("type", ref(s.out, "textbox", "Check-in") or "e0", "02/15/2027")
        b = abx("type", ref(s.out, "textbox", "Check-out") or "e0", "02/18/2027")
        t = abx("text")
        typed.append({"exits": [x.code for x in (o, s, a, b, t)], "page": page(t.out)[:2]})
    check("calendar: on calendar.html?typed, `type` 02/15/2027 into Check-in and 02/18/2027 into Check-out: the page "
          "shows checkin=2027-02-15 checkout=2027-02-18, 3 of 3 fresh loads (#358)",
          all(r["exits"] == [0] * 5 and r["page"] == ["2027-02-15", "2027-02-18"] for r in typed),
          f"runs={typed}", "#358 typed date variant")


def check_wizard():
    """#362: wizard.html is a three-step application form. Step 1 asks for Full name, Email and Country; United States
    shows a State dropdown, and 500 ms after Email loses focus, taken@example.test gets the inline error `This email is
    already registered`. Step 2 has a radio group whose Other shows a `Tell us where` box, an `Email me updates` switch
    and a required `I agree to the terms` box. Next refuses a step with an empty or invalid field. Step 3, `Step 3 of 3:
    Review`, lists every value above a Submit application button, which sends the form with GET to wizard-done.html."""
    want = ["Full name: Ada Lovelace", "Email: ada@example.test", "Country: United States", "State: California",
            "Heard about us: Other (A podcast)", "Email me updates: Yes", "Terms: Agreed"]

    def sent():
        return re.findall(r'"path": "(/wizard-done\.html[^"]*)"', HDRLOG.read_text())

    runs = []
    for i in range(2):
        o = abx("open", f"{BASE}/wizard.html?tag=wiz{i}")
        s1 = abx("snapshot")
        name = abx("type", ref(s1.out, "textbox", "Full name") or "e0", "Ada Lovelace")
        email = abx("type", ref(s1.out, "textbox", "Email") or "e0", "ada@example.test")
        country = abx("select", ref(s1.out, "combobox", "Country") or "e0", "United States")
        s2 = abx("snapshot")
        state = abx("select", ref(s2.out, "combobox", "State") or "e0", "California")
        next1 = abx("click", ref(s2.out, "button", "Next") or "e0")
        s3 = abx("snapshot")
        other = abx("click", ref(s3.out, "radio", "Other") or "e0")
        s4 = abx("snapshot")
        where = abx("type", ref(s4.out, "textbox", "Tell us where") or "e0", "A podcast")
        updates = abx("click", ref(s4.out, "switch", "Email me updates") or "e0")
        agree = abx("click", ref(s4.out, "checkbox", "I agree to the terms") or "e0")
        next2 = abx("click", ref(s4.out, "button", "Next") or "e0")
        t = abx("text")
        review = t.out.partition("Step 3 of 3: Review\n")[2].partition("Submit application")[0]
        runs.append({"exits": [x.code for x in (o, s1, name, email, country, s2, state, next1, s3, other, s4, where,
                                                updates, agree, next2, t)],
                     "review": [line.strip() for line in review.split("\n") if line.strip()],
                     "state": [ref(x.out, "combobox", "State") is not None for x in (s1, s2)],
                     "where": [ref(x.out, "textbox", "Tell us where") is not None for x in (s3, s4)]})
    check("wizard: on wizard.html, `type` Full name and Email, `select` Country United States and State California, "
          "Next, `click` Other, `type` A podcast into `Tell us where`, `click` the `Email me updates` switch and `I "
          "agree to the terms`, Next: the review step lists exactly those values, 2 of 2 fresh loads (#362)",
          all(r["exits"] == [0] * 16 and r["review"] == want for r in runs),
          f"runs={[{k: r[k] for k in ('exits', 'review')} for r in runs]}", "#362 wizard journey")
    check("wizard: in those runs the snapshot lists the State dropdown only after `select` chose United States, and "
          "the `Tell us where` box only after the click on Other (#362)",
          all(r["state"] == r["where"] == [False, True] for r in runs),
          f"[State before/after United States, Tell us where before/after Other]="
          f"{[(r['state'], r['where']) for r in runs]}", "#362 wizard journey")
    held = sent()
    s = abx("snapshot")
    submit = abx("click", ref(s.out, "button", "Submit application") or "e0")
    query = ("fullname=Ada+Lovelace&email=ada%40example.test&country=United+States&state=California&heard=Other"
             "&other=A+podcast&updates=Yes&agree=on")
    check("wizard: after those runs the server's request log holds no request for wizard-done.html; a `click` on "
          "Submit application then sends one GET for it with the reviewed values (#362)",
          held == [] and submit.code == 0 and sent() == [f"/wizard-done.html?{query}"],
          f"before Submit={held} submit exit={submit.code} after Submit={sent()}", "#362 wizard journey")
    o = abx("open", f"{BASE}/wizard.html?tag=wiztaken")
    s = abx("snapshot")
    typed = abx("type", ref(s.out, "textbox", "Email") or "e0", "taken@example.test")
    before = abx("snapshot")
    tab = abx("press", "Tab")
    after = abx("snapshot")
    email_line = re.compile(r'^- textbox "Email" .*$', re.M)
    shown = re.search(r'^- textbox "Email" = "taken@example\.test" \(required, invalid\) \[e\d+\]\n'
                      r'- StaticText "This email is already registered" \[e\d+\]$', after.out, re.M)
    check("wizard: after `type` taken@example.test into Email the snapshot shows no error; after `press Tab` it marks "
          "the Email line (invalid) and lists `This email is already registered` on the next line (#362)",
          [o.code, s.code, typed.code, before.code, tab.code, after.code] == [0] * 6
          and "already registered" not in before.out and "invalid" not in "".join(email_line.findall(before.out))
          and shown is not None,
          f"exits={[o.code, s.code, typed.code, before.code, tab.code, after.code]} "
          f"before Tab={email_line.findall(before.out)} after Tab={after.out.split(chr(10))[2:9]}",
          "#362 async email check")


def check_shop():
    """#359: shop/index.html has a search box, a facet sidebar in its own scroll pane (Size hides 10 to 13 behind Show
    more), Minimum and Maximum price fields with Go, a Sort by dropdown, an `N results` line, 8 result cards per page
    from products.json and numbered page links. Each change writes the URL with pushState and redraws the cards in
    place 300 ms later. Of the 60 products, id 37 (Esker Ridgeline Mid WP) alone is the cheapest 4-star waterproof
    hiking boot under $150 in size 10; sorted by price it is on page 2. product.html has a Size dropdown and an Add to
    cart button that sends a GET to cart.html."""
    def counts(out):
        return [int(n) for n in re.findall(r'^\s*- StaticText "(\d+) results"', out, re.M)]

    def carts():
        return [rec["path"] for rec in map(json.loads, HDRLOG.read_text().splitlines())
                if rec["path"].startswith("/shop/cart.html")]

    def log_rows(first, last):
        return sorted((row for f in (HOME / "runs").glob("*/actions.jsonl") for row in map(json.loads, f.read_text()
                       .splitlines()) if first.t0 <= row["ts"] <= last.t1), key=lambda row: row["ts"])

    runs = []
    for i in range(2):
        start = f"{BASE}/shop/index.html?tag=shop{i}"
        o = abx("open", start)
        s = abx("snapshot")
        q = abx("type", ref(s.out, "searchbox", "Search") or "e0", "hiking boots")
        enter = abx("press", "Enter")
        s1 = abx("snapshot")
        wp = abx("click", ref(s1.out, "checkbox", "Waterproof") or "e0")
        s2 = abx("snapshot")
        more = abx("click", ref(s2.out, "button", "Show more") or "e0")
        s3 = abx("snapshot")
        ten = abx("click", ref(s3.out, "checkbox", "10") or "e0")
        s4 = abx("snapshot")
        top = abx("type", ref(s4.out, "spinbutton", "Maximum price") or "e0", "150", "--clear")
        go = abx("click", ref(s4.out, "button", "Go") or "e0")
        s5 = abx("snapshot")
        sort = abx("select", ref(s5.out, "combobox", "Sort by") or "e0", "Price: low to high")
        s6 = abx("snapshot")
        page2 = abx("click", ref(s6.out, "link", "Page 2") or "e0")
        s7 = abx("snapshot")
        pick = abx("click", ref(s7.out, "link", "Esker Ridgeline Mid WP") or "e0")
        cmds = [o, s, q, enter, s1, wp, s2, more, s3, ten, s4, top, go, s5, sort, s6, page2, s7, pick]
        url = re.search(r"^url=(\S+)", pick.out, re.M)
        runs.append({"exits": [c.code for c in cmds],
                     "counts": [counts(x.out) for x in (s, s1, s2, s3, s4, s5, s6, s7)], "url": url and url[1],
                     "errors": [f"{' '.join(c.argv)}: {c.line1}" for c in cmds if c.code],
                     "start": start, "n": len(cmds), "rows": log_rows(o, pick)})
    want = [[60], [30], [20], [20], [16], [12], [12], [12]]
    check("shop: on shop/index.html, `type` hiking boots into Search and `press Enter`, `click` Waterproof, Show more "
          "and 10 in the facet pane, `type` 150 into Maximum price and `click` Go, `select` Sort by Price: low to "
          "high, `click` Page 2, then `click` Esker Ridgeline Mid WP: every command exits 0, the snapshots between "
          "them read 60, 30, 20, 20, 16, 12, 12 and 12 results, and the last click prints url= on "
          "shop/product.html?id=37, 2 of 2 fresh loads (#359)",
          all(r["exits"] == [0] * 19 and r["counts"] == want
              and r["url"] == f"{BASE}/shop/product.html?id=37" for r in runs),
          f"runs={[{k: r[k] for k in ('exits', 'counts', 'url', 'errors')} for r in runs]}", "#359 shop journey")
    held = carts()
    s = abx("snapshot")
    size = abx("select", ref(s.out, "combobox", "Size") or "e0", "10")
    add = abx("click", ref(s.out, "button", "Add to cart") or "e0")
    check("shop: after those runs the server's request log holds no request for shop/cart.html; `select` Size 10 and "
          "a `click` on Add to cart then send one GET for it with product=37 and size=10 (#359)",
          held == [] and [s.code, size.code, add.code] == [0, 0, 0]
          and carts() == ["/shop/cart.html?product=37&size=10"],
          f"before Add to cart={held} exits={[s.code, size.code, add.code]} after={carts()}", "#359 shop journey")

    def by_acts(r):
        rows = r["rows"]
        opens = [(row["args"].get("url"), row["url"]) for row in rows if row["command"] == "open"]
        moves = [(b["command"], b["url"]) for a, b in zip(rows, rows[1:]) if b["url"] != a["url"]]
        return {"rows": len(rows), "first": rows[0]["command"] if rows else None, "opens": opens, "moves": moves}

    acts = [by_acts(r) for r in runs]
    check("shop: in each of those runs actions.jsonl holds one row per command and one `open`, the first row, of the "
          "start URL; each row whose url differs from the row before it is a click, press or select (#359)",
          all(a["rows"] == r["n"] and a["first"] == "open" and a["opens"] == [(r["start"], r["start"])]
              and a["moves"] and all(c in ("click", "press", "select") for c, _ in a["moves"])
              for a, r in zip(acts, runs)),
          f"runs={acts}", "#359 shop journey")
    want_loads = ["/shop/cart.html", "/shop/index.html", "/shop/index.html", "/shop/product.html", "/shop/product.html"]

    def shop_loads():
        return sorted((l["page"], l["tag"]) for l in latest_per_page() if l["page"].startswith("/shop/"))

    loads = wait_for(lambda: [p for p, _ in shop_loads()] == want_loads and shop_loads())
    check("shop: shop/index.html (both runs), shop/product.html (both runs) and shop/cart.html each post probe rows, "
          "so the probe-wide checks cover them (#359)",
          bool(loads) and [t for p, t in loads if p == "/shop/index.html"] == ["shop0", "shop1"],
          f"loads={shop_loads()}", "#359 shop journey; probe-wide checks")


def check_autocomplete():
    """#356: autocomplete.html has three airport fields. From is an ARIA 1.2 combobox: 300 ms after the last key and a
    400 ms fake fetch, it lists the airports whose name starts with the text in a `role=listbox` popup at the end of
    <body>, which closes on blur; ArrowDown marks the next option (selected) and Enter picks it. To is built from divs
    in the style of react-select, its options with no role; a pick empties its input and shows the airport in text
    before it. Stopover is an <input list> with a <datalist>, which Chrome draws as browser UI. A pick fills the
    field's hidden input, and the page shows `<field>: <id> / <city>` and `Picks: <field>:<id>,…`, one entry per
    pick."""
    sfo, shows = "San Francisco, CA (SFO)", "SFO / San Francisco, CA"
    san_f = [sfo, "San Fernando, Philippines (SFE)", "San Felipe, Mexico (SFH)"]
    held = {"From": rf'^- combobox "From" = "{re.escape(sfo)}"(?: \([a-z, ]+\))? \[e\d+\]$',
            "To": rf'^- StaticText "{re.escape(sfo)}" \[e\d+\]\n- combobox "To"(?: \([a-z, ]+\))? \[e\d+\]$'}

    def page(out):
        return dict(re.findall(r'\b(From|To|Stopover|Picks): ([^"\n]*)', out))

    def selected(out):
        return [na for na, st in re.findall(r'^\s*- option "(.*?)" \(([a-z, ]+)\) \[', out, re.M)
                if "selected" in st.split(", ")]

    clicked = []
    for field, role in (("From", "option"), ("To", "StaticText")):
        for i in range(3):
            tag = f"ac{field.lower()}{i}"
            o = abx("open", f"{BASE}/autocomplete.html?tag={tag}")
            s = abx("snapshot")
            t = abx("type", ref(s.out, "combobox", field) or "e0", "San F")
            w = abx("wait", "--text", "San Francisco")
            a = abx("snapshot")
            c = abx("click", ref(a.out, role, sfo) or "e0")
            z = abx("snapshot")
            clicked.append({"tag": tag, "exits": [x.code for x in (o, s, t, w, a, c, z)],
                            "shows": page(z.out).get(field), "held": bool(re.search(held[field], z.out, re.M)),
                            "left": [na for _, na, _, _ in refs(z.out) if na in san_f[1:]],
                            "before": page(a.out).get("Picks"), "after": page(z.out).get("Picks"),
                            "pick": f"{field.lower()}:SFO", "keys": list("San F")})
    check("autocomplete: on autocomplete.html, `type` San F into From (an ARIA combobox) and into To (a react-select "
          "style combobox whose options have no role), `wait --text \"San Francisco\"`, `snapshot`, then `click` the "
          "`San Francisco, CA (SFO)` line that snapshot lists (an option, a StaticText): every command exits 0, the "
          "page shows `SFO / San Francisco, CA` for the field, and the next snapshot shows the field holding `San "
          "Francisco, CA (SFO)` with no suggestion left, 3 of 3 fresh loads each (#356)",
          all(r["exits"] == [0] * 7 and r["shows"] == shows and r["held"] and not r["left"]
              for r in clicked),
          f"runs={[{k: r[k] for k in ('tag', 'exits', 'shows', 'held', 'left')} for r in clicked]}",
          "#356 autocomplete journey")
    keyed = []
    for i in range(3):
        tag = f"ackeys{i}"
        o = abx("open", f"{BASE}/autocomplete.html?tag={tag}")
        s = abx("snapshot")
        t = abx("type", ref(s.out, "combobox", "From") or "e0", "San F", "--settle")
        a = abx("snapshot")
        down = abx("press", "ArrowDown")
        m = abx("snapshot")
        enter = abx("press", "Enter")
        z = abx("snapshot")
        keyed.append({"tag": tag, "exits": [x.code for x in (o, s, t, a, down, m, enter, z)],
                      "listed": [na for ro, na, _, _ in refs(a.out) if ro == "option"], "marked": selected(m.out),
                      "shows": page(z.out).get("From"), "held": bool(re.search(held["From"], z.out, re.M)),
                      "before": page(m.out).get("Picks"), "after": page(z.out).get("Picks"), "pick": "from:SFO",
                      "keys": [*"San F", "ArrowDown", "Enter"]})
    check("autocomplete: on From, `type` San F --settle, then `snapshot` lists the three San F airports; `press "
          "ArrowDown`, `snapshot` marks `San Francisco, CA (SFO)` (selected), and `press Enter` makes the page show "
          "`SFO / San Francisco, CA` with From holding `San Francisco, CA (SFO)`, 3 of 3 fresh loads (#356)",
          all(r["exits"] == [0] * 8 and r["listed"] == san_f and r["marked"] == [sfo]
              and r["shows"] == shows and r["held"] for r in keyed),
          f"runs={[{k: r[k] for k in ('tag', 'exits', 'listed', 'marked', 'shows', 'held')} for r in keyed]}",
          "#356 autocomplete journey, keyboard")
    via = []
    for i in range(3):
        tag = f"acvia{i}"
        o = abx("open", f"{BASE}/autocomplete.html?tag={tag}")
        s = abx("snapshot")
        box = ref(s.out, "combobox", "Stopover") or "e0"
        t = abx("type", box, "San F", "--settle")
        a = abx("snapshot")
        full = abx("type", box, sfo, "--clear")
        z = abx("snapshot")
        via.append({"tag": tag, "exits": [x.code for x in (o, s, t, a, full, z)],
                    "listed": [ln.strip() for ln in a.out.splitlines()
                               if re.match(r"\s*- (listbox|option) ", ln) or any(n in ln for n in san_f)],
                    "shows": page(z.out).get("Stopover"), "before": page(a.out).get("Picks"),
                    "after": page(z.out).get("Picks"), "pick": "via:SFO",
                    "keys": [*"San F", "Meta", "a", "Backspace", *sfo]})
    check("autocomplete: on Stopover (an <input list> with a <datalist>), the snapshot after `type` San F --settle "
          "lists no suggestion; `type` of the full `San Francisco, CA (SFO)` with --clear makes the page show `SFO / "
          "San Francisco, CA`, 3 of 3 fresh loads (#356)",
          all(r["exits"] == [0] * 6 and r["listed"] == [] and r["shows"] == shows for r in via),
          f"runs={[{k: r[k] for k in ('tag', 'exits', 'listed', 'shows')} for r in via]}",
          "#356 autocomplete journey, datalist")
    time.sleep(1.5)  # the last load's probe post
    loads = clicked + keyed + via
    for r in loads:
        line = page_line("autocomplete.html", r["tag"]) or {}
        x = line.get("x") or {}
        r["seen"] = [k["key"] for k in x.get("keys", []) if k["ty"] == "d" and k["key"] != "Shift"]
        r["trusted"] = line.get("untrustedInput") is False and all(c["tr"] for c in x.get("clicks", [])) \
            and all(e["tr"] for e in x.get("inputEv", []))
    check("autocomplete: in those 12 loads the probe saw only trusted input, the page's keydowns (Shift aside) are "
          "the typed characters and the keys pressed, and the page logged no pick in the snapshot before the click, "
          "the Enter or the full value, and exactly one pick at the end (#356)",
          all(r["trusted"] and r["seen"] == r["keys"] and r["before"] == "none"
              and r["after"] == r["pick"] for r in loads),
          f"runs={[{k: r[k] for k in ('tag', 'trusted', 'seen', 'before', 'after')} for r in loads]}",
          "#356 autocomplete journey; C1")


def check_slider():
    """#357: below a block taller than the window, slider.html has Max price, a native range (0-1000, step 10, at 500),
    and Distance, two role=slider thumbs: Minimum distance (at 200) and Maximum distance (at 800). The page moves a
    thumb 10 on an arrow key, 100 on PageUp or PageDown, and to the end of its range on Home or End; each thumb's range
    ends at the other's value. 300 ms after the last change the page shows `State: price=<n> min=<n> max=<n>`, and it
    lists each change as `<price|min|max> <from> -> <to> by <the event that caused it>`. Each slider is set as SKILL.md
    says: `click` its thumb, `press Home`, then PageUp while 100 or more short of the goal and ArrowRight while less,
    reading the value from a `snapshot` after each key."""
    sliders = [("Max price", "price", 200), ("Minimum distance", "min", 100), ("Maximum distance", "max", 400)]

    def value(out, name):
        m = re.search(rf'^\s*- slider "{name}" = "(\d+)"', out, re.M)
        return m and int(m[1])

    loads = []
    for i in range(3):
        tag = f"slider{i}"
        cmds = [abx("open", f"{BASE}/slider.html?tag={tag}"), abx("snapshot")]
        thumbs = {name: ref(cmds[1].out, "slider", name) or "e0" for name, _, _ in sliders}
        clicked, pressed = {}, []
        for name, short, goal in sliders:
            cmds += [abx("click", thumbs[name]), abx("snapshot")]
            clicked[short] = value(cmds[-1].out, name)
            key = "Home"
            for _ in range(12):
                cmds += [abx("press", key), abx("snapshot")]
                pressed.append((short, key))
                now = value(cmds[-1].out, name)
                if now is None or now >= goal:
                    break
                key = "PageUp" if goal - now >= 100 else "ArrowRight"
        last = cmds[-1].out
        state = re.search(r'"State: price=(\d+) min=(\d+) max=(\d+)"', last)
        loads.append({"tag": tag, "failed": [[c.argv[0], c.code] for c in cmds if c.code], "clicked": clicked,
                      "read": [value(last, name) for name, _, _ in sliders],
                      "state": state and [int(v) for v in state.groups()], "pressed": pressed,
                      "log": re.findall(r'^\s*- StaticText "(price|min|max) \d+ -> \d+ by (.*?)" \[', last, re.M)})
    check("slider: on slider.html, `click` the Minimum distance thumb (a role=slider div), `press Home`, then `press "
          "PageUp` while 100 or more short and `ArrowRight` while less until its snapshot value reads 100; the same "
          "on Maximum distance up to 400: every command exits 0, the snapshot reads 100 and 400, and the page shows "
          "min=100 max=400, 3 of 3 fresh loads (#357)",
          all(not r["failed"] and r["read"][1:] == [100, 400] and (r["state"] or [])[1:] == [100, 400]
              for r in loads),
          f"runs={[{k: r[k] for k in ('tag', 'failed', 'clicked', 'read', 'state', 'pressed')} for r in loads]}",
          "#357 slider journey, ARIA thumbs")
    check("slider: in those loads, `click` Max price (a native range), `press Home`, then `PageUp` and `ArrowRight` "
          "the same way until its snapshot value reads 200: every command exits 0 and the page shows price=200, the "
          "value the snapshot reads, 3 of 3 fresh loads (#357)",
          all(not r["failed"] and r["read"][0] == 200 and (r["state"] or [None])[0] == 200
              for r in loads),
          f"runs={[(r['tag'], r['failed'], r['clicked'].get('price'), r['read'][0], r['state']) for r in loads]}",
          "#357 slider journey, native range")
    time.sleep(1.5)  # the last load's probe post
    for r in loads:
        line = page_line("slider.html", r["tag"]) or {}
        x = line.get("x") or {}
        ks = x.get("keys", [])
        r["seen"] = [(k["key"], k["el"]) for k in ks if k["ty"] == "d"]
        r["holds"] = [round(u["t"] - d["t"], 1) for d, u in zip(ks[::2], ks[1::2])
                      if (d["ty"], u["ty"], d["key"]) == ("d", "u", u["key"]) and not d["rep"]]
        r["trusted"] = line.get("untrustedInput") is False and all(c["tr"] for c in x.get("clicks", [])) \
            and all(e["trusted"] for e in x.get("changes", []))
        r["scroll"] = [line.get("scrollY"), x.get("wheels"), x.get("scrollNoWheel"), x.get("noWheelLog")]
    holds = [h for r in loads for h in r["holds"]]
    check("slider: in those loads the probe saw only trusted input; the page's keydowns are the keys pressed, in "
          "order, each on the slider being set, each with its own keyup 30 to 250 ms later, no repeat, the hold times "
          "varying (sd > 5 ms); and the page logged one value change per key, each by a trusted keydown of that key, "
          "none by a click (#357)",
          all(r["trusted"] and r["seen"] == [(k, s) for s, k in r["pressed"]]
              and len(r["holds"]) == len(r["pressed"]) and all(30 <= h <= 250 for h in r["holds"])
              and r["log"] == [(s, f"keydown {k}") for s, k in r["pressed"]] for r in loads)
          and len(holds) > 1 and statistics.pstdev(holds) > 5,
          f"runs={[{k: r[k] for k in ('tag', 'trusted', 'seen', 'holds', 'log')} for r in loads]}",
          "#357 slider journey; C1, C6")
    check("slider: slider.html's sliders sit below the first screen, so in those loads `click` wheels the page down "
          "to them (scrollY > 0), and Home and PageUp on a focused slider move it and scroll nothing: the probe "
          "counts no scroll without a wheel (#357)",
          all((r["scroll"][0] or 0) > 0 and r["scroll"][2] == 0 and r["pressed"] for r in loads),
          f"runs={[(r['tag'], r['scroll']) for r in loads]} (scrollY, wheels, scrollNoWheel, noWheelLog)",
          "#357 slider journey; C7/C11")


def check_drag():
    """#347: drag.html has (a) a To do list of Task 1 to Task 4 sorted with pointer events only, as SortableJS does
    with forceFallback: a press on a task and a move of 3 px or more lift it (a copy follows the pointer), the task
    moves before or after each other task the pointer enters, and the release drops it and shows `Order: <tasks>`;
    with ?confirm the release first asks `Move Task <n> here?`, and a dismissed confirm puts the list back. (b) an
    Errands list sorted with HTML5 drag-and-drop (draggable=true). (c) a map that pans with the pointer while its
    button is held and shows `Map offset: <x>, <y>`. (d) a Volume slider thumb (role=slider, not focusable, no key
    handler) that moves one step of 1 per 4 px of a drag, from 20. (e) a Meeting notes link. The probe logs every
    pointer event while a button is held (`x.held`)."""

    def text(out, pattern):
        m = re.search(pattern, out)
        return m and [int(v) for v in m.groups()]

    def order(out):
        m = re.search(r'"Order: ([\d, ]+)"', out)
        return m and m[1]

    def held(tag, r):
        line = page_line("drag.html", tag) or {}
        return in_window((line.get("x") or {}).get("held", []), r)

    loads = []
    for i in range(3):
        tag = f"drag{i}"
        o = abx("open", f"{BASE}/drag.html?tag={tag}")
        s = abx("snapshot")
        task = lambda n: ref(s.out, "StaticText", f"Task {n}") or "e0"
        hint = ref(s.out, "StaticText", "Drag the map to see more stores") or "e0"
        lst = abx("drag", task(3), "--to", task(1))
        a = abx("snapshot")
        m1 = abx("drag", hint, "--by", "150", "-60")
        b = abx("snapshot")
        m2 = abx("drag", hint, "--by", "-200", "40")
        c = abx("snapshot")
        vol = abx("drag", ref(s.out, "slider", "Volume") or "e0", "--by", "200", "0")
        d = abx("snapshot")
        h5 = abx("drag", ref(s.out, "StaticText", "Errand A") or "e0", "--to",
                 ref(s.out, "StaticText", "Errand C") or "e0")
        lk = abx("drag", ref(s.out, "link", "Meeting notes") or "e0", "--by", "0", "80")
        e = abx("snapshot")
        loads.append({"tag": tag, "exits": [x.code for x in (o, s, lst, a, m1, b, m2, c, vol, d, h5, e)],
                      "order": order(a.out), "volume": [text(x.out, r'- slider "Volume" = "(\d+)"') for x in (s, d)],
                      "offsets": [text(x.out, r'"Map offset: (-?\d+), (-?\d+)"') for x in (s, b, c)],
                      "lk_out": [lk.code, lk.line1], "h5_out": [h5.code, h5.line1], "after": e.out.split("\n")[1:2],
                      "drags": (lst, h5, lk)})
    time.sleep(1.5)  # the last load's probe post
    for r in loads:
        lst, h5, lk = r.pop("drags")
        ev = held(r["tag"], lst)
        downs, ups = [h for h in ev if h["ty"] == "down"], [h for h in ev if h["ty"] == "up"]
        moves = [h for h in ev if h["ty"] == "move" and h["b"] == 1]
        pts = [(h["x"], h["y"]) for h in downs[:1] + moves]
        (x0, y0), (x1, y1) = (pts[0], pts[-1]) if len(pts) > 1 else ((0, 0), (0, 1))
        span = moves[-1]["t"] - moves[0]["t"] if moves else 0
        path = sum(math.hypot(bx - ax, by - ay) for (ax, ay), (bx, by) in zip(pts, pts[1:]))
        r["list"] = {"downs": len(downs), "ups": len(ups), "moves": len(moves),
                     "cancels": sum(h["ty"] == "cancel" for h in ev), "trusted": all(h["tr"] for h in ev),
                     "off": round(max((abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / math.hypot(x1 - x0, y1 - y0)
                                       for x, y in pts), default=0), 1),
                     "span_ms": round(span), "px_s": round(path / span * 1000) if span else None}
        r["h5_seen"] = [[c["el"], c["tr"]] for c in clicks_in(h5) if c["page"].endswith("/drag.html")] + \
            [h["ty"] for h in held(r["tag"], h5) if h["ty"] == "down"]
        r["lk_seen"] = [h["ty"] for h in held(r["tag"], lk) if h["ty"] != "move"]
    check("drag: on drag.html, `drag <Task 3> --to <Task 1>` on a To do list sorted with pointer events only exits 0 "
          "and the page shows `Order: 3, 1, 2, 4`, 3 of 3 fresh loads (#347)",
          all(r["exits"][:4] == [0] * 4 and r["order"] == "3, 1, 2, 4" for r in loads),
          f"runs={[(r['tag'], r['exits'], r['order']) for r in loads]}", "abx drag --to; #347")
    check("drag: in those drags the probe saw one trusted pointerdown, then 10 or more trusted pointermoves with "
          "buttons=1 on a curve (more than 1 px off the straight line) over 150 ms or more at under 3000 px/s, then "
          "one trusted pointerup, and no pointercancel (#347)",
          all(
        (l := r["list"])["downs"] == 1 and l["ups"] == 1 and l["cancels"] == 0 and l["trusted"] and l["moves"] >= 10
        and l["off"] > 1 and l["span_ms"] >= 150 and l["px_s"] is not None and l["px_s"] < 3000 for r in loads),
        f"runs={[(r['tag'], r['list']) for r in loads]}", "abx drag; C1, C2, C4, C9")

    def moved(offsets, want, after):
        return offsets[after] and offsets[after - 1] and all(
            abs(n - p - w) <= 10 for n, p, w in zip(offsets[after], offsets[after - 1], want))
    check("drag: in those loads `drag <map hint> --by 150 -60` and then `--by -200 40` exit 0, and the map's offset "
          "changes by each delta within 10 px (#347)",
          all(r["exits"][4:8] == [0] * 4 and r["offsets"][0] == [0, 0]
              and moved(r["offsets"], (150, -60), 1) and moved(r["offsets"], (-200, 40), 2)
              for r in loads),
          f"runs={[(r['tag'], r['exits'][4:8], r['offsets']) for r in loads]}", "abx drag --by; #347")
    check("drag: in those loads `drag <Volume> --by 200 0` on a slider thumb that takes no keys exits 0, and its "
          "value goes from 20 to 70 within one step (#347)",
          all(r["exits"][8:10] == [0, 0] and r["volume"][0] == [20] and r["volume"][1]
              and abs(r["volume"][1][0] - 70) <= 1 for r in loads),
          f"runs={[(r['tag'], r['exits'][8:10], r['volume']) for r in loads]}", "abx drag --by; #347")
    check("drag: in those loads `drag <Errand A> --to <Errand C>` on a list sorted with HTML5 drag-and-drop "
          "(draggable=true) exits 1 with `error: drag: this page uses HTML5 drag-and-drop, which abx does not drive`, "
          "and the probe saw no mousedown and no pointerdown during it (#347)",
          all(r["h5_out"] == [1, "error: drag: this page uses HTML5 drag-and-drop, which abx does not "
                                 "drive"] and r["h5_seen"] == [] for r in loads),
          f"runs={[(r['tag'], r['h5_out'], r['h5_seen']) for r in loads]}", "abx drag: HTML5 refused; #347")
    check("drag: in those loads `drag <Meeting notes> --by 0 80` on a link exits 1 with `error: drag: Chrome …`; the "
          "probe saw one pointerdown, a pointercancel and no pointerup during it, and the next snapshot still reads "
          "drag.html (#347)",
          all(r["lk_out"][0] == 1 and r["lk_out"][1].startswith("error: drag: Chrome ")
              and r["lk_seen"] == ["down", "cancel"] and r["exits"][11] == 0
              and r["after"] and "/drag.html?tag=" in r["after"][0] for r in loads),
          f"runs={[(r['tag'], r['lk_out'], r['lk_seen'], r['after']) for r in loads]}", "abx drag: a link; #347")
    o = abx("open", f"{BASE}/drag.html?tag=dragconfirm&confirm")
    s = abx("snapshot")
    no = abx("drag", ref(s.out, "StaticText", "Task 3") or "e0", "--to", ref(s.out, "StaticText", "Task 1") or "e0")
    a = abx("snapshot")
    yes = abx("drag", ref(a.out, "StaticText", "Task 3") or "e0", "--to", ref(a.out, "StaticText", "Task 1") or "e0",
              "--dialog", "accept")
    b = abx("snapshot")
    asked = 'dialog: confirm "Move Task 3 here?" -> '
    check("drag: on drag.html?confirm the drop asks `Move Task 3 here?`: `drag <Task 3> --to <Task 1>` prints the "
          "confirm dismissed and the order stays 1, 2, 3, 4; the same drag with `--dialog accept` prints it accepted "
          "and the order becomes 3, 1, 2, 4 (#347)",
          [x.code for x in (o, s, no, a, yes, b)] == [0] * 6
          and f"{asked}dismissed (to answer OK instead, rerun with --dialog accept)" in no.out
          and order(a.out) == "1, 2, 3, 4" and f"{asked}accepted" in yes.out and order(b.out) == "3, 1, 2, 4",
          f"exits={[x.code for x in (o, s, no, a, yes, b)]} dismissed={no.out.strip()!r} order={order(a.out)} "
          f"accepted={yes.out.strip()!r} order={order(b.out)}", "abx drag --dialog; #347")


def check_drop_target():
    """#347 V347-1: drag.html's Shelves section has a Box, a scroll box that shows Shelf A and the top 12 px of Shelf
    B's 36 (the Floor sits right under the box, where the rest of Shelf B would be), and a Tray under a Sale banner that
    covers all of it. A release after a press on the Box shows `Dropped on: <id of the element under the pointer>`."""

    def dropped(out):
        m = re.search(r'"Dropped on: ([\w-]+)"', out)
        return m and m[1]

    loads = []
    for i in range(3):
        tag = f"dragdrop{i}"
        o = abx("open", f"{BASE}/drag.html?tag={tag}")
        s = abx("snapshot")
        box = ref(s.out, "StaticText", "Box") or "e0"
        shelf = abx("drag", box, "--to", ref(s.out, "StaticText", "Shelf B") or "e0")
        a = abx("snapshot")
        tray = abx("drag", box, "--to", ref(s.out, "StaticText", "Tray") or "e0")
        b = abx("snapshot")
        loads.append({"tag": tag, "exits": [x.code for x in (o, s, shelf, a, b)], "shelf": dropped(a.out),
                      "tray_out": [tray.code, tray.line1], "after": dropped(b.out), "tray": tray})
    time.sleep(1.5)  # the last load's probe post
    for r in loads:
        held = ((page_line("drag.html", r["tag"]) or {}).get("x") or {}).get("held", [])
        r["tray_seen"] = [h["ty"] for h in in_window(held, r.pop("tray"))]
    check("drag: on drag.html, `drag <Box> --to <Shelf B>`, with 12 px of Shelf B's 36 shown by its scroll box, exits "
          "0 and the page shows `Dropped on: shelf-b`, 3 of 3 fresh loads (#347 V347-1)",
          all(r["exits"][:4] == [0] * 4 and r["shelf"] == "shelf-b" for r in loads),
          f"runs={[(r['tag'], r['exits'], r['shelf']) for r in loads]}", "abx drag --to: clipped target; #347 V347-1")
    check("drag: in those loads `drag <Box> --to <Tray>`, with a Sale banner over all of the Tray, exits 1 with "
          "`error: drag: the drop target <ref> is not clickable (covered …); nothing was pressed`, the probe saw no "
          "pointerdown, pointerup or move with a button held during it, and the page still shows `Dropped on: "
          "shelf-b` (#347 V347-1)",
          all(
        r["tray_out"][0] == 1 and re.fullmatch(r"error: drag: the drop target e\d+ is not clickable \(covered .*\); "
                                               r"nothing was pressed", r["tray_out"][1] or "")
        and r["tray_seen"] == [] and r["exits"][4] == 0 and r["after"] == "shelf-b" for r in loads),
        f"runs={[(r['tag'], r['tray_out'], r['tray_seen'], r['after']) for r in loads]}",
        "abx drag --to: covered target; #347 V347-1")


def check_spinner():
    """#348: spinner.html's Search button shows a full-page "Searching…" overlay for a random 3 to 8 s, then results;
    its Sort by price link pushes ?sort=price 4 s after its click. The page logs each step with its Date.now(), which
    `text` prints, so a wait's end (the harness's clock, the same machine's) is compared with the page's own times.
    Each run is a fresh load."""

    def logged(out, what):
        m = re.search(rf"{what} at (\d+)", out)
        return int(m[1]) if m else None

    def counts(tag):
        l = page_line("/spinner.html", tag) or {"inputs": None, "x": {}}
        return [l["inputs"], l["x"].get("mmRaw"), l["x"].get("wheels"), len(l["x"].get("keys", []))]

    runs = []
    for i in range(3):
        tag = f"spin{i}"
        o = abx("open", f"{BASE}/spinner.html?tag={tag}")
        s = abx("snapshot")
        c = abx("click", ref(s.out, "button", "Search") or "e0")
        before_gone = counts(tag)
        g = abx("wait", "--gone", "Searching…")
        t = abx("text")
        time.sleep(1.5)  # the probe posts within 150 ms of an input
        after_gone = counts(tag)
        s2 = abx("snapshot")
        k = abx("click", ref(s2.out, "link", "Sort by price") or "e0")
        before_url = counts(tag)
        u = abx("wait", "--url", "sort=price")
        t2 = abx("text")
        time.sleep(1.5)
        after_url = counts(tag)
        removed, clicked, pushed = logged(t.out, "overlay removed"), logged(t2.out, "sort clicked"), \
            logged(t2.out, "url changed")
        runs.append({"tag": tag, "exits": [x.code for x in (o, s, c, g, t, s2, k, u, t2)],
                     "gone": [g.line1, removed and round(g.t0 * 1000 - removed), removed and round(g.t1 * 1000 - removed)],
                     "url": [u.line1, f"url={BASE}/spinner.html?tag={tag}&sort=price " in u.out,
                             clicked and round(u.t1 * 1000 - clicked), pushed and round(u.t1 * 1000 - pushed),
                             pushed and u.t0 * 1000 < pushed],
                     "inputs": [before_gone, after_gone, before_url, after_url]})
    check("wait --gone: on spinner.html, after `click` Search, `wait --gone \"Searching…\"` starts while the overlay "
          "shows and exits 0 no earlier than the page's logged removal of it and at most 0.5 s after, 3 of 3 fresh "
          "loads (#348)",
          all(r["exits"] == [0] * 9 and r["gone"][0] == "ok" and r["gone"][1] is not None
              and r["gone"][1] < 0 <= r["gone"][2] <= 500 for r in runs),
          f"runs={[(r['tag'], r['exits'], r['gone']) for r in runs]} (line1, wait start and end in ms after removal)",
          "#348 wait --gone")
    check("wait --url: after `click` Sort by price, `wait --url \"sort=price\"` starts before the page's logged "
          "pushState and exits 0 with url= the pushed ?sort=price URL 0 to 0.5 s after it, 3 of 3 fresh loads (#348)",
          all(r["exits"] == [0] * 9 and r["url"][0] == "ok" and r["url"][1]
              and None not in r["url"][2:4] and 0 <= r["url"][3] <= 500
              and r["url"][4]
              for r in runs),
          f"runs={[(r['tag'], r['url']) for r in runs]} (line1, url= line, ms after the click, ms after the push, "
          f"wait began before the push)", "#348 wait --url")
    check("wait --gone/--url: the probe counts no click, key, mouse move or wheel during either wait (#348)",
          all(r["inputs"][0][0] is not None and r["inputs"][0] == r["inputs"][1]
              and r["inputs"][2] == r["inputs"][3] for r in runs),
          f"runs={[(r['tag'], r['inputs']) for r in runs]} ([inputs, mousemoves, wheels, keys] before and after "
          f"wait --gone, then wait --url)", "#348 wait reads only")
    stay = abx("wait", "--gone", "Flights from SFO", "--timeout", "2")
    never = abx("wait", "--url", "sort=nothing", "--timeout", "2")
    none, two = abx("wait"), abx("wait", "--gone", "Searching…", "--url", "sort=price")
    check("wait --gone/--url: text that stays on the page and a url that never comes each time out with exit 1, "
          "naming the text or the url the tab has; `wait` with no option, or with two, exits 2 (#348)",
          [stay.code, never.code, none.code, two.code] == [1, 1, 2, 2]
          and stay.line1 == 'error: timeout: "Flights from SFO" still on the page after 2 s'
          and never.line1 == f'error: timeout: "sort=nothing" not in the url {BASE}/spinner.html?tag=spin2&sort=price '
            f'after 2 s',
          f"exits={[stay.code, never.code, none.code, two.code]} gone={stay.line1!r} url={never.line1!r} "
          f"none={none.err.strip()[-120:]!r} two={two.err.strip()[-120:]!r}", "#348 wait timeouts and usage")


def check_table_sort():
    """#353: table.html lists 120 players, 10 to a page. Team, Games, Goals, Assists and Points each hold a button and
    start with aria-sort=none; Player has no aria-sort. A click on a header's button sorts the rows by that column,
    ascending first, then descending on the next click, sets aria-sort on that header and none on the others. Each
    load is fresh; `text` prints each row's cells tab-separated, Points last."""

    def sorts(out):
        return re.findall(r'^\s*- (\S+ ".*?")(?: = ".*?")? \((?:[a-z]+, )*(sorted [a-z]+)\) \[', out, re.M)

    def points(out):
        cells = [row.split("\t") for row in out.splitlines()]
        return [int(c[-1]) for c in cells if len(c) == 6 and c[-1].isdigit()]

    loads = []
    for i in range(3):
        tag = f"sort{i}"
        cmds = [abx("open", f"{BASE}/table.html?tag={tag}"), abx("snapshot")]
        cmds.append(abx("click", ref(cmds[-1].out, "button", "Points") or "e0"))
        cmds += [abx("snapshot"), abx("text")]
        cmds.append(abx("click", ref(cmds[-2].out, "button", "Points") or "e0"))
        cmds += [abx("snapshot"), abx("text")]
        loads.append({"tag": tag, "exits": [c.code for c in cmds],
                      "sorts": [sorts(cmds[k].out) for k in (1, 3, 6)],
                      "points": [points(cmds[k].out) for k in (4, 7)]})
    check("table sort: on 3 of 3 fresh loads of table.html no snapshot line says sorted before any click; after one "
          "click on the Points header's button only the Points button line says `sorted ascending`, after a second "
          "click only it says `sorted descending` (#353)",
          all(r["exits"] == [0] * 8 and r["sorts"] == [
        [], [('button "Points"', "sorted ascending")], [('button "Points"', "sorted descending")]] for r in loads),
          f"runs={[(r['tag'], r['exits'], r['sorts']) for r in loads]}", "#353 aria-sort in the snapshot")
    check("table sort: on each of those loads the 10 Points values `text` prints after the first click rise, and "
          "after the second click fall from a value at least the largest the first click showed (#353)",
          all(len(up) == len(down) == 10 and up == sorted(up) and down == sorted(down, reverse=True)
              and down[0] >= up[-1] for up, down in (r["points"] for r in loads)),
          f"runs={[(r['tag'], r['points']) for r in loads]} (Points after the first click, then the second)",
          "#353 the page sorted as the snapshot says")
    forms = []
    for i, names in enumerate(("shadowRoot,shadowRoot", "parentNode")):
        cmds = [abx("open", f"{BASE}/table.html?tag=sortform{i}&form={names}&sort=points"), abx("snapshot")]
        forms.append({"form": names, "exits": [c.code for c in cmds], "sorts": sorts(cmds[1].out),
                      "errors": [c.line1 for c in cmds if c.code]})
    check("table sort: on table.html sorted by Points on load, with the table in a <form> holding two hidden inputs "
          "named shadowRoot, and on another load one named parentNode, the snapshot exits 0 and only the Points "
          "button line says `sorted ascending` (#353)",
          all(r["exits"] == [0, 0] and r["sorts"] == [('button "Points"', "sorted ascending")]
              for r in forms), f"runs={forms}", "#353 a form's controls shadow its DOM properties")


def check_grid_rows():
    """#354: table.html's Players grid (role=grid, aria-rowcount=500) draws its header row (aria-rowindex 1) and 29 of
    its 499 player rows, from the first one in view, each with its aria-rowindex, and draws them again as it scrolls.
    The page's `Drawn: rows a-b` line names the player rows it drew. Each load is fresh."""

    def grid_line(out):
        m = re.search(r'^\s*- grid "Players" \((.*)\) \[e\d+\]$', out, re.M)
        return m and m.group(1)

    def drawn(out):
        m = re.search(r'^\s*- StaticText "Drawn: rows (\d+)-(\d+)" \[', out, re.M)
        return m and (int(m.group(1)), int(m.group(2)))

    loads = []
    for i in range(3):
        tag = f"grid{i}"
        cmds = [abx("open", f"{BASE}/table.html?tag={tag}"), abx("snapshot")]
        cmds.append(abx("hover", ref(cmds[-1].out, "gridcell", "1") or "e0"))
        cmds += [abx("scroll", "down", "1500"), abx("snapshot")]
        loads.append({"tag": tag, "exits": [c.code for c in cmds], "grid": [grid_line(cmds[k].out) for k in (1, 4)],
                      "drawn": [drawn(cmds[k].out) for k in (1, 4)]})
    check("grid rows: on 3 of 3 fresh loads of table.html the default snapshot lists the Players grid "
          "(aria-rowcount=500) as `- grid \"Players\" (rows 1-30 of 500) [eN]` (#354)",
          all(r["exits"][:2] == [0, 0] and r["grid"][0] == "rows 1-30 of 500"
              and r["drawn"][0] == (2, 30) for r in loads),
          f"runs={[(r['tag'], r['exits'][:2], r['grid'][0], r['drawn'][0]) for r in loads]}", "#354 the rows drawn")
    check("grid rows: on each of those loads, after `hover` on the grid's cell \"1\" and `scroll down 1500`, the "
          "grid's line shows a later range: its header row 1, then the player rows the page's `Drawn: rows a-b` line "
          "names (#354)",
          all(r["exits"] == [0] * 5 and r["drawn"][1] and r["drawn"][1][0] > 2
              and r["grid"][1] == "rows 1, {}-{} of 500".format(*r["drawn"][1]) for r in loads),
          f"runs={[(r['tag'], r['exits'], r['grid'][1], r['drawn'][1]) for r in loads]}",
          "#354 the range follows the scroll")


def check_wait_state():
    """#349: waitstate.html fills its From field 3 s after load, enables its Continue button 5 s after load, and
    expands its Fare details disclosure 4 s after a click on it. The page logs each change with its Date.now(), which
    `text` prints, so a wait's start and end (the harness's clock, the same machine's) are compared with the page's own
    times. Each run is a fresh load."""

    def logged(out, what):
        m = re.search(rf"{what} at (\d+)", out)
        return int(m[1]) if m else None

    def counts(tag):
        l = page_line("/waitstate.html", tag) or {"inputs": None, "x": {}}
        return [l["inputs"], l["x"].get("mmRaw"), l["x"].get("wheels"), len(l["x"].get("keys", []))]

    def timing(w, at):
        return [w.line1, at and round(w.t0 * 1000 - at), at and round(w.t1 * 1000 - at)]

    runs = []
    for i in range(3):
        tag = f"state{i}"
        o = abx("open", f"{BASE}/waitstate.html?tag={tag}")
        s = abx("snapshot")
        field, go, details = (ref(s.out, *n) or "e0" for n in
                              (("textbox", "From"), ("button", "Continue"), ("button", "Fare details")))
        before = counts(tag)
        f = abx("wait", "--ref", field, "--value", "SFO")
        c = abx("wait", "--ref", go, "--state", "enabled")
        time.sleep(1.5)  # the probe posts within 150 ms of an input
        after = counts(tag)
        k = abx("click", details)
        clicked = counts(tag)
        d = abx("wait", "--ref", details, "--state", "expanded")
        t = abx("text")
        time.sleep(1.5)
        runs.append({"tag": tag, "exits": [x.code for x in (o, s, f, c, k, d, t)],
                     "waits": [timing(f, logged(t.out, "from filled")), timing(c, logged(t.out, "continue enabled")),
                               timing(d, logged(t.out, "details expanded"))],
                     "inputs": [before, after, clicked, counts(tag)]})
    check("wait --ref: on waitstate.html, `wait --ref <From> --value SFO`, `wait --ref <Continue> --state enabled` "
          "and, after `click` Fare details, `wait --ref <Fare details> --state expanded` each start before the page's "
          "logged change and exit 0 at most 0.5 s after it, 3 of 3 fresh loads (#349)",
          all(r["exits"] == [0] * 7 and all(
              w[0] == "ok" and w[1] is not None and w[1] < 0 <= w[2] <= 500 for w in r["waits"]) for r in runs),
          f"runs={[(r['tag'], r['exits'], r['waits']) for r in runs]} (per wait: line1, its start and end in ms after "
          f"the page's logged change; From, Continue, Fare details)", "#349 wait --ref")
    late = abx("wait", "--ref", details, "--state", "collapsed", "--timeout", "2")
    full = abx("wait", "--ref", field, "--value", "LAX", "--timeout", "2")
    bare = abx("wait", "--ref", field)
    time.sleep(1.5)
    quiet = counts(tag)
    check("wait --ref: a wait that times out exits 1 naming the state the ref is in (`--state collapsed` on the "
          "expanded Fare details the click focused, `--value LAX` on the filled From field); `wait --ref` with "
          "neither `--state` nor `--value` exits 2 (#349)",
          [late.code, full.code, bare.code] == [1, 1, 2]
          and late.line1 == f'error: timeout: {details} not collapsed after 2 s; now: button "Fare details" '
           f'(expanded, focused)'
          and full.line1 == f'error: timeout: "LAX" not in the value of {field} after 2 s; now: textbox "From" = "SFO"',
          f"exits={[late.code, full.code, bare.code]} collapsed={late.line1!r} value={full.line1!r} "
          f"bare={bare.err.strip()[-120:]!r}", "#349 wait --ref timeouts and usage")
    o2 = abx("open", f"{BASE}/waitstate.html?tag={tag}")
    w = abx("wait", "--ref", go, "--state", "enabled")
    k2 = abx("click", go)
    check("wait --ref: after the page reloads, `wait --ref` and `click` on a ref from before the reload each exit 1 "
          "with `error: stale ref, run snapshot` (#349)",
          [o2.code, w.code, k2.code] == [0, 1, 1]
          and w.line1 == k2.line1 == "error: stale ref, run snapshot",
          f"exits={[o2.code, w.code, k2.code]} wait={w.line1!r} click={k2.line1!r}", "#349 a ref from before a reload")
    check("wait --ref: the probe counts no click, key, mouse move or wheel during any `wait --ref` (#349)",
          all(r["inputs"][0][0] is not None and r["inputs"][0] == r["inputs"][1]
              and r["inputs"][2] == r["inputs"][3] for r in runs) and quiet == runs[-1]["inputs"][3],
          f"runs={[(r['tag'], r['inputs']) for r in runs]} last after the timeouts={quiet} ([inputs, mousemoves, "
          f"wheels, keys] before and after the From and Continue waits, then after the click and the Fare details "
          f"wait)", "#349 wait --ref reads only")


def check_tabs():
    """#350: `abx tabs` lists the agent's own tab chain. tabs.html opens tabs2.html in a new tab, which opens tabs3.html
    in another; the harness opens a page with no opener through Chrome's /json/new. Own agent and ABX_HOME, after the
    action-log check; its tabs and the foreign one are closed afterwards."""
    env = dict(ENV, ABX_AGENT="tb", ABX_HOME=str(RUN / "home-tb"))
    foreign = f"{BASE}/tabs.html?tag=foreign"

    def pages():
        return [t["url"] for t in json.loads(DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/list",
                                                         timeout=5).read()) if t.get("type") == "page"]

    def counts():
        l = page_line("/tabs3.html") or {"inputs": None, "x": {}}
        return [l["inputs"], l["x"].get("mmRaw"), l["x"].get("wheels"), len(l["x"].get("keys", []))]

    def front_kept(c):
        pre = [fp_ for (t, fp_, _) in SAMPLES if t < c.t0][-1:]
        during = [fp_ for (t, fp_, _) in SAMPLES if c.t0 <= t <= c.t1 + 0.3]
        cpid = next((cp_ for (_, _, cp_) in SAMPLES if cp_), None)
        return bool(pre and during and cpid) and pre[0] != cpid and set(during) == set(pre), (pre, during[:8], cpid)

    o = abx("open", BASE + "/tabs.html", env=env)
    s = abx("snapshot", env=env)
    c2 = abx("click", ref(s.out, "link", "Open tab two") or "e0", env=env)
    s = abx("snapshot", env=env)
    c3 = abx("click", ref(s.out, "link", "Open tab three") or "e0", env=env)
    DIRECT.open(urllib.request.Request(f"http://127.0.0.1:{CDP_PORT}/json/new?{foreign}", method="PUT"),
                timeout=5).read()
    wait_for(lambda: page_line("/tabs3.html"))
    time.sleep(1.5)
    before, open3 = counts(), pages()
    t3 = abx("tabs", env=env)
    time.sleep(1.5)  # the probe posts within 150 ms of an input
    after = counts()
    b = abx("back", env=env)
    t2 = abx("tabs", env=env)
    open2 = pages()
    want3 = ["ok", f"- {BASE}/tabs.html · Tabs", f"  - {BASE}/tabs2.html · Tab two",
             f"    - {BASE}/tabs3.html · Tab three (current)"]
    want2 = ["ok", f"- {BASE}/tabs.html · Tabs", f"  - {BASE}/tabs2.html · Tab two (current)"]
    check("tabs: after `click` on target=_blank links through tabs.html, tabs2.html and tabs3.html, `abx tabs` prints "
          "three lines, tabs.html first and each tab under the tab that opened it, tabs3.html marked (current); after "
          "one `back` (it closes tabs3.html) it prints two, tabs2.html marked (current) (#350)",
          [o.code, c2.code, c3.code, t3.code, b.code, t2.code] == [0] * 6
          and t3.out.splitlines() == want3 and t2.out.splitlines() == want2,
          f"exits={[o.code, c2.code, c3.code, t3.code, b.code, t2.code]} tabs={t3.out.splitlines()} "
          f"back={b.out.strip()[-160:]!r} tabs after back={t2.out.splitlines()}", "abx tabs; #350")
    check("tabs: a page the harness opened through Chrome's /json/new (no opener) is open during both listings and in "
          "neither (#350)",
          foreign in open3 and foreign in open2 and foreign not in t3.out + t2.out,
          f"foreign open: {foreign in open3}, {foreign in open2}; listed: {foreign in t3.out + t2.out}",
          "abx tabs: only the chain; #350")
    check("tabs: the probe on tabs3.html counts no mousedown, mouseup, click, key, mousemove or wheel during `abx "
          "tabs` (#350)",
          before[0] is not None and before == after, f"[inputs, mousemoves, wheels, keys] before={before} "
          f"after={after}", "abx tabs sends no input; #350")
    kept = [front_kept(c) for c in (t3, t2)]
    check("tabs: the frontmost app stays the same app, never the test Chrome, during each `abx tabs` (#350)",
          all(ok for ok, _ in kept), f"[(ok, (front before, during, chrome))]={kept}",
          "abx tabs: no focus change; #350")
    for t in json.loads(DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=5).read()):
        if t.get("type") == "page" and re.search(r"/tabs[23]?\.html", t.get("url", "")):  # test cleanup only
            DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/close/{t['id']}", timeout=5).read()


def check_tabs_journey():
    """#361: tabsjourney.html lists three hotels, each with a `View deal` link (target=_blank) to tabsdetail.html?id=N,
    which shows that hotel's price and rating; id=2 draws its price 5 s after load, and id=3 first redirects once with
    location.replace. chain.html?n=N links to chain.html?n=N+1 in a new tab, up to n=5. After each command the harness
    waits 1 s, so the focus check reads the front app 0.7 to 1.0 s after it. Own agent and ABX_HOME, after the
    action-log check; the journey's `back`s close every tab it opens."""
    env = dict(ENV, ABX_AGENT="tj", ABX_HOME=str(RUN / "home-tj"))
    steps = []

    def step(*a):
        steps.append(abx(*a, env=env))
        time.sleep(1.0)
        return steps[-1]

    def first(r, prefix):
        return next((l for l in r.out.splitlines() if l.startswith(prefix)), None)

    def tab_lines(r):
        return [l for l in r.out.splitlines() if l.startswith(("closed tab: ", "url="))]

    deals = [("$212", "8.7"), ("$164", "9.1"), ("$238", "7.9")]
    runs = []
    for i in range(2):
        start = f"{BASE}/tabsjourney.html?tag=tj{i}"
        o = step("open", start)
        read = []
        for k in range(3):
            s = step("snapshot")
            links = [rf for ro, na, rf, _ in refs(s.out) if ro == "link" and na == "View deal"]
            c = step("click", links[k] if len(links) == 3 else "e0")
            w = step("wait", "--text", "per night")
            d = step("snapshot")
            b = step("back")
            price, rating = re.search(r"Price: (\$\d+) per night", d.out), re.search(r"Rating: ([\d.]+) / 10", d.out)
            read.append({"exits": [x.code for x in (s, c, w, d, b)], "new tab": first(c, "new tab: "),
                         "read": (price and price[1], rating and rating[1]), "back": tab_lines(b)})
        runs.append({"open": o.code, "start": start, "deals": read})

    def deal_ok(start, k, d):
        page = f"{BASE}/tabsdetail.html?" + ("id=1", "id=2", "id=3&r=1")[k]
        return d == {"exits": [0] * 5, "new tab": f"new tab: {page}", "read": deals[k],
                     "back": [f"closed tab: {page}", f"url={start} title=Hotel results"]}
    check("tabs journey: on tabsjourney.html, for each of the three `View deal` links (target=_blank) `click` prints "
          "`new tab:` with that deal's tabsdetail.html URL (for the deal that redirects, the URL it lands on), `wait "
          "--text \"per night\"` and `snapshot` read the price and rating the deal shows (one draws its price 5 s "
          "after load, one first redirects with location.replace), and `back` prints `closed tab:` with the same URL "
          "and then url= of tabsjourney.html, 2 of 2 fresh loads (#361)",
          all(r["open"] == 0 and all(deal_ok(r["start"], k, d) for k, d in enumerate(r["deals"]))
              for r in runs), f"runs={runs}", "#361 compare-in-tabs journey")

    chain = [f"{BASE}/chain.html?n={n}" for n in range(1, 6)]

    def listing(k):
        return ["ok"] + [f"{'  ' * n}- {chain[n]} · Chain {n + 1}" + (" (current)" if n == k - 1 else "")
                         for n in range(k)]

    o = step("open", chain[0])
    got, want = [], []
    for n in range(1, 5):
        s = step("snapshot")
        c = step("click", ref(s.out, "link", "Next tab") or "e0")
        t = step("tabs")
        got.append({"exits": [s.code, c.code, t.code], "new tab": first(c, "new tab: "), "tabs": t.out.splitlines()})
        want.append({"exits": [0, 0, 0], "new tab": f"new tab: {chain[n]}", "tabs": listing(n + 1)})
    for n in range(4, 0, -1):
        b = step("back")
        t = step("tabs")
        got.append({"exits": [b.code, t.code], "back": tab_lines(b), "tabs": t.out.splitlines()})
        want.append({"exits": [0, 0], "back": [f"closed tab: {chain[n]}", f"url={chain[n - 1]} title=Chain {n}"],
                     "tabs": listing(n)})
    check("tabs journey: four `click`s on Next tab (target=_blank) from chain.html?n=1 each print `new tab:` with the "
          "next chain page, and four `back`s from chain.html?n=5 each print `closed tab:` and then url= of the page "
          "before it, the last chain.html?n=1; `abx tabs` after each of them lists the chain, 2 to 5 tabs and back to "
          "1, the last one marked (current) (#361)",
          o.code == 0 and got == want,
          f"open exit={o.code} steps differing (got, want)={[(g, w) for g, w in zip(got, want) if g != w]}",
          "#361 tab chain; abx tabs (#350)")

    cpid = next((cp_ for (_, _, cp_) in SAMPLES if cp_), None)

    def front_back(c):
        pre = [fp_ for (t, fp_, _) in SAMPLES if t < c.t0][-1:]
        after = [fp_ for (t, fp_, _) in SAMPLES if c.t1 + 0.7 <= t <= c.t1 + 1.0]
        return (bool(pre and after and cpid) and pre[0] != cpid and set(after) == {pre[0]}), (pre, after, cpid)
    moved = [(" ".join(c.argv), seen) for c in steps for ok, seen in [front_back(c)] if not ok]
    check("focus: in the tabs journey (#361), the app frontmost before each command is frontmost again 0.7 to 1.0 s "
          "after it returns, and it is never the test Chrome",
          bool(steps) and not moved,
          f"commands={len(steps)} front not back after (command, (before, 0.7-1.0 s after, chrome))={moved[:5]}",
          "#361 focus; DESIGN v2.2 focus restore")

    pages = ("/tabsjourney.html", "/tabsdetail.html", "/chain.html")

    def loads():
        return sorted((l["page"], l["tag"]) for l in latest_per_page() if l["page"] in pages)
    want_loads = sorted([(pages[0], "tj0"), (pages[0], "tj1")] + [(pages[1], "none")] * 6 + [(pages[2], "none")] * 5)
    check("tabs journey: tabsjourney.html (both loads), tabsdetail.html (six loads; the redirect's first page loads "
          "no probe) and chain.html (five loads) each post probe rows, so the probe-wide checks cover them (#361)",
          wait_for(lambda: loads() == want_loads), f"loads={loads()}",
          "#361 compare-in-tabs journey; probe-wide checks")


def check_clipped():
    """#181: clipped.html cuts a link with an ellipsis in a list item and in a fixed-width table cell, shows a third of
    the strip's Edge button, shows none of Past end in a strip that does not scroll, and holds, inside an
    overflow:hidden box, buttons it does not cut
    (absolute with the containing block outside it, fixed), beside a link two thirds outside its own positioned
    overflow:hidden box. Each click point must come from what the containers show: every try lands on the element, and
    what shows nothing is refused before any wheel or press."""
    o = abx("open", BASE + "/clipped.html?tag=clip")
    s = abx("snapshot")

    def tries(role, name, n=6):
        return [abx("click", ref(s.out, role, name) or "e0") for _ in range(n)]

    def probe():
        time.sleep(1.2)
        return wait_for(lambda: page_line("clipped.html", "clip")) or {"x": {"clicks": [], "wheels": None}}

    def downs(pl, el):
        return [c for c in pl["x"]["clicks"] if c["el"] == el and c["clicked"] == el]

    li = tries("link", "Quarterly report for the golf course bookings, with every tee time we sold this season.pdf")
    td = tries("link", "Members list exported from the booking system in December.csv")
    pl = probe()
    check("clipped: 6 clicks each on a link cut by an ellipsis in its list item and one in a fixed-width table cell "
          "all land on the link (#181)",
          o.code == 0 and s.code == 0 and all(r.code == 0 for r in li + td)
          and len(downs(pl, "lilink")) == len(downs(pl, "tdlink")) == 6,
          f"open/snapshot={o.code}/{s.code} exits li={[r.code for r in li]} td={[r.code for r in td]} "
          f"refusals={sorted({r.line1 for r in li + td if r.code})} landed li/td={len(downs(pl, 'lilink'))}/"
          f"{len(downs(pl, 'tdlink'))} press x li={[c['x'] for c in downs(pl, 'lilink')]} "
          f"td={[c['x'] for c in downs(pl, 'tdlink')]}", "#181")

    edge = tries("button", "Edge")
    pl = probe()
    check("clipped: 6 clicks on a button a third shown at the right end of a horizontal scroller all land on it (#181)",
          all(r.code == 0 for r in edge) and len(downs(pl, "edge")) == 6,
          f"exits={[r.code for r in edge]} refusals={sorted({r.line1 for r in edge if r.code})} "
          f"landed={len(downs(pl, 'edge'))} press x={[c['x'] for c in downs(pl, 'edge')]}", "#181")

    r = abx("click", ref(s.out, "button", "Past end") or "e0")
    after = probe()
    check("clipped: a button wholly past the end of a strip that clips and does not scroll (overflow:hidden) is "
          "refused (`scrolled out of its container`) with no wheel and no mousedown (#181)",
          r.code == 1 and r.line1 == "error: not clickable (scrolled out of its container)"
          and after["x"]["wheels"] == pl["x"]["wheels"] and len(after["x"]["clicks"]) == len(pl["x"]["clicks"])
          and after["x"].get("scrollNoWheel") == 0,
          f"exit={r.code} line1={r.line1!r} wheels {pl['x']['wheels']} -> {after['x']['wheels']} mousedowns "
          f"{len(pl['x']['clicks'])} -> {len(after['x']['clicks'])} scrollNoWheel={after['x'].get('scrollNoWheel')}",
          "#181; D9")

    esc = abx("click", ref(s.out, "button", "Escaped") or "e0")
    fix = abx("click", ref(s.out, "button", "Fixed") or "e0")
    badge = tries("link", "Badge link")
    pl = probe()
    check("clipped: buttons an overflow:hidden box does not cut (absolute with its containing block outside it, "
          "fixed) are clicked; 6 clicks on an absolute link two thirds outside its own positioned overflow:hidden box "
          "land on it (#181)",
          esc.code == 0 and fix.code == 0 and all(r.code == 0 for r in badge)
          and len(downs(pl, "escaped")) == len(downs(pl, "fixed")) == 1 and len(downs(pl, "badge")) == 6,
          f"exits escaped/fixed={esc.code}/{fix.code} badge={[r.code for r in badge]} "
          f"refusals={sorted({r.line1 for r in [esc, fix, *badge] if r.code})} landed escaped/fixed/badge="
          f"{len(downs(pl, 'escaped'))}/{len(downs(pl, 'fixed'))}/{len(downs(pl, 'badge'))} "
          f"badge press x={[c['x'] for c in downs(pl, 'badge')]}", "#181")

    r = abx("click", ref(s.out, "link", "Inline wrapped link") or "e0")
    pl = probe()
    check("clipped: a link in an inline span with overflow:hidden, which cuts nothing on an inline box, is clicked "
          "(#181)",
          r.code == 0 and len(downs(pl, "inlink")) == 1,
          f"exit={r.code} line1={r.line1!r} landed={len(downs(pl, 'inlink'))}", "#181")

    dd = tries("link", "Dropdown item")
    pl = probe()
    check("clipped: 6 clicks on a link in an absolute dropdown below a header with overflow-x:clip (its overflow-y "
          "stays visible) all land on it (#181)",
          all(r.code == 0 for r in dd) and len(downs(pl, "ddlink")) == 6,
          f"exits={[r.code for r in dd]} refusals={sorted({r.line1 for r in dd if r.code})} "
          f"landed={len(downs(pl, 'ddlink'))} press y={[c['y'] for c in downs(pl, 'ddlink')]}", "#181")

    deep, fdeep, said, wheels = [], [], [], []
    for _ in range(3):  # a fresh load each time: the shell's list and the card's frame start scrolled to the top
        o = abx("open", BASE + "/clipped.html?tag=clipdeep")
        for _ in range(10):  # the iframe loads after the page
            s = abx("snapshot")
            if o.code or s.code or fref(s.out, "button", "Frame deep"):
                break
            time.sleep(0.5)
        deep.append(abx("click", ref(s.out, "link", "Deep row link") or "e0"))
        fdeep.append(abx("click", fref(s.out, "button", "Frame deep") or "e0"))
        said.append(re.search(r"Frame deep clicked trusted=(\w+) wheels=(\d+)", abx("text").out))
        time.sleep(1.2)
        wheels.append((page_line("clipped.html", "clipdeep") or {"x": {}})["x"].get("wheels") or 0)
    landed = [r for r in deep if r.code == 0 and any(c["el"] == c["clicked"] == "deep" for c in clicks_in(r))]
    check("clipped: a link below the fold of a scrolling list inside an overflow:hidden app shell is wheeled into "
          "view and clicked, from 3 fresh loads (#181)",
          len(landed) == 3 and all(wheels),
          f"exits={[r.code for r in deep]} refusals={sorted({r.line1 for r in deep if r.code})} "
          f"landed={len(landed)} wheels per load={wheels}", "#181")
    check("clipped: a button below the fold of an iframe inside an overflow:hidden card is wheeled into view and "
          "clicked, from 3 fresh loads (#181)",
          all(r.code == 0 for r in fdeep) and all(m and m[1] == "true" and int(m[2]) for m in said),
          f"exits={[r.code for r in fdeep]} refusals={sorted({r.line1 for r in fdeep if r.code})} "
          f"frame text={[m and m[0] for m in said]}", "#181")

    o = abx("open", BASE + "/clipped.html?tag=clipzoom")
    s = abx("snapshot")
    sized = {el: tries("button", name, 3) for el, name in
             [("sbtn", "Scaled"), ("zbtn", "Zoomed"), ("zcbtn", "Zoom card"), ("rbtn", "Turned end")]}
    time.sleep(1.2)
    pl = wait_for(lambda: page_line("clipped.html", "clipzoom")) or {"x": {"clicks": []}}
    check("clipped: 3 clicks each on a button wholly shown in an overflow:hidden box scaled 2x, one zoomed 2x, one "
          "inside a zoom:1.5 wrapper, and near the far end of a vertical scroller turned -90deg all land on it (#181)",
          o.code == 0 and s.code == 0 and all(r.code == 0 for rs in sized.values() for r in rs)
          and all(len(downs(pl, el)) == 3 for el in sized),
          f"open/snapshot={o.code}/{s.code} exits={ {el: [r.code for r in rs] for el, rs in sized.items()} } "
          f"refusals={sorted({r.line1 for rs in sized.values() for r in rs if r.code})} "
          f"landed={ {el: len(downs(pl, el)) for el in sized} }", "#181")

    o = abx("open", BASE + "/clipped.html?tag=clipmirror")
    s = abx("snapshot")
    mirrored = {el: tries("button", name, 3) for el, name in
                [("mb1", "Mirror one"), ("mb2", "Mirror two"), ("mb3", "Mirror three")]}
    time.sleep(1.2)
    pl = wait_for(lambda: page_line("clipped.html", "clipmirror")) or {"x": {"clicks": []}}
    check("clipped: 3 clicks each on a button wholly shown at the mirrored end of an overflow:hidden box with a left "
          "border, mirrored by transform:scaleX(-1), by scale:-1 1 and by transform:rotateY(180deg), all land on it "
          "(#181)",
          o.code == 0 and s.code == 0 and all(r.code == 0 for rs in mirrored.values() for r in rs)
          and all(len(downs(pl, el)) == 3 for el in mirrored),
          f"open/snapshot={o.code}/{s.code} exits={ {el: [r.code for r in rs] for el, rs in mirrored.items()} } "
          f"refusals={sorted({r.line1 for rs in mirrored.values() for r in rs if r.code})} "
          f"landed={ {el: len(downs(pl, el)) for el in mirrored} }", "#181")


def check_roles():
    """#178: roles.html has a date grid, a menu of checkbox and radio items, a tree, a closed and an open <details>,
    and two links named "View details" by aria-label whose visible text differs. The default snapshot lists each
    control with its states and each link's text under it; a click on the closed summary shows (expanded) next time."""
    o = abx("open", BASE + "/roles.html")
    s = abx("snapshot")
    want = ['- gridcell "8" (disabled) [', '- gridcell "9" (selected) [', '- menuitemcheckbox "Show carts" (checked) [',
            '- menuitemradio "Sort by time" (checked) [', '- treeitem "Courses" [', '- treeitem "Lessons" (expanded) [',
            '- DisclosureTriangle "More filters" [', '- DisclosureTriangle "Price" (expanded) [']
    miss = [w for w in want if w not in s.out]
    check("snapshot: a date grid, a menu, a tree and <details> list their own lines with their states (disabled, "
          "selected, checked, expanded) (#178)",
          o.code == 0 and s.code == 0 and not miss,
          f"open exit={o.code} snapshot exit={s.code} missing={miss}", "abx snapshot: control states; #178")
    ls = [ln.strip() for ln in s.out.splitlines()]
    above = {t: ls[i - 1] for i, ln in enumerate(ls) for t in ("$45 · 2:30 PM · 4 spots", "$52 · 3:10 PM · 2 spots")
             if ln.startswith(f'- StaticText "{t}" [')}
    check("snapshot: links named by aria-label keep their visible text on a line under them (#178)",
          s.code == 0 and len(above) == 2
          and all(a.startswith('- link "View details" [') for a in above.values()),
          f"line above each text={above}", "abx snapshot: visible text inside an aria-labelled control; #178")
    c = abx("click", ref(s.out, "DisclosureTriangle", "More filters") or "e0")
    s2 = abx("snapshot")
    after = [ln.strip() for ln in s2.out.splitlines() if "More filters" in ln or "Walking only" in ln]
    check("snapshot: after a click on a closed <details> summary the next snapshot shows it (expanded) (#178)",
          c.code == 0 and s2.code == 0 and any(
              a.startswith('- DisclosureTriangle "More filters" (expanded') for a in after)
          and any(a.startswith('- checkbox "Walking only"') for a in after),
          f"click exit={c.code} line1={c.line1!r} snapshot exit={s2.code} lines={after}",
          "abx snapshot: verify a <details> opened; #178")


FRAME_REF = re.compile(r'^\s*- (\S+) "(.*)" \[(f\d+e\d+)\]')


def fref(out, role, name):
    return next((m[3] for m in map(FRAME_REF.match, out.splitlines()) if m and m[1] == role and m[2] == name), None)


def text_sections(out):
    """`abx text` output -> {its `- iframe` line ('' for the page): the text under it} (#167)."""
    sections, head = {}, ""
    for ln in out.splitlines()[1:]:
        if ln.startswith('- iframe "'):
            head = ln
        else:
            sections.setdefault(head, []).append(ln)
    return {h: "\n".join(v) for h, v in sections.items()}


def section(sections, prefix):
    return next((v for h, v in sections.items() if h.startswith(prefix)), None)


def check_frames():
    """#9: frames.html has a same-origin iframe and a cross-site one (localhost vs 127.0.0.1: its own process)."""
    # about:blank after a cacheable page gets a fresh renderer and page2 reuses it, so page2's abx world id is the id
    # frames.html's same-origin frame gets in its own fresh renderer: the id an abx that kept it would run in (#187)
    abx("open", f"http://localhost:{WEB_PORT}/page2.html?tag=framesprev")
    abx("open", "about:blank")
    abx("open", f"http://localhost:{WEB_PORT}/page2.html?tag=framesprev")
    o = abx("open", BASE + "/frames.html?tag=frames")
    check("frames: `open` of frames.html from a page on another site reports frames.html's url and title, not its "
          "same-origin iframe's (#187)",
          o.code == 0 and f"url={BASE}/frames.html?tag=frames title=Frames" in o.out,
          f"exit={o.code} out={o.out.strip()!r}", "#187; TELLS B3")
    s = abx("snapshot")
    for _ in range(10):  # the iframes load after the page
        if s.code != 0 or all(fref(s.out, "button", f"{k} frame button") for k in ("same", "cross")):
            break
        time.sleep(0.5)
        s = abx("snapshot")
    r = {(k, role): fref(s.out, role, f"{k} frame {what}") for k in ("same", "cross")
         for role, what in (("button", "button"), ("textbox", "field"))}
    framed = all(r.values())
    check("frames: snapshot lists same-origin and cross-site (out-of-process) iframe content with frame refs",
          o.code == 0 and s.code == 0 and framed and r["same", "button"][:2] != r["cross", "button"][:2]
          and 'iframe "Cross-site frame" -> http://localhost:' in s.out,
          f"open exit={o.code} snapshot exit={s.code} refs={r} out={s.out[:600]!r}", "#9 snapshot inside iframes")
    c = [abx("click", r[k, "button"] or "e0") for k in ("same", "cross")]
    t = [abx("type", r[k, "textbox"] or "e0", f"{k}Typed") for k in ("same", "cross")]
    after = abx("snapshot")
    check("frames: click lands in both iframes (trusted)",
          all(x.code == 0 for x in c) and "same clicked trusted=true" in after.out
          and "cross clicked trusted=true" in after.out,
          f"click exits={[x.code for x in c]} outs={[x.out[:120] for x in c]} after={after.out[:700]!r}",
          "#9 click inside iframes")
    check("frames: type lands in both iframes", all(x.code == 0 for x in t) and "same typed sameTyped" in after.out
          and "cross typed crossTyped" in after.out,
          f"type exits={[x.code for x in t]} outs={[x.out[:120] for x in t]}", "#9 type inside iframes")

    def frame_row(k):
        return next((l for l in latest_per_page() if l["page"] == FRAME_PAGE and l["fields"].get("f") == f"{k}Typed"),
                    None)

    def field_keydowns(l):
        return sum(1 for k in l["x"]["keys"] if k["ty"] == "d" and k["el"] == "f")

    def took_input(l):
        return l is not None and {"b", "f"} <= {c["clicked"] for c in l["x"]["clicks"]} and field_keydowns(l) > 0

    def seen(l):
        return l and {"clicks": [(c["clicked"], c["moves"], c["buttons"]) for c in l["x"]["clicks"]],
                      "f keydowns": field_keydowns(l), "inputUnfocused": l["inputUnfocused"], "cdpEver": l["cdpEver"],
                      "untrusted": l["untrustedInput"], "b3": l["b3"], "ctx diff": (l.get("ctx") or {}).get("diff")}

    rows = {k: wait_for(lambda k=k: frame_row(k)) for k in ("same", "cross")}
    check("frames: the same-origin and the cross-site iframe documents each post probe rows showing abx's clicks and "
          "keys, so the probe-wide checks cover them (#187)",
          all(map(took_input, rows.values())), f"{ {k: seen(l) for k, l in rows.items()} }",
          "#187; TELLS B13")
    w = [abx("wait", "--text", f"{k} clicked trusted=true", "--timeout", "5") for k in ("same", "cross")]
    check("frames: wait --text finds each iframe's click result, which only that iframe shows (#167)",
          all(x.code == 0 for x in w),
          f"wait exits={[x.code for x in w]} {[round(x.secs, 1) for x in w]}s outs={[x.out[:120] for x in w]}",
          "#167 wait --text inside iframes")
    o = abx("open", BASE + "/frames.html?tag=framelate&late=1500")
    w = [abx("wait", "--text", t_, "--timeout", "10") for t_ in ("late frame button", "same tee times loaded")]
    tx = abx("text")
    check("frames: wait --text finds an iframe the page adds 1.5 s after loading, and late text in another (#167)",
          o.code == 0 and all(x.code == 0 for x in w) and w[0].secs < 6,
          f"open exit={o.code} wait exits={[x.code for x in w]} {[round(x.secs, 1) for x in w]}s "
          f"outs={[x.out[:120] for x in w]}", "#167 wait --text: frames listed again while waiting")
    sec = text_sections(tx.out)
    page, same = sec.get("", ""), section(sec, f'- iframe "Same-origin frame" -> {BASE}/frame.html?name=same')
    cross = section(sec, '- iframe "Cross-site frame" -> http://localhost:')
    late = section(sec, '- iframe "Late frame" -> http://localhost:')
    check("frames: text prints each iframe's text under its `- iframe` line, not in the page's text (#167)",
          tx.code == 0 and "Frames" in page and "frame button" not in page
          and "same tee times loaded" in (same or "") and "cross frame button" in (cross or "")
          and "late frame button" in (late or ""),
          f"exit={tx.code} sections={ {h[:70]: v[:80] for h, v in sec.items()} }", "#167 text inside iframes")
    abx("open", BASE + "/frames.html?tag=framecap&captcha=1")
    cap = abx("snapshot")
    for _ in range(10):
        if cap.code != 0:
            break
        time.sleep(0.5)
        cap = abx("snapshot")
    check("frames: captcha frame inside an iframe -> exit 3, its content not listed",
          cap.code == 3 and "challenge:" in cap.out and "captcha frame" not in cap.out,
          f"exit={cap.code} out={cap.out[:600]!r}", "#9 captcha frames hand off, never acted on")


def check_presentational_frame():
    """#278: frames.html's role=presentation iframe, which Chrome gives the AX role IframePresentational."""
    head = f'- iframe "" -> {BASE}/frame.html?name=pres'
    o = abx("open", BASE + "/frames.html?tag=framepres")
    w = abx("wait", "--text", "pres frame button", "--timeout", "5")
    check("frames: wait --text finds the text inside a role=presentation iframe (Chrome role IframePresentational) "
          "(#278)",
          o.code == 0 and w.code == 0,
          f"open exit={o.code} wait exit={w.code} {round(w.secs, 1)}s out={w.out[:200]!r}",
          "#278 wait --text inside a role=presentation iframe")
    s = abx("snapshot")
    pres = fref(s.out, "button", "pres frame button")
    check("frames: snapshot lists a role=presentation iframe's button with a frame ref under its `- iframe \"\"` line "
          "(#278)",
          s.code == 0 and pres is not None and head in s.out.splitlines(),
          f"exit={s.code} ref={pres} out={s.out[:900]!r}", "#278 snapshot inside a role=presentation iframe")
    tx = abx("text")
    sec = text_sections(tx.out)
    check("frames: text prints a role=presentation iframe's text under its `- iframe` line, not in the page's text "
          "(#278)",
          tx.code == 0 and "pres frame button" in sec.get(head, "")
          and "pres frame button" not in sec.get("", ""),
          f"exit={tx.code} sections={ {h[:70]: v[:80] for h, v in sec.items()} }",
          "#278 text inside a role=presentation iframe")
    c = abx("click", pres or "e0")
    after = abx("snapshot")
    check("frames: click on a role=presentation iframe's button lands in that frame, trusted (#278)",
          c.code == 0 and "pres clicked trusted=true" in after.out,
          f"click exit={c.code} out={c.out[:200]!r} after={after.out[:900]!r}",
          "#278 click inside a role=presentation iframe")


def check_role_frames():
    """#301: roleframes.html's frames, whose owner elements Chrome gives an AX role other than Iframe: role=region,
    role=application and role=none iframes (the last two cross-site), an <object> and an <embed>."""
    other = f"http://localhost:{WEB_PORT}"
    urls = {"region": BASE, "app": other, "none": other, "object": BASE, "embed": BASE}
    urls = {k: f"{u}/frame.html?name={k}" for k, u in urls.items()}

    def head(lines, k):
        return next((ln for ln in lines if ln.startswith('- iframe "') and ln.endswith(f"-> {urls[k]}")), None)
    o = abx("open", BASE + "/roleframes.html?tag=roleframes")
    w = [abx("wait", "--text", f"{k} frame button", "--timeout", "5") for k in urls]
    only = [abx(*a) for k in ("object", "embed") for a in (("open", f"{BASE}/roleframes.html?tag=roleonly&only={k}"),
                                                           ("wait", "--text", f"{k} frame button", "--timeout", "5"))]
    check("frames: wait --text finds the button text inside a role=region iframe, a cross-site role=application one, "
          "a cross-site role=none one, an <object> and an <embed> (roleframes.html), and on a page whose only frame "
          "is the <object> or the <embed> (#301)",
          o.code == 0 and all(x.code == 0 for x in w + only),
          f"open exit={o.code} wait exits={[x.code for x in w]} {[round(x.secs, 1) for x in w]}s "
          f"only-object/embed open, wait exits={[x.code for x in only]} outs={[x.out[:120] for x in w + only]}",
          "#301 wait --text inside frames whose owner has another AX role")
    abx("open", BASE + "/roleframes.html?tag=roleframes")
    s = abx("snapshot")
    for _ in range(10):  # the frames load after the page
        if s.code != 0 or all(fref(s.out, "button", f"{k} frame button") for k in urls):
            break
        time.sleep(0.5)
        s = abx("snapshot")
    refs = {k: fref(s.out, "button", f"{k} frame button") for k in urls}
    heads = {k: head(s.out.splitlines(), k) for k in urls}
    check("frames: snapshot lists the button inside each of those five frames with a frame ref, under an `- iframe` "
          "line naming the frame's url (#301)",
          s.code == 0 and all(refs.values()) and all(heads.values()),
          f"exit={s.code} refs={refs} heads={heads} out={s.out[:1500]!r}",
          "#301 snapshot inside frames whose owner has another AX role")
    tx = abx("text")
    sec = text_sections(tx.out)
    inner = {k: sec.get(head(sec, k), "") for k in urls}
    check("frames: text prints each of those five frames' text under its `- iframe` line, not in the page's text "
          "(#301)",
          tx.code == 0 and all(f"{k} frame button" in v for k, v in inner.items())
          and "frame button" not in sec.get("", ""),
          f"exit={tx.code} sections={ {h[:80]: v[:80] for h, v in sec.items()} }",
          "#301 text inside frames whose owner has another AX role")
    c = [abx("click", refs[k] or "e0") for k in urls]
    after = abx("text")
    check("frames: click on the button inside each of those five frames lands in that frame, trusted (#301)",
          all(x.code == 0 for x in c) and all(f"{k} clicked trusted=true" in after.out for k in urls),
          f"click exits={[x.code for x in c]} outs={[x.out[:120] for x in c]} after={after.out[:900]!r}",
          "#301 click inside frames whose owner has another AX role")


def check_pdf_frames():
    """#301: OWNERS_JS leaves out the viewer's <embed type="application/x-google-chrome-pdf">, so `snapshot` of a PDF
    attaches to the viewer's frame and not to the PDF content frame that <embed> holds (#393 asks the owner to rule).
    Snapshot output is the same either way; the agent's state records each frame snapshot attached to."""
    pdf = BASE + "/doc.pdf"

    def frame_urls():
        return {t["id"]: t["url"] for t in json.loads(DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/list",
                                                                  timeout=5).read()) if t["type"] == "iframe"}
    o = abx("open", pdf)
    content = wait_for(lambda: pdf in frame_urls().values())
    s = abx("snapshot")
    urls = frame_urls()
    recorded = [urls.get(f["frame"], f["frame"]) for f in
                json.loads((HOME / "agents" / f"{AGENT}.json").read_text())["snapshot"].get("frames", [])]
    check("frames: on a PDF tab (doc.pdf), once Chrome has made the PDF content frame inside the viewer, snapshot "
          "records exactly one frame, the viewer's chrome-extension:// frame (#301; the owner has not ruled on the "
          "attach, #393)",
          o.code == 0 and s.code == 0 and content and len(recorded) == 1
          and recorded[0].startswith("chrome-extension://"),
          f"open exit={o.code} snapshot exit={s.code} PDF content frame made={content} recorded={recorded} "
          f"out={s.out[:300]!r}", "#301 PDF: snapshot attaches to the viewer's frame only (#393)")


def check_shadow_text():
    """#167: shadow.html renders its results into an open shadow root 1.5 s after loading, with a nested component."""
    o = abx("open", BASE + "/shadow.html?tag=shadow")
    w = [abx("wait", "--text", t_, "--timeout", "10") for t_ in ("3 tee times found", "Nested note ready")]
    tx = abx("text")
    check("shadow: wait --text finds text an open shadow root renders 1.5 s after loading, a nested one's too (#167)",
          o.code == 0 and all(x.code == 0 for x in w) and w[0].secs < 6,
          f"open exit={o.code} wait exits={[x.code for x in w]} {[round(x.secs, 1) for x in w]}s "
          f"outs={[x.out[:120] for x in w]}", "#167 wait --text inside open shadow roots")
    check("shadow: text prints the open shadow roots' text, not their <style> or the text they replaced (#167)",
          tx.code == 0 and "Tee times" in tx.out and "3 tee times found" in tx.out
          and "Nested note ready" in tx.out and "darkgreen" not in tx.out and "Searching" not in tx.out,
          f"exit={tx.code} out={tx.out[:300]!r}", "#167 text inside open shadow roots")


def check_wait_spaces():
    """#273: spaces.html keeps words apart with a no-break space, a <br> and the tab between two table cells, which
    `snapshot` prints as one space."""
    o, s = abx("open", BASE + "/spaces.html?tag=spaces"), abx("snapshot")
    names = ["Tee times Monday", "Price: $45 · 4 spots", "Book now", "7:05 AM", "$45"]
    w = [abx("wait", "--text", t_, "--timeout", "5") for t_ in names[:3] + ["7:05 AM $45"]]
    check("wait: --text finds within 1 s each name `snapshot` prints for words a no-break space or a <br> keeps "
          "apart, and two table cells' text joined by a space (#273)",
          o.code == 0 and all(f'"{t_}" [' in s.out for t_ in names)
          and all(x.code == 0 and x.secs < 1 for x in w),
          f"open exit={o.code} snapshot={s.out[:400]!r} wait exits={[x.code for x in w]} "
          f"{[round(x.secs, 2) for x in w]}s outs={[x.out[:120] for x in w]}", "#273 wait --text whitespace")


def check_mac_keys():
    """#169: keys.html shows its scrollY, the caret in Notes and the key events of the last chord."""
    def status():
        m = re.search(r"scrollY=(\d+) caret=(\d+)-(\d+) chord=(\S*)", abx("text").out)
        return {"y": int(m[1]), "caret": (int(m[2]), int(m[3])), "chord": m[4].split(",")} if m else {}

    o = abx("open", BASE + "/keys.html")
    sc = abx("scroll", "down", "2000")
    before = status()
    p = abx("press", "Meta+ArrowUp")
    w = abx("wait", "--text", "scrollY=0 ", "--timeout", "5")
    after = status()
    check("press: Meta+ArrowUp after `scroll down 2000` brings the page to the top (#169)",
          o.code == 0 and sc.code == 0 and before.get("y", 0) >= 1000 and p.code == 0
          and w.code == 0 and after.get("y") == 0,
          f"open exit={o.code} scroll exit={sc.code} press exit={p.code} wait exit={w.code} "
          f"scrollY {before.get('y')} -> {after.get('y')} chord={after.get('chord')}", "abx press; #169")
    s = abx("snapshot")
    t = abx("type", ref(s.out, "textbox", "Notes") or "e0", "hello world")
    typed = status()
    p = abx("press", "Meta+ArrowLeft")
    w = abx("wait", "--text", "caret=0-0 ", "--timeout", "5")
    after = status()
    check("press: Meta+ArrowLeft in a textarea moves the caret to the line start (#169)",
          t.code == 0 and typed.get("caret") == (11, 11) and p.code == 0 and w.code == 0
          and after.get("caret") == (0, 0),
          f"type exit={t.code} press exit={p.code} wait exit={w.code} caret {typed.get('caret')} -> "
          f"{after.get('caret')} chord={after.get('chord')}", "abx press; #169")
    p = abx("press", "Meta+Enter")
    after = status()
    want = ["keydown:MetaLeft+meta", "keydown:Enter+meta", "keyup:Enter+meta", "keyup:MetaLeft"]
    check("press: Meta+Enter shows the page keydown and keyup with metaKey, no keypress (#169)",
          p.code == 0 and after.get("chord") == want,
          f"press exit={p.code} chord={after.get('chord')} want={want}", "abx press; #169")


def check_type_appends():
    """#170: on fields.html the Search box, Reply (textarea), Message (contenteditable) and City (an ARIA combobox that
    takes ArrowDown, with any modifier, to pick a suggestion) hold text that fills each box, so the click lands inside
    it; `type` without --clear adds the text at the end. Three runs, a fresh page each."""
    def value(out, role, name):
        m = re.search(rf'^\s*- {role} "{name}"(?: = "(.*?)")?(?: \([a-z, ]+\))? \[', out, re.M)
        return m and m[1]

    runs = []
    for _ in range(3):
        o = abx("open", BASE + "/fields.html")
        s = abx("snapshot")
        typed = [abx("type", ref(s.out, role, name) or "e0", text) for role, name, text in (
            ("textbox", "Search box", " near me"), ("textbox", "Reply", " today"), ("textbox", "Message", " again"),
            ("spinbutton", "Count", "0"), ("combobox", "City", " CA"))]
        a = abx("snapshot")
        runs.append({"exits": [o.code, s.code, *[t.code for t in typed], a.code],
                     **{name: value(a.out, role, name) for role, name in (
                         ("textbox", "Search box"), ("textbox", "Reply"), ("textbox", "Message"),
                         ("spinbutton", "Count"), ("combobox", "City"))}})
    ran = all(c == 0 for r in runs for c in r["exits"])
    check("type: three runs of ` near me` into an input holding `San Francisco golf courses` each read back `San "
          "Francisco golf courses near me` (#170)",
          ran and all(r["Search box"] == "San Francisco golf courses near me" for r in runs),
          f"runs={[(r['exits'], r['Search box']) for r in runs]}", "abx type appends; #170")
    check("type: three runs into a textarea and a contenteditable whose text fills the box each append at the end "
          "(#170)",
          ran and all(r["Reply"] == "tee times at baylands golf course today"
                      and r["Message"] == "Hello there again" for r in runs),
          f"runs={[(r['Reply'], r['Message']) for r in runs]}", "abx type appends; #170")
    check("type: three runs of `0` into a number field holding 1234567 each read back 12345670, never stepped (#170)",
          ran and all(r["Count"] == "12345670" for r in runs),
          f"runs={[r['Count'] for r in runs]}", "abx type: no stepping arrow into a number field; #170")
    check("type: three runs into an ARIA combobox whose ArrowDown picks a suggestion each append, no suggestion "
          "picked (#170)",
          ran and all(r["City"] == "San Jose CA" for r in runs), f"runs={[r['City'] for r in runs]}",
          "abx type: no ArrowDown into a one-line field; #170")
    s = abx("snapshot")
    typed = [abx("type", ref(s.out, "textbox", "Empty box") or "e0", text) for text in ("hello", " world")]
    a = abx("snapshot")
    check("type: `hello` then ` world` into one empty field reads back `hello world` (#170)",
          all(t.code == 0 for t in typed) and value(a.out, "textbox", "Empty box") == "hello world",
          f"type exits={[t.code for t in typed]} value={value(a.out, 'textbox', 'Empty box')!r}",
          "abx type appends; #170")
    rtl = []
    for _ in range(3):
        o = abx("open", BASE + "/fields.html")
        s = abx("snapshot")
        typed = [abx("type", ref(s.out, "textbox", name) or "e0", " ok") for name in ("Hebrew name", "Hebrew city")]
        a = abx("snapshot")
        rtl.append({"exits": [o.code, s.code, *[t.code for t in typed], a.code],
                    "values": [value(a.out, "textbox", name) for name in ("Hebrew name", "Hebrew city")]})
    check("type: three runs of ` ok` into right-to-left inputs (dir=rtl, CSS direction:rtl) each append after the "
          "text, not before it (#170)",
          all(c == 0 for r in rtl for c in r["exits"])
          and all(r["values"] == ["שלום עולם טוב מאוד ok", "תל אביב יפו מרכז ok"] for r in rtl),
          f"runs={[(r['exits'], r['values']) for r in rtl]}", "abx type: Cmd+ArrowLeft in a right-to-left field; #170")


EDITOR = re.compile(r'^\s*- textbox "(|Rich Text Area)"(?: = "(.*?)")?(?: \([a-z, ]+\))? \[((?:f\d+)?e\d+)\]$')
RTE_FRAME = '- iframe "Rich Text Area" -> about:srcdoc'


def check_editors():
    """#286: fields.html's editors with no ARIA role: a contenteditable div holding "has text", an empty Quill-shaped
    editor, and an iframe whose body is the editor (TinyMCE, CKEditor 4). On main none has a line with a ref in the
    default snapshot (evidence/issues/286-contenteditable-textbox/r1-coder/main-repro.txt). Three runs, a fresh page
    each."""
    def editors(out):
        """[(value, ref)] of the nameless textboxes in page order, then of the iframe editor right under its frame."""
        ls = out.splitlines()
        return [(m[2] or "", m[3]) for i, m in enumerate(map(EDITOR.match, ls))
                if m and (not m[1] or ls[i - 1] == RTE_FRAME and m[3].startswith("f"))]

    runs = []
    for _ in range(3):
        o = abx("open", BASE + "/fields.html")
        s = abx("snapshot")
        before = editors(s.out)
        typed = [abx("type", rf, text) for (_, rf), text in zip(before, (" hello", "hello", "hello"))]
        a = abx("snapshot")
        runs.append({"exits": [o.code, s.code, *[t.code for t in typed], a.code], "said": [t.line1 for t in typed],
                     "before": before, "after": editors(a.out)})
    check("snapshot: on fields.html a role-less contenteditable div, an empty Quill-shaped editor and the "
          "contenteditable body of an iframe each get a `textbox` line, the iframe one right under its `- iframe` "
          "line, 3 of 3 runs (#286)",
          all(r["exits"][:2] == [0, 0] and [v for v, _ in r["before"]] == ["has text", "", ""]
              for r in runs),
          f"runs={[(r['exits'][:2], r['before']) for r in runs]}", "abx snapshot: editors with no ARIA role; #286")
    check("type: `type <ref> \"hello\"` into each of those three editors exits 0 with `ok` and the next snapshot "
          "shows the text as that line's value, 3 of 3 runs, a fresh load each (#286)",
          all(r["exits"] == [0] * 6 and r["said"] == ["ok"] * 3
              and r["after"] == [("has text hello", r["before"][0][1]), ("hello", r["before"][1][1]),
                                 ("hello", r["before"][2][1])] for r in runs),
          f"runs={[(r['exits'], r['said'], r['after']) for r in runs]}", "abx type into an editor; #286")


def check_chip_editors():
    """#228: chip.html's editors hold a mention chip, a contenteditable=false span. A click on the chip puts the caret
    inside it, where the keys insert nothing; main's `type` sent them there and printed `ok`
    (evidence/issues/228-chip-type-drop/r1-coder/repro/). Reply's chip spans the band a click lands in, Note's comes
    first so the click lands on its text, and Chip (the #170 r2 verifier's field) lets the click land on either; the
    two Shadow fields repeat Reply and Note in an open shadow root. Three fresh loads, then six for Chip."""
    refused = "error: nothing typed (focus is on a part of the field that takes no text)"
    texts = {"Reply": " thanks", "Shadow reply": " thanks", "Note": " tomorrow", "Shadow note": " tomorrow"}

    def value(out, name):
        m = re.search(rf'^\s*- textbox "{name}"(?: = "(.*?)")?(?: \([a-z, ]+\))? \[', out, re.M)
        return m and " ".join((m[1] or "").split())

    def typed(r):
        return "".join(k["key"] for k in keys_in(r) if k["ty"] == "d" and len(k["key"]) == 1)

    runs = []
    for i in range(3):
        o = abx("open", f"{BASE}/chip.html?tag=chip{i}")
        s = abx("snapshot")
        ts = {name: abx("type", ref(s.out, "textbox", name) or "e0", text) for name, text in texts.items()}
        ts["Keys"] = abx("type", ref(s.out, "textbox", "Keys") or "e0", " thanks")
        a = abx("snapshot")
        time.sleep(1.2)
        runs.append({"exits": [o.code, s.code, a.code], **{name: (t.code, t.line1, typed(t), value(a.out, name))
                                                            for name, t in ts.items()}})
    check("type: on chip.html, `type` into Reply and into Shadow reply (in an open shadow root), whose `@Robert "
          "Johnson-Smith` chip (a contenteditable=false span) spans the band a click lands in, exits 1 `nothing typed "
          "(focus is on a part of the field that takes no text)`; the page sees the keys and the field still reads "
          "`Hi @Robert Johnson-Smith`, 3 of 3 fresh loads (#228)",
          all(r["exits"] == [0] * 3 and r["Note"][2] == " tomorrow"
              and all(r[name] == (1, refused, " thanks", "Hi @Robert Johnson-Smith")
                      for name in ("Reply", "Shadow reply")) for r in runs),
          f"runs (exits open/snapshot/snapshot; per field: exit, line1, keys the page saw, value after)="
          f"{[(r['exits'], r['Reply'], r['Shadow reply'], r['Note'][2]) for r in runs]}",
          "abx type: caret in a chip; #228")
    check("type: on chip.html, ` tomorrow` typed into Note and into Shadow note, whose `@Bob` chip comes first so the "
          "click lands on their text, reads back `@Bob see you at the golf course tomorrow`, 3 of 3 fresh loads (#228)",
          all(r["exits"] == [0] * 3 and all(r[name][0] == 0 and r[name][3]
                                             == "@Bob see you at the golf course tomorrow"
                                             for name in ("Note", "Shadow note")) for r in runs),
          f"runs={[(r['exits'], r['Note'], r['Shadow note']) for r in runs]}", "abx type: caret in a chip; #228")
    check("type: on chip.html, ` thanks` typed into Keys (Reply's chip, on a page that inserts each printable key "
          "itself from keydown) exits 0 `ok`, the page sees the keys and the field reads `Hi @Robert Johnson-Smith "
          "thanks`, 3 of 3 fresh loads (#228)",
          all(r["exits"] == [0] * 3
              and r["Keys"] == (0, "ok", " thanks", "Hi @Robert Johnson-Smith thanks") for r in runs),
          f"runs={[(r['exits'], r['Keys']) for r in runs]}", "abx type: caret in a chip; #228")
    chip = []
    for i in range(6):
        o = abx("open", f"{BASE}/chip.html?tag=chipfield{i}")
        s = abx("snapshot")
        t = abx("type", ref(s.out, "textbox", "Chip") or "e0", " yo")
        a = abx("snapshot")
        time.sleep(1.2)
        chip.append(([o.code, s.code, a.code], t.code, t.line1, typed(t), value(a.out, "Chip")))
    check("type: on chip.html, ` yo` typed into Chip (`Hi there ` then an `@Bob` chip; the click can land on either) "
          "exits 0 and reads back `Hi there @Bob yo`, or exits 1 `nothing typed (…)` once the page has seen the keys, "
          "with the field unchanged; never exit 0 with the field unchanged, 6 of 6 fresh loads (#228)",
          all(ex == [0] * 3 and (row in ([0, "ok", " yo", "Hi there @Bob yo"],
                                        [1, refused, " yo", "Hi there @Bob"]))
              for ex, *row in chip),
          f"runs (exits open/snapshot/snapshot, type exit, line1, keys the page saw, value after)={chip}",
          "abx type: caret in a chip; #228")


def check_wheel_point():
    """#287: an act leaves the pointer resting over a data grid mid-page (grid.html), a fixed scrolling sidebar
    (sidenav.html), a focused number field (longform.html) or a map that zooms on a wheel (map.html); the next act's
    target is far below. Its wheel must move the page, not what the pointer rests on, and the act must land in one
    command. Each page shows its state in a `grid=`/`nav=`/`guests=`/`zoom=` line. Three runs, a fresh load each. On
    main each far act is `off-screen` and the grid, the sidebar, the number or the zoom moved instead
    (evidence/issues/287-wheel-under-pointer/r1-coder/repro-main.txt)."""
    def state():
        t = abx("text")
        line = next((ln for ln in t.out.splitlines() if re.match(r"(grid|nav|guests|zoom)=", ln)), "")
        return dict(re.findall(r"(\w+)=(\S*)", line))

    def scrolled(st):
        return (st.get("page") or "0").isdigit() and int(st["page"]) > 0

    pages = [("grid", "click", ("button", "Row 3"), ("button", "Export all"), ()),
             ("sidenav", "click", ("button", "Section 3"), ("button", "Next page: Install"), ()),
             ("longform", "type", ("spinbutton", "Guests"), ("textbox", "Name"), ("12", "Ana")),
             ("map", "click", ("button", "Zoom in"), ("button", "Show all stores"), ())]
    runs = {}
    for name, cmd, first, far, texts in pages:
        for i in range(3):
            o = abx("open", f"{BASE}/{name}.html?tag={name}{i}")
            s = abx("snapshot")
            a = abx(cmd, ref(s.out, *first) or "e0", *texts[:1])
            b = abx(cmd, ref(s.out, *far) or "e0", *texts[1:])
            runs.setdefault(name, []).append(([o.code, s.code, a.code, b.code], b.line1, state()))
    ok = lambda name, want: all(ex == [0] * 4 and scrolled(st) and want(st) for ex, _, st in runs[name])
    check("wheel: after a click on a row inside a 70vh data grid mid-page (grid.html), `Export all` 150vh below is "
          "clicked in one command, the page scrolled and the grid's scrollTop still 0, 3 of 3 runs, a fresh load each "
          "(#287)",
          ok("grid", lambda st: st.get("grid") == "0" and st.get("clicked") == "export"),
          f"runs (exits open/snapshot/click/click, far line1, state)={runs['grid']}", "abx click: wheel point; #287")
    check("wheel: after a click on a section in a fixed scrolling sidebar (sidenav.html), `Next page: Install` 220vh "
          "down the article is clicked in one command, the page scrolled and the sidebar's scrollTop still 0, 3 of 3 "
          "runs (#287)",
          ok("sidenav", lambda st: st.get("nav") == "0" and st.get("clicked") == "next"),
          f"runs (exits open/snapshot/click/click, far line1, state)={runs['sidenav']}", "abx click: wheel point; #287")
    check("wheel: `type` 12 into a number field, then `type` Ana into a text field 150vh below it (longform.html): "
          "both exit 0, the page scrolled and the number field still holds 12, 3 of 3 runs (#287)",
          ok("longform", lambda st: st.get("guests") == "12" and st.get("name") == "Ana"),
          f"runs (exits open/snapshot/type/type, far line1, state)={runs['longform']}", "abx type: wheel point; #287")
    check("wheel: after a click on the `Zoom in` button of a map that zooms on a wheel (map.html), `Show all stores` "
          "200vh below is clicked in one command and the page scrolled, 3 of 3 runs (#287)",
          ok("map", lambda st: st.get("clicked") == "allstores"),
          f"runs (exits open/snapshot/click/click, far line1, state; zoom 11 after `Zoom in`)={runs['map']}",
          "abx click: wheel point; #287")
    for name, url in (("skipmain", "skipmain.html?"), ("grid90", "grid90.html?"), ("maptall", "map.html?tall&"),
                      ("gridfull", "gridfull.html?")):
        first, far = (("button", "Zoom in"), ("button", "Show all stores")) if name == "maptall" else (
            ("button", "Row 3"), ("button", "Export all"))
        for i in range(3):
            o = abx("open", f"{BASE}/{url}tag={name}{i}")
            s = abx("snapshot")
            a = abx("click", ref(s.out, *first) or "e0")
            b = abx("click", ref(s.out, *far) or "e0")
            runs.setdefault(name, []).append(([o.code, s.code, a.code, b.code], b.line1, state()))
    for check_name, name in (("wheel: after a click on a row of a data grid inside a focused `<main tabindex=-1>` that "
                              "also holds the target (skipmain.html), `Export all` below is clicked in one command, "
                              "the page scrolled and the grid's scrollTop still 0, 3 of 3 runs (#287 V287-2)",
                              "skipmain"),
                             ("wheel: after a click on a row of a data grid 88vh tall across the width (grid90.html), "
                              "`Export all` below is clicked in one command, the page scrolled and the grid's "
                              "scrollTop still 0, 3 of 3 runs (#287 V287-3)", "grid90")):
        check(check_name, ok(name, lambda st: st.get("grid") == "0" and st.get("clicked") == "export"),
              f"runs (exits open/snapshot/click/click, far line1, state)={runs[name]}", "abx click: wheel point; #287")
    check("wheel: after a click on `Zoom in` of a map 80vh tall that zooms on a wheel (map.html?tall), `Show all "
          "stores` below is clicked in one command, the page scrolled and the zoom moved one wheel step at most (11, "
          "then 10 or 11), 3 of 3 runs (#287 V287-4)",
          ok("maptall", lambda st: st.get("zoom") in ("10", "11")
             and st.get("clicked") == "allstores"),
          f"runs (exits open/snapshot/click/click, far line1, state; zoom 11 after `Zoom in`)={runs['maptall']}",
          "abx click: wheel step probe; #287")
    check("wheel: after a click on a row of a data grid that fills the viewport (gridfull.html), `Export all` below "
          "is refused `off-screen`, as on main, and the grid's scrollTop is at most one wheel burst (0.7 of the "
          "viewport), 3 of 3 runs (#287 V287-1)",
          all(
        ex == [0, 0, 0, 1] and line1 == "error: not clickable (off-screen)" and st.get("clicked") == "r3"
        and st.get("grid", "").isdigit() and st.get("vh", "").isdigit() and int(st["grid"]) <= 0.7 * int(st["vh"]) + 1
        for ex, line1, st in runs["gridfull"]),
          f"runs (exits open/snapshot/click/click, far line1, state)={runs['gridfull']}",
          "abx click: wheel point; #287")


def check_scroll_pane():
    """#288: panes.html is a page that does not scroll itself: a results list in its own pane on the left, 20 rows that
    grow as it nears its end, beside a map that zooms on a wheel. `hover` on a result, then `scroll`, must wheel where
    the pointer rests: the list scrolls and loads more, the map sees no wheel. Three runs, a fresh load each. On main
    `scroll` first moved the pointer to a random point in the viewport's central half, over the map."""
    runs = []
    for i in range(3):
        o = abx("open", f"{BASE}/panes.html?tag=panes{i}")
        s = abx("snapshot")
        h = abx("hover", ref(s.out, "button", "Result 3") or "e0")
        sc = abx("scroll", "down", "1500")
        line = next((ln for ln in abx("text").out.splitlines() if ln.startswith("list=")), "")
        runs.append(([o.code, s.code, h.code, sc.code], dict(re.findall(r"(\w+)=(\d+)", line))))
    check("scroll: `hover` on a result in a list in its own pane (panes.html), then `scroll down 1500`, scrolls that "
          "list and loads more rows, and the map beside it sees no wheel, 3 of 3 runs, a fresh load each (#288)",
          all(ex == [0] * 4 and int(st.get("list", 0)) > 0 and int(st.get("rows", 0)) > 20
              and st.get("mapwheels") == "0" and st.get("zoom") == "10" for ex, st in runs),
          f"runs (exits open/snapshot/hover/scroll, state)={runs}", "abx scroll: wheel where the pointer rests; #288")


def check_scroll_focused_field():
    """#288 V288-1: Chrome steps a focused number field on a wheel over it, and `type` leaves the field focused. After
    `hover`, `scroll` must not wheel over that field or where the wheel carries it under the pointer: on longform.html,
    a page that scrolls itself, after `hover` on the field or on the heading above it; on panefield.html, after `hover`
    on a result above the field in the same results pane. The field keeps 12. After `type` into panefield.html's Search,
    outside the pane, `hover` on a result then `scroll` still scrolls the list, with no wheel on the map. Three runs
    each, a fresh load each. Before the fix the field became 5, 6 or 7 with every exit 0
    (evidence/issues/288-scroll-keep-pointer/rf1-coder/repro-before.txt, repro-firstfix.txt)."""
    seqs = [("longform", ("spinbutton", "Guests"), "12", ("spinbutton", "Guests")),
            ("longform", ("spinbutton", "Guests"), "12", ("heading", "Booking")),
            ("panefield", ("spinbutton", "Guests"), "12", ("button", "Result 3")),
            ("panefield", ("textbox", "Search"), "x", ("button", "Result 3"))]
    runs = []
    for n, (name, field, text, hovered) in enumerate(seqs):
        for i in range(3):
            o = abx("open", f"{BASE}/{name}.html?tag=hoverfocus{n}{i}")
            s = abx("snapshot")
            t = abx("type", ref(s.out, *field) or "e0", text)
            h = abx("hover", ref(s.out, *hovered) or "e0")
            sc = abx("scroll", "down", "600")
            line = next((ln for ln in abx("text").out.splitlines() if re.match(r"(guests|list)=", ln)), "")
            runs.append(([o.code, s.code, t.code, h.code, sc.code], dict(re.findall(r"(\w+)=(\S*)", line))))
    ok = [ex == [0] * 5 for ex, _ in runs]
    num = lambda st, key: int(st[key]) if st.get(key, "").isdigit() else -1
    check("scroll: `type` 12 into a number field (longform.html), `hover` that field or the heading above it, then "
          "`scroll down 600`: all exit 0, the field still holds 12 and the page scrolled, 3 of 3 runs each, a fresh "
          "load each (#288 V288-1)",
          all(ok[:6]) and all(st.get("guests") == "12" and num(st, "page") > 0 for _, st in runs[:6]),
          f"runs (exits open/snapshot/type/hover/scroll, state; hover Guests x3, then the heading x3)={runs[:6]}",
          "abx scroll: not over or toward a focused field; #288")
    check("scroll: in a results pane holding a number field (panefield.html), `type` 12 into the field, `hover` a "
          "result above it, `scroll down 600`: all exit 0 and the field still holds 12; after `type` into Search, "
          "outside the pane, the same `hover` and `scroll` scroll the list and the map sees no wheel, 3 of 3 runs "
          "each (#288 V288-1)",
          all(ok[6:]) and all(st.get("guests") == "12" for _, st in runs[6:9])
          and all(num(st, "list") > 0 and st.get("mapwheels") == "0" for _, st in runs[9:]),
          f"runs (exits open/snapshot/type/hover/scroll, state; Guests x3, then Search x3)={runs[6:]}",
          "abx scroll: a pane holding the focused field is not wheeled; #288")


def check_scroll_after_click():
    """#288 V288-2: Chrome focuses a button it clicks, and a focused button does not step on a wheel as a focused number
    field does. On panes.html, after `click` on a result and `hover` on another, `scroll down 1500` must still scroll
    the list and load more, with no wheel on the map. Three runs, a fresh load each. Before the fix the list stayed at 0
    and the map zoomed to -5 or -6, every exit 0 (evidence/issues/288-scroll-keep-pointer/r2-verifier/vrepro-branch.txt
    case K)."""
    runs = []
    for i in range(3):
        o = abx("open", f"{BASE}/panes.html?tag=clickpane{i}")
        s = abx("snapshot")
        c = abx("click", ref(s.out, "button", "Result 5") or "e0")
        s2 = abx("snapshot")
        h = abx("hover", ref(s2.out, "button", "Result 3") or "e0")
        sc = abx("scroll", "down", "1500")
        line = next((ln for ln in abx("text").out.splitlines() if ln.startswith("list=")), "")
        runs.append(([o.code, s.code, c.code, s2.code, h.code, sc.code], '"Result 5" (focused)' in s2.out,
                     dict(re.findall(r"(\w+)=(\d+)", line))))
    check("scroll: on panes.html, `click` a result (Chrome focuses the clicked button), `hover` another result, then "
          "`scroll down 1500`: all exit 0, the list scrolls and loads more rows, and the map sees no wheel, 3 of 3 "
          "runs, a fresh load each (#288 V288-2)",
          all(ex == [0] * 6 and focused and int(st.get("list", 0)) > 0 and int(st.get("rows", 0)) > 20
              and st.get("mapwheels") == "0" and st.get("zoom") == "10" for ex, focused, st in runs),
          f"runs (exits open/snapshot/click/snapshot/hover/scroll, Result 5 focused, state)={runs}",
          "abx scroll: a focused button in the pane does not stop the wheel there; #288")


def check_upload():
    """#8: `abx upload` on upload.html, then in iframes (#161). The page gets the files after a trusted click on the
    input or on the control that opens it, and nothing when abx refuses. Runs after the probe-wide checks: in the button
    flow the page clicks its own hidden input, an untrusted click the probe cannot tell from a driver's. Own agent (own
    window) and ABX_HOME, as check_leave_guard: by now the "it" window is the #34 popup."""
    env = dict(ENV, ABX_AGENT="up", ABX_HOME=str(RUN / "home-up"))
    files = RUN / "files"
    files.mkdir()
    resume, second = files / "resume.txt", files / "notes two.txt"
    resume.write_text("hello-from-abx resume\n")
    second.write_text("second file\n")

    def load(tag):
        return abx("open", f"{BASE}/upload.html?tag={tag}", env=env), abx("snapshot", env=env)

    def events(tag, els=None, page="upload.html"):
        """The file-input events (`up`) the page logged, on the inputs with these ids."""
        return [e for e in (page_line(page, tag) or {}).get("up") or [] if els is None or e.get("el") in els]

    def changes(tag, el):
        return [e for e in events(tag, [el]) if e["ty"] == "change"]

    # a plain <input type=file>: the page gets the file, after a trusted click on that input
    o, s = load("up1")
    rf = {n: ref(s.out, "button", n) for n in ("Resume", "Choose files", "Does nothing", "Attachment confirm")}
    check("upload: upload.html opens; the snapshot lists the file input, the chooser button, the decoy and the "
          "off-screen file input (#8)",
          o.code == 0 and s.code == 0 and all(rf.values()), f"open exit={o.code} refs={rf}", "#8")
    u = abx("upload", rf["Resume"] or "e0", str(resume), env=env)
    got = wait_for(lambda: changes("up1", "plain"))
    check("upload: into an <input type=file>: exit 0, `uploaded: resume.txt` (#8)",
          u.code == 0 and "uploaded: resume.txt" in u.out,
          f"exit={u.code} out={u.out.strip().splitlines()}", "#8 abx upload")
    check("upload: the page received the file (name, size, contents) (#8)", len(got) == 1 and got[0]["files"] == [
        {"name": "resume.txt", "size": resume.stat().st_size, "type": "text/plain", "text": resume.read_text()}],
          f"changes={got}", "#8")
    ev = [(e["ty"], e["tr"]) for e in events("up1")]
    check("upload: the page saw a trusted click -> input -> change on the input (#8)",
          ev == [("click", True), ("input", True), ("change", True)], f"events={ev}", "#8; TELLS C18")
    c = got[0] if got else {}
    check("upload: the change comes >= 1 s after a mousedown on that input (#8)",
          c.get("downEl") == "plain" and (c.get("sinceDown") or 0) >= 1000,
          f"downEl={c.get('downEl')} sinceDown={c.get('sinceDown')}ms act={c.get('act')}", "#8; TELLS C18")
    pl = page_line("upload.html", "up1") or {"x": {"clicks": [], "focusLog": []}}
    cl = pl["x"]["clicks"][-1:]
    check("upload: the click on the input was a human click (>=10 moves, buttons==1) (#8)",
          bool(cl) and cl[0]["moves"] >= 10 and cl[0]["buttons"] == 1 and cl[0]["el"] == "plain",
          f"click={cl}", "#8; C2")
    probe = {k: pl.get(k) for k in ("webdriver", "cdpNow", "cdpEver", "untrustedInput", "globals")}
    check("upload: probe on that page: webdriver false, no cdpNow/cdpEver, no untrusted input, no automation globals "
          "(#8)",
          probe == {"webdriver": False, "cdpNow": False, "cdpEver": False, "untrustedInput": False,
                    "globals": []}, f"{probe}", "#8; A1 B1 C1 B2")
    check("upload: window focus/blur during the upload (a native dialog would blur the page; intercepted, none)", True,
          [f for f in pl["x"]["focusLog"] if u.t0 * 1000 <= f["wall"] <= u.t1 * 1000], "TELLS C18 residual (measured)",
          gating=False)

    # a styled button whose handler calls a hidden <input type=file multiple>'s click(): Chrome names that input
    _, s = load("up2")
    u = abx("upload", ref(s.out, "button", "Choose files") or "e0", str(resume), str(second), env=env)
    got = wait_for(lambda: changes("up2", "hidden-file"))
    check("upload: via a button whose handler clicks a hidden multiple input: exit 0, both names (#8)",
          u.code == 0 and "uploaded: resume.txt, notes two.txt" in u.out,
          f"exit={u.code} out={u.out.strip().splitlines()}", "#8")
    check("upload: the hidden input received both files (#8)",
          bool(got) and [f["name"] for f in got[0]["files"]] == ["resume.txt", "notes two.txt"],
          f"changes={got}", "#8")
    check("upload: button flow: the page's own input.click() is untrusted (as for a person); change trusted", True,
          [(e["ty"], e["el"], e["tr"]) for e in events("up2")], "#8 (measured)", gating=False)

    # refusals: none of them may deliver a file
    _, s = load("up3")
    r_resume, r_noop = ref(s.out, "button", "Resume"), ref(s.out, "button", "Does nothing")
    t = abx("upload", r_resume or "e0", str(resume), str(second), env=env)
    check("upload: two files into a single-file input: exit 1, `takes one file` (#8)",
          t.code == 1 and "takes one file" in t.out, f"exit={t.code} line1={t.line1!r}", "#8")
    n = abx("upload", r_noop or "e0", str(resume), env=env)
    check("upload: a ref that opens no chooser: exit 1, `no file chooser opened` (#8)",
          n.code == 1 and "no file chooser opened" in n.out, f"exit={n.code} line1={n.line1!r}", "#8")
    h = abx("upload", ref(s.out, "button", "Attachment confirm") or "e0", str(resume), env=env)
    check("upload: an off-screen honeypot file input is refused (`not clickable`) (#8)",
          h.code == 1 and "not clickable" in h.out, f"exit={h.code} line1={h.line1!r}", "#8; D9")
    d = abx("upload", ref(s.out, "button", "Folder") or "e0", str(resume), env=env)
    check("upload: a folder (webkitdirectory) input: exit 1, `takes a folder`, no `uploaded:` (#8)",
          d.code == 1 and "takes a folder" in d.out and "uploaded:" not in d.out,
          f"exit={d.code} line1={d.line1!r}", "#8")
    m = abx("upload", r_resume or "e0", str(files / "missing.pdf"), env=env)
    check("upload: a missing file is a usage error, exit 2 (#8)",
          m.code == 2 and "no such file" in m.err, f"exit={m.code} stderr={m.err.strip()[-80:]!r}",
          "#8")
    time.sleep(1.2)
    check("upload: the refusals delivered no file to the page (#8)", page_line("upload.html", "up3") is not None
          and not [e for e in events("up3", ("plain", "hp-file", "dir")) if e["ty"] == "change"],
          f"events={events('up3')}", "#8")
    k = abx("click", r_noop or "e0", env=env)
    check("upload: a later click on that page works (interception left off) (#8)",
          k.code == 0, f"exit={k.code} out={k.out.strip().splitlines()[-1:]}", "#8")

    # a transparent <input type=file> laid over a styled button: a person clicking the button hits the input
    for tag, name, upload_check, events_check in (
            ("up4", "Upload photo",
             "upload: opacity:0 input over a button, ref 'Upload photo': exit 0, `uploaded: resume.txt` (#8)",
             "upload: overlay (Upload photo): trusted click -> input -> change on the overlay input, with the file "
             "(#8)"),
            ("up5", "Photo overlay",
             "upload: opacity:0 input over a button, ref 'Photo overlay': exit 0, `uploaded: resume.txt` (#8)",
             "upload: overlay (Photo overlay): trusted click -> input -> change on the overlay input, with the file "
             "(#8)")):
        _, s = load(tag)
        u = abx("upload", ref(s.out, "button", name) or "e0", str(resume), env=env)
        got = wait_for(lambda: changes(tag, "overlay"))
        check(upload_check, u.code == 0 and "uploaded: resume.txt" in u.out,
              f"exit={u.code} line1={u.line1!r}", "#8 R1")
        ev = [(e["ty"], e["el"], e["tr"]) for e in events(tag)]
        check(events_check, ev == [("click", "overlay", True), ("input", "overlay", True),
                                   ("change", "overlay", True)]
              and bool(got) and [f["name"] for f in got[0]["files"]] == ["resume.txt"], f"events={ev}", "#8 R1")

    # a file input under another, transparent one is covered (V3-1); one in a transparent section is hidden (V3-2)
    _, s = load("up6")
    cov = abx("upload", ref(s.out, "button", "Target visible") or "e0", str(resume), env=env)
    check("upload: a file input under a transparent file input: exit 1 `not clickable (covered`, no `uploaded:` (#8)",
          cov.code == 1 and "not clickable (covered" in cov.out and "uploaded:" not in cov.out,
          f"exit={cov.code} line1={cov.line1!r}", "#8 V3-1")
    g = abx("upload", ref(s.out, "button", "Ghost section") or "e0", str(resume), env=env)
    check("upload: a file input inside an opacity:0 section: exit 1 `not clickable (hidden)`, as `click` refuses it "
          "(#8)",
          g.code == 1 and "not clickable (hidden)" in g.out, f"exit={g.code} line1={g.line1!r}",
          "#8 V3-2")
    time.sleep(1.2)
    check("upload: neither the covered input, its cover nor the hidden one received a file or a click (#8)",
          page_line("upload.html", "up6") is not None
          and not events("up6", ("target", "decoy", "ghost")), f"events={events('up6')}", "#8")

    # a dialog the page opens after the files land is still answered (Page stays enabled, #11)
    _, s = load("up7")
    a = abx("upload", ref(s.out, "button", "Receipt") or "e0", str(resume), env=env)
    check("upload: a change handler that alerts 300 ms later: exit 0, `uploaded:` and `dialog: alert \"Receipt "
          "received\"` (#8)",
          a.code == 0 and "uploaded: resume.txt" in a.out
          and 'dialog: alert "Receipt received"' in a.out, f"exit={a.code} out={a.out.strip().splitlines()}", "#8; #11")
    k = abx("snapshot", env=env)
    check("upload: the page answers after that upload (no dialog left open) (#8)",
          k.code == 0, f"exit={k.code} line1={k.line1!r}", "#8; #11")

    # a label (by its text ref) under a transparent file input that is not its own: covered, neither input gets a file
    _, s = load("up8")
    lab = abx("upload", ref(s.out, "StaticText", "Cover letter") or "e0", str(resume), env=env)
    check("upload: a label's text ref under a foreign transparent file input: exit 1 `not clickable (covered`, no "
          "`uploaded:` (#8 R1-2)",
          lab.code == 1 and "not clickable (covered" in lab.out and "uploaded:" not in lab.out,
          f"exit={lab.code} line1={lab.line1!r}", "#8 R1-2")
    time.sleep(1.2)
    check("upload: neither the label's own input nor the foreign one received a file or a click (#8 R1-2)",
          page_line("upload.html", "up8") is not None and not events("up8", ("own", "decoy2")),
          f"events={events('up8')}", "#8 R1-2")

    # #161: a same-origin iframe's file input is filled; a cross-site (out-of-process) iframe's, and a same-site frame's
    # inside it, are refused before any click (Page is not enabled on that session, so no chooser event would come)
    names = ("same frame file", "cross frame file", "nested frame file")

    def frame_refs():  # file inputs print their value: `- button "same frame file" = "No file chosen" [f1e4]`
        out = abx("snapshot", env=env).out
        found = {n: m.group(1) for n in names
                 if (m := re.search(rf'^\s*- button "{re.escape(n)}"(?: = ".*?")? \[(f\d+e\d+)\]', out, re.M))}
        return found if len(found) == len(names) else None

    o = abx("open", f"{BASE}/upframes.html?tag=upf", env=env)
    fr = wait_for(frame_refs, timeout=10) or {}
    u = abx("upload", fr.get("same frame file") or "e0", str(resume), env=env)
    got = wait_for(lambda: [e for e in events("upf-same", page="upframe.html") if e["ty"] == "change"])
    ev = [(e["ty"], e["tr"]) for e in events("upf-same", page="upframe.html")]
    check("upload: a file input in a same-origin iframe gets the file after a trusted click (#161)",
          o.code == 0 and u.code == 0 and "uploaded: resume.txt" in u.out
          and ev == [("click", True), ("input", True), ("change", True)] and bool(got)
          and got[0]["files"] == ["resume.txt"],
          f"refs={fr} exit={u.code} line1={u.line1!r} events={ev} changes={got}", "#161 UF1; #9")
    for name, check_name in (
            ("cross", "upload: a file input in a cross-site iframe is refused before any click, no file (#161)"),
            ("nested", "upload: a file input in a same-site frame inside a cross-site iframe is refused before any "
                       "click, no file (#161)")):
        r = abx("upload", fr.get(f"{name} frame file") or "e0", str(resume), env=env)
        time.sleep(1.2)
        pl = page_line("upframe.html", f"upf-{name}")
        check(check_name, r.code == 1 and "cross-site iframe" in r.line1 and pl is not None
              and not pl["x"]["clicks"] and not pl["up"],
              f"exit={r.code} line1={r.line1!r} frame clicks={pl and pl['x']['clicks']} events={pl and pl['up']}",
              "#161 UF2" if name == "cross" else "#161 R2-1")


def check_focus(launch_end):
    # 14 focus steal ----------------------------------------------------------------------------------------------------------
    # Steal = the test Chrome becomes frontmost during a command although it was not frontmost when the command started.
    # Every click that opens a new tab is reported separately (INFO): validate_probe.py showed Chrome itself activates
    # the app when a trusted click opens a target=_blank tab (evidence/02-tests-r1/probe-validate.txt) - a design
    # question, not abx's.
    def steal(c):
        pre = [fp_ for (t, fp_, cp_) in SAMPLES if t < c.t0][-1:]
        cpid = next((cp_ for (_, _, cp_) in SAMPLES if cp_), None)
        if not cpid or (pre and pre[0] == cpid):
            return None
        return any(c.t0 <= t <= c.t1 + 0.3 and fp_ == cpid for (t, fp_, _) in SAMPLES)
    newtabs = [c for c in CMDS if c.argv[:1] == ("click",) and "new tab:" in c.out]
    stolen = [" ".join(c.argv) for c in CMDS[1:]
              if c not in (*newtabs, WAIT_POPUP.get("cmd")) and c.t0 > launch_end + 1.0 and steal(c)]
    seen = sum(1 for _, fp_, _ in SAMPLES if fp_)
    check("focus: no focus steal during commands (lsappinfo)", seen > 10 and not stolen,
          f"samples={len(SAMPLES)} with a front pid={seen} stolen during={stolen[:5]}",
          "Integration: no focus steal (lsappinfo); DECISIONS no-focus-stealing")
    for c in newtabs:
        check("focus: new-tab (target=_blank) click activates Chrome?", True, f"{' '.join(c.argv)}: stole={steal(c)}",
              "B6/DECISIONS (measured)", gating=False)
    check("focus: tab the page opened during `wait` activates Chrome? (#34)", True,
          f"stole={steal(WAIT_POPUP['cmd']) if 'cmd' in WAIT_POPUP else 'n/a (check did not run)'}",
          "#34; DECISIONS Known gaps (measured)", gating=False)
    # Orchestrator decision (DESIGN v2.2): if an act brings Chrome to the front, abx re-activates the previous app before
    # returning. Gate, per new-tab click: by 1 s after it returns Chrome is no longer frontmost, and not because the
    # harness put the front back before the next command.
    cpid = next((cp_ for (_, _, cp_) in SAMPLES if cp_), None)
    for c in newtabs:
        after = [fp_ for (t, fp_, _) in SAMPLES if c.t1 + 0.7 <= t <= c.t1 + 1.0]
        by_harness = [h for h in HARNESS_RESTORES if c.t1 <= h <= c.t1 + 1.0]
        check("focus: frontmost app restored after new-tab click", any(after) and cpid not in after and not by_harness,
              f"{' '.join(c.argv)}: frontmost pids 0.7-1.0 s after: {after[:5]} chrome={cpid} "
              f"harness restores within 1 s: {len(by_harness)}", "DESIGN v2.2 focus restore")
    if not newtabs:
        check("focus: frontmost app restored after new-tab click", False, "n/a (no new-tab command)",
              "DESIGN v2.2 focus restore")


def run_checks():
    U = BASE + "/index.html?tag=it"
    pre_pid, pre_bid = chrome.frontmost()
    PRE_FRONT.update(pid=pre_pid, bundle=pre_bid)
    print(f"INFO frontmost before launch: pid={pre_pid} bundle={pre_bid}", flush=True)

    # 1 launch -------------------------------------------------------------------------------------------------
    r = abx("open", U)
    launched = r.code == 0 and r.line1 == "ok"
    check("launch: abx open launches Chrome and loads the probe page",
          launched and "url=" in r.out and "index.html" in r.out,
          f"exit={r.code} line1={r.line1!r} stderr_tail={r.err.strip()[-300:]!r}", "Chrome lifecycle; abx open")
    if not launched:
        reported = {name for _, name, *_ in RESULTS}
        for name in (n for n in ALL_CHECKS if n not in reported):
            check(name, False, "not run: abx did not start/launch", "")
        return 1
    launch_end = r.t1
    time.sleep(1.0)
    fp, fb = chrome.frontmost()
    cp = chrome_main_pid()
    check("launch: frontmost app restored after launch",
          cp is not None and fp != cp, f"front after launch pid={fp} bundle={fb}; test chrome={cp}",
          "Chrome lifecycle: re-activate recorded app")
    # Launch flicker (DECISIONS "No focus stealing": launch steals focus, abx gives it back). INFO: how long the test
    # Chrome was frontmost between `abx open` starting and 1 s after it returned (samples every ~0.1 s).
    flick = [t for (t, fp_, _) in SAMPLES if r.t0 <= t <= launch_end + 1.0 and cp and fp_ == cp]
    check("launch: flicker (test Chrome frontmost during launch)", True,
          f"{len(flick)} samples, {(flick[-1] - flick[0]) if flick else 0:.2f}s span" +
          (f", last {launch_end - flick[-1]:+.2f}s vs abx exit" if flick else ""), "DECISIONS launch flicker",
          gating=False)
    cmdline = subprocess.run(["ps", "-o", "command=", "-p", str(cp)], capture_output=True, text=True).stdout.strip() \
        if cp else ""
    flags = sorted(t for t in cmdline.split() if t.startswith("--"))
    want = sorted([f"--user-data-dir={PROFILE}", f"--remote-debugging-port={CDP_PORT}",
                   "--remote-debugging-address=127.0.0.1", "--no-first-run", "--no-default-browser-check"])
    check("launch: exact Chrome flags", flags == want, f"flags={flags}", "Chrome lifecycle: exact flags (A1, A6)")

    # 2 snapshot ---------------------------------------------------------------------------------------------------
    s = abx("snapshot")
    snap_lines = s.out.splitlines()
    need = {("button", "Click me"), ("textbox", "Name field"), ("link", "Open page two"), ("link", "Special offers"),
            ("textbox", "Email confirm"), ("button", "Covered button"), ("button", "Load more"),
            ("button", "Inner button"), ("button", "Far button")}
    missing = [n for n in need if not ref(s.out, *n)]
    p2url = link_url(s.out, "Open page two") or ""
    check("snapshot: header + refs + link urls", s.code == 0 and len(snap_lines) > 1 and snap_lines[0] == "ok"
          and snap_lines[1].startswith(U) and " · probe" in snap_lines[1] and not missing
          and p2url.startswith(BASE + "/page2.html"),
          f"exit={s.code} header={snap_lines[1] if len(snap_lines) > 1 else None!r} missing={missing} p2url={p2url!r}",
          "abx snapshot")
    check("snapshot: display:none honeypot not listed",
          s.code == 0 and "Hidden deal" not in s.out, "display:none link absent", "snapshot; D9")

    # 3 click ------------------------------------------------------------------------------------------------------
    r = abx("click", ref(s.out, "button", "Click me") or "e0")
    cl = wait_for(lambda: [c for c in clicks_in(r) if c["el"] == "btn" and c["hold"] is not None])
    c = cl[-1] if cl else {}
    check("click: >=10 mousemoves before the click",
          r.code == 0 and c.get("moves", 0) >= 10, f"exit={r.code} click={c}", "Integration; C2")
    check("click: mousedown buttons==1, mouseup buttons==0, hold>=30ms",
          c.get("buttons") == 1 and c.get("upButtons") == 0 and (c.get("hold") or 0) >= 30,
          f"buttons={c.get('buttons')} up={c.get('upButtons')} hold={c.get('hold')}ms", "abx click; C4")
    last = r.out.strip().splitlines()[-1] if r.out.strip() else ""
    check("click: act output ends with url=/title=",
          r.line1 == "ok" and "url=" in last and "title=" in last, f"last line={last!r}",
          "Commands: act ends with url=… title=…")
    check("click: offset from centre (C3)", True, f"dx={c.get('dx')} dy={c.get('dy')}", "C3", gating=False)

    # 4 type ---------------------------------------------------------------------------------------------------------
    text = "Hello World 42!"
    tb = ref(s.out, "textbox", "Name field") or "e0"
    r = abx("type", tb, text)
    pl = wait_for(lambda: (lambda l: l if l and l["fields"].get("typebox") == text else None)(page_line("index.html", "it")))
    ks = [k for k in keys_in(r) if k["el"] == "typebox"]
    chars = [k for k in ks if k["ty"] == "d" and len(k["key"]) == 1]
    check("type: value and keydowns == chars typed", r.code == 0 and pl is not None and len(chars) == len(text),
          f"exit={r.code} value={(page_line('index.html', 'it') or {}).get('fields', {}).get('typebox')!r} "
          f"char keydowns={len(chars)} want={len(text)}", "Integration: keydowns == chars typed; C5")
    check("type: key code/keyCode set", bool(chars) and all(k["code"] and k["kc"] > 0 for k in ks),
          f"bad={[k for k in ks if not (k['code'] and k['kc'] > 0)][:3]}", "Integration: code/keyCode")
    shifted = set('~!@#$%^&*()_+{}|:"<>?ABCDEFGHIJKLMNOPQRSTUVWXYZ')
    sh_ok = bool(chars) and all(k["sh"] == (k["key"] in shifted) for k in chars)
    n_shift = sum(1 for k in ks if k["ty"] == "d" and k["key"] == "Shift")
    want_shift = sum(1 for ch in text if ch in shifted)
    check("type: Shift around capitals and shifted symbols", sh_ok and n_shift == want_shift,
          f"shiftKey per char ok={sh_ok}; Shift keydowns={n_shift} want={want_shift}", "Integration: Shift around capitals")
    downs = {}
    dwell, flight = [], []
    prev_up = None
    for k in ks:
        if len(k["key"]) != 1:
            continue
        if k["ty"] == "d":
            downs[k["code"]] = k["t"]
            if prev_up is not None:
                flight.append(k["t"] - prev_up)
        elif k["code"] in downs:
            dwell.append(k["t"] - downs.pop(k["code"]))
            prev_up = k["t"]
    sd_d = statistics.pstdev(dwell) if len(dwell) > 2 else 0
    sd_f = statistics.pstdev(flight) if len(flight) > 2 else 0
    check("type: key timing sd > 5 ms (dwell, flight)",
          sd_d > 5 and sd_f > 5, f"dwell sd={sd_d:.1f} flight sd={sd_f:.1f} n={len(dwell)}/{len(flight)}",
          "abx type; C6 beh.key.uniform")
    tcl = [c for c in clicks_in(r) if c["el"] == "typebox"]
    pl = page_line("index.html", "it") or {"x": {"progFocus": -1}}
    check("type: field clicked before typing (no programmatic focus)",
          bool(tcl) and tcl[0]["moves"] >= 10 and pl["x"]["progFocus"] == 0,
          f"field clicks={len(tcl)} progFocus={pl['x']['progFocus']} log={pl['x'].get('progFocusLog')}",
          "abx type: click the field; C12")

    r = abx("type", tb, "Abc", "--clear")
    pl = wait_for(lambda: (lambda l: l if l and l["fields"].get("typebox") == "Abc" else None)(page_line("index.html", "it")))
    check("type --clear empties the field", r.code == 0 and pl is not None,
          f"exit={r.code} value={(page_line('index.html', 'it') or {}).get('fields', {}).get('typebox')!r}",
          "Integration: --clear empties the field")

    # issue #10: accents and CJK, one keyDown(text)+keyUp per char; the page must see plain trusted insertText
    na = "José Ñoño 東京"
    r = abx("type", tb, na, "--clear")
    pl = wait_for(lambda: (lambda l: l if l and l["fields"].get("typebox") == na else None)(page_line("index.html", "it")))
    ks = [k for k in keys_in(r) if k["el"] == "typebox" and k["ty"] == "d" and k["key"] != "Shift"]
    iev = [e for l in latest_per_page() for e in in_window(l["x"].get("inputEv", []), r)
           if e["el"] == "typebox" and e["it"] != "deleteContentBackward"]  # --clear's Backspace
    data = [e["data"] for e in iev if e["ty"] == "input"]
    ok_ev = (bool(iev) and all(e["tr"] for e in iev) and all(e["it"] == "insertText" for e in iev)
             and not any(e["ty"].startswith("composition") for e in iev))
    check("type: non-ASCII lands; one trusted keydown per char; insertText, no composition",
          r.code == 0 and pl is not None and [k["key"] for k in ks][-len(na):] == list(na)
          and data[-len(na):] == list(na) and ok_ev,
          f"exit={r.code} value={(page_line('index.html', 'it') or {}).get('fields', {}).get('typebox')!r} "
          f"keys={[(k['key'], k['code'], k['kc']) for k in ks][-len(na):]} input data={data[-len(na):]} "
          f"types={sorted({(e['ty'], e['it'], e['tr']) for e in iev})}", "Issue #10: non-ASCII typing")

    r = abx("press", "Enter")
    ent = wait_for(lambda: [k for k in keys_in(r) if k["ty"] == "d" and k["key"] == "Enter"])
    check("press Enter fields", r.code == 0 and bool(ent) and ent[0]["code"] == "Enter" and ent[0]["kc"] == 13,
          f"exit={r.code} enter={ent[:1]}", "abx press")

    # 5 honeypots ---------------------------------------------------------------------------------------------------
    r = abx("click", ref(s.out, "link", "Special offers") or "e0")
    time.sleep(1.2)
    pl = page_line("index.html", "it") or {"x": {"hp": {}}}
    check("honeypot: opacity-0 link refused",
          r.code == 1 and r.line1.startswith("error: not clickable") and "hidden" in r.line1
          and pl["x"]["hp"].get("link") == 0 and page_line("trap.html") is None,
          f"exit={r.code} line1={r.line1!r} hp={pl['x']['hp']}", "abx click guard; D9")
    r = abx("type", ref(s.out, "textbox", "Email confirm") or "e0", "x@y.z")
    time.sleep(1.2)
    pl = page_line("index.html", "it") or {"x": {"hp": {}}}
    check("honeypot: off-screen input refused",
          r.code == 1 and r.line1.startswith("error:") and pl["x"]["hp"].get("input") == 0
          and pl["x"]["hp"].get("inputKeys") == 0, f"exit={r.code} line1={r.line1!r} hp={pl['x']['hp']}",
          "abx click guard; D9")
    r = abx("click", ref(s.out, "button", "Covered button") or "e0")
    time.sleep(1.2)
    pl = page_line("index.html", "it") or {"x": {}}
    check("honeypot: covered button refused",
          r.code == 1 and r.line1.startswith("error: not clickable") and "covered by" in r.line1
          and pl["x"].get("covered") == 0, f"exit={r.code} line1={r.line1!r} covered={pl['x'].get('covered')}",
          "abx click guard: covered by <tag>; D9")

    # issue #66: a StaticText ref is a text node; the hit test returns its parent element
    r = abx("click", ref(s.out, "StaticText", "I agree to terms") or "e0")
    pl = wait_for(lambda: (lambda l: l if l and l["fields"].get("agree") == "checked" else None)(page_line("index.html", "it")))
    cl = [c for c in clicks_in(r) if c["el"] == "agreelbl"]
    check("StaticText: clicking a label's text clicks it (checkbox toggled)",
          r.code == 0 and bool(cl) and pl is not None,
          f"exit={r.code} line1={r.line1!r} clicks={cl[-1:]} "
          f"agree={(page_line('index.html', 'it') or {}).get('fields', {}).get('agree')!r}", "Issue #66")
    r = abx("click", ref(s.out, "StaticText", "Covered text") or "e0")
    time.sleep(1.2)
    cl = [c for c in clicks_in(r) if c["el"] in ("covtext", "covtextwrap", "textoverlay")]
    check("honeypot: covered StaticText refused",
          r.code == 1 and r.line1.startswith("error: not clickable") and "covered by" in r.line1
          and not cl, f"exit={r.code} line1={r.line1!r} clicks={cl}", "Issue #66; abx click guard D9")
    r = abx("click", ref(s.out, "StaticText", "Free gift") or "e0")
    time.sleep(1.2)
    cl = [c for c in clicks_in(r) if c["el"] == "hptext"]
    check("honeypot: opacity-0 StaticText refused",
          r.code == 1 and r.line1.startswith("error: not clickable") and "hidden" in r.line1
          and not cl, f"exit={r.code} line1={r.line1!r} clicks={cl}", "Issue #66; abx click guard D9")
    r = abx("click", ref(s.out, "StaticText", "Shadow root text") or "e0")
    cl = wait_for(lambda: [c for c in clicks_in(r) if c["el"] == "shadowtext"])
    check("StaticText: clicking text directly under a shadow root clicks it",
          r.code == 0 and bool(cl), f"exit={r.code} line1={r.line1!r} clicks={cl[-1:]}",
          "Issue #66 (verify r1 V1-1)")
    r = abx("type", ref(s.out, "StaticText", "I agree to terms") or "e0", "hi")
    time.sleep(1.2)
    cl, ks = [c for c in clicks_in(r) if c["el"] == "agreelbl"], keys_in(r)
    check("StaticText: type on a text ref is refused (not an element), no click or keys",
          r.code == 1 and r.line1 == "error: not clickable (not an element)" and not cl and not ks,
          f"exit={r.code} line1={r.line1!r} clicks={cl} keys={ks[:3]}", "Issue #66 (review2 R2-B1)")

    # issue #164: type refuses a control that takes no text before any click; after a click that leaves focus on
    # <body> or a custom button it sends no key. The page must see no click on the refused ones and no key at all.
    refused = [("type: on a button refused before any click (`cannot type into <ref> (button)`), no click, no key "
                "(#164)", "button", "Click me", "button"),
               ("type: into a disabled field refused, no click, no key reaches the page (#164)",
                "textbox", "Disabled field", "disabled input"),
               ("type: into a read-only field refused, no click, no key, value unchanged (#164)",
                "textbox", "Readonly field", "read-only input")]
    for check_name, role, name, why in refused:
        rf = ref(s.out, role, name)
        r = abx("type", rf or "e0", "hello ")
        time.sleep(1.2)
        cl, ks = clicks_in(r), keys_in(r)
        ro = (page_line("index.html", "it") or {"fields": {}})["fields"].get("rofield")
        check(check_name, bool(rf) and r.code == 1 and r.line1 == f"error: cannot type into {rf} ({why})"
              and not cl and not ks and ro == "fixed",
              f"ref={rf} exit={r.code} line1={r.line1!r} clicks={cl} keys={ks[:3]} rofield={ro!r}", "Issue #164")
    ro_line = next((ln.strip() for ln in s.out.splitlines() if '"Readonly field"' in ln), None)
    check("snapshot: a read-only field is marked (readonly) (#164)",
          bool(ro_line) and ro_line.startswith('- textbox "Readonly field" = "fixed" (readonly'),
          f"line={ro_line!r}", "Issue #164")
    for check_name, name, el, where in (
            ("type: a ref whose click leaves focus on <body> is clicked once, then `nothing typed`, no key (#164)",
             "Span button", "spanbtn", "body"),
            ("type: a focusable role=button div is clicked once, then `nothing typed (focus is on button)`, no key "
             "(#164)", "Div button", "divbtn", "button")):
        rf = ref(s.out, "button", name)
        r = abx("type", rf or "e0", "hello ")
        time.sleep(1.2)
        cl, ks = [c for c in clicks_in(r) if c["el"] == el], keys_in(r)
        check(check_name, bool(rf) and r.code == 1 and len(cl) == 1 and not ks
              and r.line1 == f"error: nothing typed (focus is on {where})",
              f"ref={rf} exit={r.code} line1={r.line1!r} clicks={cl} keys={ks[:3]}", "Issue #164")
    for check_name, name, field in (
            ("type: an icon that focuses its field 100 ms after the click: every key lands in that field, exit 0 "
             "(#164 V1)", "Late icon", "latefield"),
            ("type: a focusable icon that focuses its field 100 ms after the click: every key lands in that field "
             "(#164 V1)", "Late tab icon", "latefield2")):
        r = abx("type", ref(s.out, "button", name) or "e0", "late")
        typed = wait_for(lambda: (page_line("index.html", "it") or {"fields": {}})["fields"].get(field) == "late")
        ks = keys_in(r)
        check(check_name, r.code == 0 and typed and bool(ks) and all(k["el"] == field for k in ks),
              f"exit={r.code} line1={r.line1!r} {field}="
              f"{(page_line('index.html', 'it') or {'fields': {}})['fields'].get(field)!r} "
              f"keys={[(k['ty'], k['key'], k['el']) for k in ks][:10]}", "Issue #164 V1")
    r = abx("type", ref(s.out, "combobox", "Fruit picker") or "e0", "b")
    picked = wait_for(lambda: (page_line("index.html", "it") or {"fields": {}})["fields"].get("fruitpick") == "Banana")
    cl, ks = [c for c in clicks_in(r) if c["el"] == "fruitbtn"], keys_in(r)
    check("type: a <button role=combobox> (custom select) is clicked once and its type-ahead gets the keys, exit 0 "
          "(#164 RV1)",
          r.code == 0 and picked and len(cl) == 1 and bool(ks)
          and all(k["el"] == "fruitbtn" for k in ks),
          f"exit={r.code} line1={r.line1!r} fruitpick="
          f"{(page_line('index.html', 'it') or {'fields': {}})['fields'].get('fruitpick')!r} clicks={len(cl)} "
          f"keys={[(k['ty'], k['key'], k['el']) for k in ks][:10]}", "Issue #164 RV1")

    # 6 scrolling ---------------------------------------------------------------------------------------------------
    r = abx("click", ref(s.out, "button", "Inner button") or "e0")
    cl = wait_for(lambda: [c for c in clicks_in(r) if c["el"] == "innerbtn"])
    time.sleep(1.2)
    pl = page_line("index.html", "it") or {"x": {}}
    check("scroll container: inner button clicked via wheel",
          r.code == 0 and bool(cl) and (pl.get("sdivTop") or 0) > 0 and pl["x"].get("wheels", 0) > 0
          and pl["x"].get("scrollNoWheel") == 0,
          f"exit={r.code} line1={r.line1!r} clicks={cl[-1:] if cl else None} sdivTop={pl.get('sdivTop')} "
          f"wheels={pl['x'].get('wheels')} scrollNoWheel={pl['x'].get('scrollNoWheel')}",
          "Integration: target inside a scrollable div; C7/C11")
    r = abx("click", ref(s.out, "button", "Far button") or "e0")
    cl = wait_for(lambda: [c for c in clicks_in(r) if c["el"] == "farbtn"])
    time.sleep(1.2)
    pl = page_line("index.html", "it") or {"x": {}}
    check("far target: page wheel-scrolled then clicked",
          r.code == 0 and bool(cl) and (pl.get("scrollY") or 0) > 0 and pl["x"].get("scrollNoWheel") == 0,
          f"exit={r.code} line1={r.line1!r} scrollY={pl.get('scrollY')} noWheel={pl['x'].get('scrollNoWheel')} "
          f"log={pl['x'].get('noWheelLog')}", "abx click: wheel toward target; C7/C11")
    y0 = pl.get("scrollY") or 0
    w0 = pl["x"].get("wheels", 0)
    r = abx("scroll", "up", "400")
    time.sleep(1.5)
    pl = page_line("index.html", "it") or {"x": {}}
    dy = y0 - (pl.get("scrollY") or 0)
    check("scroll command: wheel steps", r.code == 0 and 200 <= dy <= 600 and pl["x"].get("wheels", 0) > w0
          and pl["x"].get("scrollNoWheel") == 0,
          f"exit={r.code} scrolled up {dy}px wheels {w0}->{pl['x'].get('wheels')}", "abx scroll; C7")

    # 7 delayed render ------------------------------------------------------------------------------------------------
    r = abx("click", ref(s.out, "button", "Load more") or "e0")
    w = abx("wait", "--text", "Delayed content ready", "--timeout", "10")
    s2 = abx("snapshot")
    check("delayed render: wait --text",
          r.code == 0 and w.code == 0 and w.secs < 12 and ref(s2.out, "button", "Delayed button"),
          f"click exit={r.code} wait exit={w.code} {w.secs:.1f}s; Delayed button in snapshot="
          f"{bool(ref(s2.out, 'button', 'Delayed button'))}", "abx wait --text; settle")
    w = abx("wait", "--text", "this text never appears 7Q", "--timeout", "2")
    check("delayed render: wait --text timeout -> exit 1", w.code == 1 and w.line1.startswith("error") and w.secs < 8,
          f"exit={w.code} line1={w.line1!r} {w.secs:.1f}s", "abx wait timeout")

    # 8 new tab ---------------------------------------------------------------------------------------------------------
    r = abx("click", ref(s.out, "link", "Open page two") or "e0")
    check("new tab: target=_blank rel=noopener adopted", r.code == 0 and f"new tab: {BASE}/page2.html" in r.out,
          f"exit={r.code} out={r.out.strip()[-200:]!r}", "Chrome lifecycle: new tabs; Integration")
    s3 = abx("snapshot")
    hdr = s3.out.splitlines()[1] if len(s3.out.splitlines()) > 1 else ""
    p2ref = ref(s3.out, "button", "Page two button")
    r = abx("click", p2ref or "e0")
    cl = wait_for(lambda: [c for c in clicks_in(r) if c["el"] == "p2btn" and c["page"].endswith("page2.html")])
    c = cl[-1] if cl else {}
    check("new tab: act on adopted tab",
          s3.code == 0 and hdr.startswith(BASE + "/page2.html") and r.code == 0 and c.get("buttons") == 1
          and c.get("moves", 0) >= 10 and c.get("vis") == "visible" and c.get("focus") is True,
          f"snapshot header={hdr!r} click exit={r.code} probe={c}", "new tab adoption; B5")

    # 9 stale ref ---------------------------------------------------------------------------------------------------------
    o = abx("open", BASE + "/index.html?tag=stale")
    r = abx("click", p2ref or "e0")
    check("stale ref refused after navigation",
          o.code == 0 and r.code == 1 and r.line1 == "error: stale ref, run snapshot",
          f"open exit={o.code}; click exit={r.code} line1={r.line1!r}", "Commands: stale ref")

    r = abx("back")
    check("back", r.code == 0 and r.line1 == "ok" and "page2.html" in r.out,
          f"exit={r.code} out={r.out.strip()[-160:]!r}", "abx back")

    # 9b navigation headers (B8): a same-tab link click, then compare open vs clicks --------------------------------
    s5 = abx("snapshot")
    r = abx("click", ref(s5.out, "link", "Probe home") or "e0")
    wait_for(lambda: doc_request("/index.html?tag=p2link"))
    nav_headers_checks()
    abx("back")  # back to page2.html, the adopted tab's first page, as 9a expects

    # 9a back with no previous page in the adopted tab: closes it, continues in its opener (#106) ------------------------
    r = abx("back")
    left = [t.get("url", "") for t in json.loads(DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/list",
                                                             timeout=5).read()) if t.get("type") == "page"]
    last = r.out.strip().splitlines()[-1] if r.out.strip() else ""
    check("back: no previous page in an adopted tab closes it, url= is its opener (#106)",
          r.code == 0 and f"closed tab: {BASE}/page2.html" in r.out and last.startswith(f"url={U}")
          and not any("page2.html" in u for u in left),
          f"exit={r.code} out={r.out.strip()[-200:]!r} pages left={left}", "#106 back closes an adopted tab")
    s9 = abx("snapshot")
    hdr9 = s9.out.splitlines()[1] if len(s9.out.splitlines()) > 1 else ""
    r = abx("click", ref(s9.out, "button", "Click me") or "e0")
    cl = wait_for(lambda: [c for c in clicks_in(r) if c["el"] == "btn" and c["page"].endswith("index.html")])
    c = cl[-1] if cl else {}
    check("back: click in the opener after the close lands visible and focused (#106)",
          s9.code == 0 and hdr9.startswith(U) and r.code == 0 and c.get("buttons") == 1
          and c.get("moves", 0) >= 10 and c.get("vis") == "visible" and c.get("focus") is True,
          f"snapshot header={hdr9!r} click exit={r.code} probe={c}", "#106; B5")

    # 10 settle ------------------------------------------------------------------------------------------------------------
    o = abx("open", BASE + "/slow.html?tag=slow")
    s4 = abx("snapshot")
    check("settle: progressive page complete before snapshot",
          o.code == 0 and s4.code == 0 and ref(s4.out, "button", "Slow ready") is not None
          and "Row 10 of tee times loading" in s4.out,
          f"open exit={o.code} {o.secs:.1f}s; Slow ready in snapshot={ref(s4.out, 'button', 'Slow ready')}",
          "Settle (innerText stable x2, readyState complete)")
    t = abx("text")
    check("text", t.code == 0 and t.line1 == "ok" and "Slow ready" in t.out, f"exit={t.code}", "abx text")
    shot = RUN / "shot.png"
    t = abx("screenshot", str(shot))
    okpng = shot.exists() and shot.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    check("screenshot", t.code == 0 and okpng and str(shot) in t.out, f"exit={t.code} png={okpng}", "abx screenshot")
    u = abx("click")
    check("usage error exit 2", u.code == 2, f"exit={u.code}", "Exit codes: 2 usage")

    # 10a modal dialog / inert (issue #42): hit-testing still finds the link under a showModal() ::backdrop ------------
    def url_now():  # the snapshot header carries the tab's current URL (a refused click prints no url= line)
        h = abx("snapshot").out.splitlines()
        return h[1].split(" · ")[0] if len(h) > 1 else "?"
    o = abx("open", BASE + "/showmodal.html")
    s5 = abx("snapshot")  # before the dialog opens: the AX tree hides everything outside an open modal
    op = abx("click", ref(s5.out, "button", "Open dialog") or "e0")
    s6 = abx("snapshot")
    r = abx("click", ref(s5.out, "link", "Behind link") or "e0")
    u = url_now()
    check("click: refused behind a showModal() dialog, nothing clicked (#42)",
          o.code == 0 and op.code == 0 and r.code == 1
          and r.line1 == 'error: not clickable (covered by dialog "Cookie choices")' and u.endswith("/showmodal.html"),
          f"open dialog exit={op.code}; exit={r.code} line1={r.line1!r} url after={u!r}",
          "abx click guard: modal dialog; #42")
    r = abx("click", ref(s6.out, "button", "Inside button") or "e0")
    check("click: button inside the showModal() dialog still clicked (#42)", r.code == 0 and "#inside" in r.out,
          f"exit={r.code} line1={r.line1!r} out={r.out.strip()[-160:]!r}", "abx click guard: modal dialog; #42")
    abx("snapshot")  # URL gained #inside: refs (backend ids) stay valid, but the stale-ref check needs a new snapshot
    c = abx("click", ref(s6.out, "button", "Close") or "e0")
    r = abx("click", ref(s5.out, "link", "Side link") or "e0")
    u = url_now()
    check("click: element in an inert subtree refused, nothing clicked (#42)",
          c.code == 0 and r.code == 1 and r.line1 == "error: not clickable (inert)"
          and u.endswith("/showmodal.html#inside"), f"close exit={c.code}; exit={r.code} line1={r.line1!r} url after={u!r}",
          "abx click guard: inert; #42")
    o = abx("open", BASE + "/stackedmodal.html")  # sibling modals: the top one must stay usable, the lower one blocked
    op1 = abx("click", ref(abx("snapshot").out, "button", "Open settings") or "e0")
    sa = abx("snapshot")
    op2 = abx("click", ref(sa.out, "button", "Open confirm") or "e0")
    r = abx("click", ref(abx("snapshot").out, "button", "Confirm button") or "e0")
    check("click: button in the topmost of two stacked modal dialogs still clicked (#42)",
          o.code == 0 and op1.code == 0 and op2.code == 0 and r.code == 0 and "#b" in r.out,
          f"open exits={op1.code},{op2.code}; exit={r.code} line1={r.line1!r} out={r.out.strip()[-160:]!r}",
          "abx click guard: stacked modals; #42 r1 V1")
    abx("snapshot")  # URL gained #b: the stale-ref check needs a new snapshot
    r = abx("click", ref(sa.out, "button", "Settings button") or "e0")
    u = url_now()
    check("click: button in the modal dialog under the topmost one refused, nothing clicked (#42)",
          r.code == 1 and r.line1 == 'error: not clickable (covered by dialog "Confirm")'
          and u.endswith("/stackedmodal.html#b"), f"exit={r.code} line1={r.line1!r} url after={u!r}",
          "abx click guard: stacked modals; #42 r1 V1")

    # 10a2 snapshot values and states (#105): what `type` left in a field, whether a box is ticked -----------------------
    o = abx("open", BASE + "/fields.html")
    s7 = abx("snapshot")
    want7 = ['- textbox "Date" = "12/07/2026" [', '- checkbox "Twilight" (checked) [', '- checkbox "Early bird" [',
             '- checkbox "Some options" (mixed) [', '- combobox "Course" = "South" [', '- button "Menu" (expanded) [',
             '- button "Book now" (disabled) [', '- textbox "Focus box" = "typed" (focused) [']
    miss7 = [w for w in want7 if w not in s7.out]
    check("snapshot: field values and states shown (value, checked, mixed, expanded, disabled, focused), password "
          "masked (#105)",
          o.code == 0 and s7.code == 0 and not miss7 and "hunter2" not in s7.out,
          f"open exit={o.code} snapshot exit={s7.code} missing={miss7} password leaked={'hunter2' in s7.out}",
          "abx snapshot: values and states; #105")
    t = abx("type", ref(s7.out, "textbox", "Empty box") or "e0", "hello")
    c = abx("click", ref(s7.out, "checkbox", "Early bird") or "e0")
    s8 = abx("snapshot")
    want8 = ['- textbox "Empty box" = "hello" [', '- checkbox "Early bird" (checked']
    miss8 = [w for w in want8 if w not in s8.out]
    check("snapshot: after type and click, the next snapshot shows the typed value and the ticked checkbox (#105)",
          t.code == 0 and c.code == 0 and s8.code == 0 and not miss8,
          f"type exit={t.code} click exit={c.code} snapshot exit={s8.code} missing={miss8} "
          f"lines={[l.strip() for l in s8.out.splitlines() if 'Empty box' in l or 'Early bird' in l]}",
          "abx snapshot: verify step after type/click; #105")

    # 10a3 settle with a carousel (#1): rotating text alone must not hold settle until its timeout (20 s open, 10 s act)
    o = abx("open", BASE + "/carousel.html?tag=car")
    s5 = abx("snapshot")
    r = abx("click", ref(s5.out, "button", "Carousel button") or "e0")
    check("settle: carousel page (text rotating forever) settles fast on open and click",
          o.code == 0 and r.code == 0 and o.secs < 4 and r.secs < 6
          and not any("settle: timeout" in c.out for c in (o, r)),
          f"open exit={o.code} {o.secs:.1f}s; click exit={r.code} {r.secs:.1f}s; "
          f"timeouts={[c.argv[0] for c in (o, r) if 'settle: timeout' in c.out]}", "Settle; issue #1")
    check("settle: carousel open prints the `settle: cycling` line (#1)",
          o.code == 0 and "settle: cycling text" in o.out, f"open out={o.out.strip()[-200:]!r}",
          "Settle: main's rule OR seen before; issue #1 loop 3")
    t = abx("open", BASE + "/ticker.html?tag=tick")
    check("settle: same-length tenths ticker opens in < 4 s with no `settle:` line (#1, V3-1)",
          t.code == 0 and t.secs < 4 and "settle:" not in t.out,
          f"exit={t.code} {t.secs:.1f}s out={t.out.strip()[-200:]!r}", "Settle: main's rule kept; issue #1 V3-1")

    # 10a4 open dialog listed first (issue #3): long page, aria-modal dialog last in the DOM, small cap ---------------------
    o = abx("open", BASE + "/dialog.html?tag=dialog")
    d = abx("snapshot", "--max", "2000")
    dl = d.out.splitlines()
    first = REF.match(dl[2]) if len(dl) > 2 else None
    check("snapshot: open dialog listed first, survives --max 2000",
          o.code == 0 and d.code == 0 and first is not None and first.group(1) == "dialog"
          and ref(d.out, "button", "Close modal") is not None and "rest of the page is behind" in d.out
          and "truncated" in dl[-1] and "Closed dialog button" not in d.out,
          f"open exit={o.code} snapshot exit={d.code} line2={dl[2] if len(dl) > 2 else None!r} "
          f"close={ref(d.out, 'button', 'Close modal')} last={dl[-1] if dl else None!r}", "issue #3")

    o = abx("open", BASE + "/drawermodal.html?tag=drawermodal")
    for cap in ("12000", "4000"):
        d = abx("snapshot", "--max", cap)
        dl = d.out.splitlines()
        note = next((i for i, ln in enumerate(dl) if "rest of the page is behind" in ln), -1)
        drawer = next((i for i, ln in enumerate(dl) if '"Menu drawer"' in ln), -1)
        books = sum('button "Book row' in ln for ln in dl)
        check("snapshot: off-screen aria-modal drawer stays in the page; the open modal is listed first (#3, #40)",
              o.code == 0 and d.code == 0 and len(dl) > 2 and '- dialog "Sign up for offers"' in dl[2]
              and ref(d.out, "button", "Close modal") is not None and 2 < note < 6 and drawer > note,
              f"--max {cap} open exit={o.code} snapshot exit={d.code} line2={dl[2] if len(dl) > 2 else None!r} note at={note} "
              f"drawer at={drawer} book rows={books} last={dl[-1] if dl else None!r}", "issue #3, #40")

    o = abx("open", BASE + "/headlessmodal.html?tag=headlessmodal")
    d = abx("snapshot", "--max", "2000")
    dl = d.out.splitlines()
    note = next((i for i, ln in enumerate(dl) if "rest of the page is behind" in ln), -1)
    drawer = next((i for i, ln in enumerate(dl) if '"Menu drawer"' in ln), -1)
    check("snapshot: Headless-shaped (zero-area wrapper) closed drawer stays in the page; open modal listed first (#3 "
          "V5-1)",
          o.code == 0 and d.code == 0 and len(dl) > 2 and '- dialog "Sign up for offers"' in dl[2]
          and ref(d.out, "button", "Close modal") is not None and 2 < note < 6 and drawer > note,
          f"open exit={o.code} snapshot exit={d.code} line2={dl[2] if len(dl) > 2 else None!r} note at={note} "
          f"drawer at={drawer} last={dl[-1] if dl else None!r}", "issue #3 V4-1, V5-1")

    # 10a5 native <select> (#6) ------------------------------------------------------------------------------------------
    o = abx("open", BASE + "/select.html?tag=sel")
    s5 = abx("snapshot")
    cref = ref(s5.out, "combobox", "Country") or "e0"
    r = abx("select", cref, "France")
    pl = wait_for(lambda: (lambda l: l if l and l["fields"].get("country") == "fr" else None)(page_line("select.html", "sel")))
    pl = pl or page_line("select.html", "sel") or {"fields": {}, "x": {}}
    ch = [c for c in pl["x"].get("changes", []) if c["el"] == "country"]
    ks = [k for k in keys_in(r) if k["ty"] == "d"]
    cl = [c for c in clicks_in(r) if c["el"] == "country"]
    check("select: option chosen by trusted keys, trusted input+change",
          o.code == 0 and r.code == 0 and 'selected: "France"' in r.out
          and pl["fields"].get("country") == "fr" and [c["ty"] for c in ch] == ["input", "change"]
          and all(c["trusted"] for c in ch) and bool(ks) and all(k["el"] == "country" for k in ks)
          and bool(cl) and all(c["moves"] >= 10 for c in cl) and pl["x"].get("progFocus") == 0,
          f"exit={r.code} out={r.out.strip()[:160]!r} value={pl['fields'].get('country')!r} changes={ch} "
          f"keys={[k['key'] for k in ks]} clicks={len(cl)} progFocus={pl['x'].get('progFocus')}", "#6; C1, C12")
    s5 = abx("snapshot")
    r = abx("select", ref(s5.out, "combobox", "Country") or "e0", "United States")
    pl = wait_for(lambda: (lambda l: l if l and l["fields"].get("country") == "us" else None)(page_line("select.html", "sel")))
    pl = pl or page_line("select.html", "sel") or {"fields": {}, "x": {}}
    ks = [k["key"] for k in keys_in(r) if k["ty"] == "d" and k["key"] != "Shift"]
    check("select: multi-word option via type-ahead",
          r.code == 0 and pl["fields"].get("country") == "us" and "".join(ks).startswith("U"),
          f"exit={r.code} value={pl['fields'].get('country')!r} keys={''.join(ks)!r}", "#6 type-ahead")
    n0 = len(pl["x"].get("changes", []))
    r = abx("select", ref(s5.out, "combobox", "Size") or "e0", "Huge")
    time.sleep(1.0)
    pl = page_line("select.html", "sel") or {"fields": {}, "x": {}}
    check("select: unknown option refused, nothing changed",
          r.code == 1 and r.line1.startswith("error:") and "Huge" in r.line1 and "Medium" in r.line1
          and len(pl["x"].get("changes", [])) == n0 and pl["fields"].get("size") == "Small",
          f"exit={r.code} line1={r.line1!r} changes {n0}->{len(pl['x'].get('changes', []))}", "#6")
    # 10a screenshot in CSS px; a point read off it is a point for `click x,y` (#73, TELLS C14) -------------------------
    o = abx("open", BASE + "/shot.html?tag=shot")
    shot2 = RUN / "shot-c14.png"
    t = abx("screenshot", str(shot2))
    pl = wait_for(lambda: page_line("shot.html", "shot"))
    inner = pl["inner"] if pl else None
    size = png_size(shot2) if t.code == 0 and shot2.exists() else None
    check("screenshot: PNG size == innerWidth x innerHeight (CSS px, C14)",
          bool(size and inner) and abs(size[0] - inner[0]) <= 1 and abs(size[1] - inner[1]) <= 1,
          f"open exit={o.code} screenshot exit={t.code} png={size} inner={inner}", "abx screenshot clip scale; C14")
    # With PNG px == CSS px (checked above), a point in the screenshot is the same point on the page, so the click
    # goes to the button's centre as shot.html fixes it (left 300, top 180, 160x60). This does not catch a clip-origin
    # shift that keeps the size right.
    pt = (380, 210) if size else None
    r = abx("click", f"{pt[0]},{pt[1]}") if pt else None
    cl = wait_for(lambda: [c for c in clicks_in(r) if c["el"] == "shottarget"]) if r else []
    c = cl[-1] if cl else {}
    check("click x,y: point read off the screenshot lands on that button (C14)",
          bool(r) and r.code == 0 and c.get("clicked") == "shottarget" and c.get("buttons") == 1
          and abs(c.get("x", -99) - pt[0]) <= 2 and abs(c.get("y", -99) - pt[1]) <= 2,
          f"point={pt} click exit={r.code if r else None} "
          f"line1={r.line1 if r else None!r} probe={ {k: c.get(k) for k in ('el', 'clicked', 'x', 'y', 'buttons')} }",
          "abx click x,y from a screenshot; C14")

    # 10b probe controls (A11, B3) ----------------------------------------------------------------------------------------
    check_probe_controls()
    # 10c per-window caps (#12) ---------------------------------------------------------------------------------------
    check_caps()
    # 10d hover menus (#7) --------------------------------------------------------------------------------------------
    o = abx("open", BASE + "/hover.html?tag=hover")
    h0 = abx("snapshot")
    check("hover: menu items absent before hover", o.code == 0 and h0.code == 0 and ref(h0.out, "button", "Products")
          and not any(n in h0.out for n in ("Laptops", "Settings")), f"open exit={o.code} snapshot exit={h0.code}",
          "#7 fixture: display:none menus")
    r = abx("hover", ref(h0.out, "button", "Products") or "e0")
    h1 = abx("snapshot")
    check("hover: no press, CSS :hover menu listed after hover",
          r.code == 0 and r.line1 == "ok" and not clicks_in(r) and ref(h1.out, "menuitem", "Laptops"),
          f"hover exit={r.code} line1={r.line1!r} presses={clicks_in(r)} Laptops={ref(h1.out, 'menuitem', 'Laptops')}",
          "#7 abx hover")
    r = abx("click", ref(h1.out, "menuitem", "Laptops") or "e0")
    cl = wait_for(lambda: [c for c in clicks_in(r) if c["el"] == "css-laptops" and c["clicked"] == "css-laptops"])
    c = cl[-1] if cl else {}
    check("hover: click on CSS menu item lands", r.code == 0 and c.get("moves", 0) >= 10 and c.get("buttons") == 1,
          f"click exit={r.code} line1={r.line1!r} probe={c}", "#7 proof: click on a hover-menu item")
    r = abx("hover", ref(h1.out, "button", "Account") or "e0")
    h2 = abx("snapshot")
    r2 = abx("click", ref(h2.out, "menuitem", "Sign out") or "e0")
    cl = wait_for(lambda: [c for c in clicks_in(r2) if c["el"] == "js-signout" and c["clicked"] == "js-signout"])
    t = abx("text")
    check("hover: JS mouseenter menu listed after hover and item click lands",
          r.code == 0 and not clicks_in(r) and ref(h2.out, "menuitem", "Sign out") and r2.code == 0
          and bool(cl) and "chosen: js-signout" in t.out,
          f"hover exit={r.code} click exit={r2.code} line1={r2.line1!r} probe={cl[-1:] if cl else None} "
          f"chosen={'chosen: js-signout' in t.out}", "#7 proof: JS menu")
    # issue #11: a JS dialog opened by an action is closed by abx (dismiss unless --dialog accept), reported with its text
    o = abx("open", BASE + "/jsdialog.html?tag=dlg")
    sd = abx("snapshot")
    opened = []

    def dlg(button, want, *flags):
        r = abx("click", ref(sd.out, "button", button) or "e0", *flags)
        pl = wait_for(lambda: (lambda l: l if l and l["fields"].get("result") == want else None)(
            page_line("jsdialog.html", "dlg")))
        if pl:
            opened.append(int(pl["fields"].get("openms") or 0))
        return r, pl, f"exit={r.code} {r.secs:.1f}s out={r.out.strip()[:160]!r} result=" \
                      f"{(page_line('jsdialog.html', 'dlg') or {}).get('fields', {}).get('result')!r}"

    r, pl, d = dlg("Alert", "alert closed")
    check("dialog: alert closed and reported",
          o.code == 0 and r.code == 0 and r.line1 == "ok" and pl is not None and r.secs < 12
          and 'dialog: alert "Alert from the probe" -> dismissed' in r.out, d, "Issue #11")
    r, pl, d = dlg("Confirm", "confirm false")
    check("dialog: confirm dismissed by default, text reported", r.code == 0 and pl is not None and r.secs < 12
          and 'dialog: confirm "Delete the probe item?" -> dismissed' in r.out and "--dialog accept" in r.out, d,
          "Issue #11: default dismiss")
    r, pl, d = dlg("Confirm", "confirm true", "--dialog", "accept")
    check("dialog: confirm --dialog accept", r.code == 0 and pl is not None and r.secs < 12
          and 'dialog: confirm "Delete the probe item?" -> accepted' in r.out, d, "Issue #11: --dialog accept")
    r, pl, d = dlg("Prompt", 'prompt "probe default"', "--dialog", "accept")
    check("dialog: prompt --dialog accept returns its default text", r.code == 0 and pl is not None and r.secs < 12
          and 'dialog: prompt "Your name?" -> accepted' in r.out, d, "Issue #11: prompt accept = OK")
    check("dialog: open for a human-like time (page-measured >= 500 ms)",
          len(opened) == 4 and min(opened) >= 500, f"open ms per dialog={opened}",
          "Issue #11: no superhuman dialog answer")

    # 10e covered-click errors name the cover and its close ref (#2) -------------------------------------------------
    def covered(page_name, link_name, label, el_link, el_close, names):
        """Click `link_name` under a cover: the error names `label` and a close ref; that ref closes it; then the link
        is clicked. Reports the three steps under `names`, in that order."""
        o = abx("open", BASE + f"/{page_name}?tag=cover")
        s = abx("snapshot")
        link = ref(s.out, "link", link_name)
        r = abx("click", link or "e0")
        m = re.search(re.escape(f"covered by {label} (close: ") + r"(e\d+)\)", r.line1)
        time.sleep(1.2)
        hits = [c for l in latest_per_page() if l["page"].endswith(page_name) for c in l["x"]["clicks"]
                if c["el"] == el_link]
        check(names[0], o.code == 0 and s.code == 0 and bool(link) and r.code == 1 and bool(m) and not hits,
              f"open exit={o.code} link={link} click exit={r.code} line1={r.line1!r} link mousedowns={len(hits)}",
              "issue #2: covered by <role> \"<name>\" (close: eN)")
        c = abx("click", m.group(1) if m else "e0")
        s2 = abx("snapshot")
        name = label.split('"')[1]
        check(names[1], c.code == 0 and s2.code == 0 and name not in s2.out
              and bool(wait_for(lambda: [x for x in clicks_in(c) if x["el"] == el_close])),
              f"close exit={c.code} line1={c.line1!r}; {name!r} still in snapshot={name in s2.out}",
              "issue #2: the close ref closes the cover")
        r = abx("click", link or "e0")
        cl = wait_for(lambda: [x for x in clicks_in(r) if x["el"] == el_link])
        check(names[2], r.code == 0 and bool(cl),
              f"exit={r.code} line1={r.line1!r} clicks={cl[-1:] if cl else None} out_tail={r.out.strip()[-120:]!r}",
              "issue #2: original click works after closing")

    covered("modal.html", "Book tee times", 'dialog "2027 Links Card"', "booklink", "mclose",
            ("cover: error names the backdrop's dialog and its close ref (#2)",
             "cover: that close ref closes the modal (#2)",
             "cover: link clickable once the modal is closed (#2)"))
    covered("ariamodal.html", "Target link", 'dialog "Spring sale"', "salelink", "sclose",
            ("cover: aria-modal dialog beside a backdrop named with its close ref (#2)",
             "cover: aria-modal close ref closes it (#2)",
             "cover: link clickable once the aria-modal dialog is closed (#2)"))
    o = abx("open", BASE + "/cover-penone.html?tag=cover")
    s = abx("snapshot")
    r = abx("click", ref(s.out, "link", "Target link") or "e0")
    check("cover: pointer-events:none link keeps main's `covered by div`, the open modal is not named (#2 F1)",
          o.code == 0 and s.code == 0 and r.code == 1
          and r.line1 == "error: not clickable (covered by div)",
          f"open exit={o.code} snapshot exit={s.code} click exit={r.code} line1={r.line1!r}",
          "issue #2 design R0: the hit node holds the target")
    # 10f half an emoji in the page text or title (#163) ----------------------------------------------------------------
    check_cut_emoji()
    # 10g a click point under a sticky header or fixed footer (#174) ---------------------------------------------------
    check_sticky()
    # 10h states and visible text the default snapshot lists (#178) ---------------------------------------------------
    check_roles()
    # 10i an item scrolled out of a strip that scrolls sideways (#182) ---------------------------------------------------
    check_strip()
    # 10j clicks between two links along the viewport's top edge never take the pointer out of the document (#183) -----
    check_topbar()
    # 10k a click where the pointer rests, on a page that loaded under it, still shows the pointer arrive (#183) -------
    check_rest()
    # 10l a submit Chrome refuses: the snapshot marks the fields that stopped it (#274) ------------------------------
    check_required()
    # 10m a click on a natively disabled control is refused before any pointer input; hover still reaches it (#277)
    check_disabled()
    # 10n a ref from an older document is refused even at the same URL; one from the same document is not (#282)
    check_stale_refs()
    # 10o a far act wheels the page, not the scroll box, sidebar, focused field or map the pointer rests on (#287)
    check_wheel_point()
    # 10p `scroll` wheels where the pointer rests: a list in its own pane, hovered first, scrolls (#288)
    check_scroll_pane()
    # 10q `scroll` after `hover` on the focused number field wheels mid-page: the field keeps its value (#288 V288-1)
    check_scroll_focused_field()
    # 10r `scroll` after `click` on a result, then `hover` on another, still scrolls the pane (#288 V288-2)
    check_scroll_after_click()
    # 10s click points drawn from what clipping containers show (#181) -------------------------------------------------
    check_clipped()

    # 11 challenge (last: it bumps the multiplier) ----------------------------------------------------------------------
    r = abx("open", BASE + "/challenge.html?tag=chal")
    check("challenge: block page -> exit 3 + handoff message",
          r.code == 3 and "challenge:" in r.out and f'"{AGENT}" window' in r.out,
          f"exit={r.code} out={r.out.strip()[:200]!r}", "Challenge / block detection")
    check_challenge_once()
    m = subprocess.run(["uv", "run", "--project", str(ABX), "python", "-c",
                        f"from abx import pace; print(pace.Pacer({str(HOME / 'pacing.json')!r}).multiplier())"],
                       capture_output=True, text=True, env=ENV)
    pngs = list((HOME / "runs").glob("*/*.png")) + list((HOME / "runs").glob("*/*/*.png"))
    check("challenge: multiplier bumped + screenshot", m.stdout.strip() == "2.0" and len(pngs) >= 1,
          f"multiplier={m.stdout.strip() or m.stderr.strip()[-200:]} run-dir pngs={len(pngs)}",
          "Challenge: bump multiplier, screenshot to the run dir")

    # 11a pacing on a non-localhost site (issue #17) ---------------------------------------------------------------------
    # Chrome resolves *.localhost to loopback, but abx skips pacing only for exactly localhost/127.0.0.1, so this site is
    # paced for real. ABX_PACE is unset here. After the challenge the multiplier is 2 (gaps ~10 s after open, ~5 s after
    # an act), so back-to-back commands wait despite uv start-up between them.
    paced = {k: v for k, v in ENV.items() if k != "ABX_PACE"}
    pc = [abx("open", f"http://pace.localhost:{WEB_PORT}/index.html?tag=pace", env=paced),
          abx("press", "Tab", env=paced), abx("press", "Tab", env=paced)]
    prow = sorted((json.loads(ln) for f in (HOME / "runs").glob("*/actions.jsonl") for ln in f.read_text().splitlines()
                   if '"pace.localhost"' in ln), key=lambda r_: r_["ts"])
    check("pacing: back-to-back acts on one site wait (waited_s > 0)",
          [c.code for c in pc] == [0, 0, 0] and len(prow) == 3
          and all(r_["waited_s"] > 0 for r_ in prow[1:]) and all("paced: waiting" in c.err for c in pc[1:]),
          f"exits={[c.code for c in pc]} rows={[(r_['command'], r_['waited_s']) for r_ in prow]}", "D1; ACCEPTANCE 11")
    starts = [r_["ts"] + r_["waited_s"] for r_ in prow]
    log_gaps = [round(b - a, 3) for a, b in zip(starts, starts[1:])]
    downs = [wait_for(lambda c=c: [k["wall"] for k in keys_in(c) if k["ty"] == "d" and k["key"] == "Tab"]) for c in pc[1:]]
    page_gap = (downs[1][0] - downs[0][0]) / 1000 if all(downs) else None
    check("pacing: acts on one site >= FLOOR_S apart (action log and page keydowns)",
          len(log_gaps) == 2 and min(log_gaps) >= pace.FLOOR_S
          and page_gap is not None and page_gap >= pace.FLOOR_S,
          f"floor={pace.FLOOR_S} log start gaps={log_gaps} page keydown gap={page_gap}", "D1; ACCEPTANCE 11")
    # 11b HTTP 429 backoff (#13) ----------------------------------------------------------------------------------------
    check_429()
    # 11c iframes (#9) ------------------------------------------------------------------------------------------------
    check_frames()
    check_presentational_frame()
    check_role_frames()
    check_pdf_frames()
    check_shadow_text()
    check_wait_spaces()
    check_mac_keys()
    check_type_appends()
    check_editors()
    check_chip_editors()
    check_date_field()
    check_hidden_date_field()
    check_type_settle()
    check_range_thumb()
    check_settings()
    check_shortcuts()
    check_calendar()
    check_wizard()
    check_shop()
    check_autocomplete()
    check_slider()
    check_drag()
    check_drop_target()
    check_spinner()
    check_table_sort()
    check_grid_rows()
    check_wait_state()
    # 11d popup during wait (#34): last page check, since later pages would load in the popup's own window -------------
    check_wait_popup()

    # 12 action log ----------------------------------------------------------------------------------------------------------
    files = list((HOME / "runs").glob("*/actions.jsonl"))
    rows, bad = [], 0
    for f in files:
        for ln in f.read_text().splitlines():
            try:
                rows.append(json.loads(ln))
            except ValueError:
                bad += 1
    keys = {"ts", "agent", "command", "args", "domain", "waited_s", "duration_s", "result", "url", "status"}
    n_cmds = sum(1 for c in CMDS if c.code != 2)
    raw = "".join(f.read_text() for f in files)
    check("action log: one JSON line per command, typed text redacted",
          bad == 0 and len(rows) >= n_cmds and all(keys <= set(r_) for r_ in rows)
          and all(r_.get("agent") == AGENT for r_ in rows) and text not in raw and "x@y.z" not in raw,
          f"rows={len(rows)} cmds={n_cmds} bad={bad} missing keys={[sorted(keys - set(r_)) for r_ in rows if not keys <= set(r_)][:2]} "
          f"typed text present={text in raw or 'x@y.z' in raw}", "Exit codes and logging")

    # 12b back closes a tab with a leave guard (#106 V106-1): own agent, after the action-log check ---------------------
    check_leave_guard()
    # 12c a block page served with 429 (#276): own agent and ABX_HOME, after the action-log check -------------------------
    check_429_challenge()
    # 12d a page whose title only mentions "Access denied" (#280): own agent and ABX_HOME, after the action-log check ----
    check_ordinary_title()
    # 12e "Leave site?" on back and open in the agent's own window (#284): own agent and ABX_HOME, after the log check
    check_leave_site_stays()
    # 12e2 `forward` through history, at its newest entry, and on a page that asks "Leave site?" (#351): own agent
    check_forward()
    # 12f a page Chrome shows again from its cache is no answer from the site (#285): own agent and ABX_HOME, pacing on
    check_cached_429()
    # 12g a crashed tab: `open` loads the URL in it again and other commands say it crashed; a JS alert the page left
    # up still hands `open` off (#289). Own agents and ABX_HOMEs, after the action-log check
    check_crashed_tab()
    check_alert_blocks_open()
    # 12h a click or open that downloads a file says so (#290): own agent and ABX_HOME, after the action-log check
    check_download()
    # 12i a page Chrome prerendered and then showed in the agent tab is read and acted on (#233): own agent and ABX_HOME
    check_prerender()
    # 12j `abx tabs` lists the agent's own tab chain (#350): own agent and ABX_HOME, after the action-log check
    check_tabs()
    # 12j2 three deals compared in new tabs and a five-deep tab chain unwound with back (#361): own agent and ABX_HOME
    check_tabs_journey()
    # 12k a page whose site answers slowly is no hung page (#235): own agent and ABX_HOME, after the action-log check
    check_slow_page()
    check_leave_loading()
    # 12k2 a new tab whose site has not sent its page is still loading, not about:blank (#336): own agent and ABX_HOME
    check_new_tab_loading()
    # 12l a tab that closes itself continues in its opener (#146): own agent, after the action-log check -------------
    check_self_close()

    # 13 probe-wide --------------------------------------------------------------------------------------------------------
    time.sleep(1.5)
    L = lines()
    P = latest_per_page()
    check("probe: webdriver false everywhere",
          bool(L) and all(l.get("webdriver") is False for l in L), f"lines={len(L)}", "A1")
    check("probe: no cdpNow/cdpEver", bool(L) and not any(l.get("cdpNow") or l.get("cdpEver") for l in L),
          f"hits={sum(1 for l in L if l.get('cdpNow') or l.get('cdpEver'))}", "B1")
    check("probe: no untrusted input", bool(L) and not any(l.get("untrustedInput") for l in L), "", "C1")
    check("probe: no automation globals", bool(L) and not any(l.get("globals") for l in L), "", "B2")
    check("probe: no input while hidden/unfocused (B5)",
          bool(P) and all(l["inputHidden"] == 0 and l["inputUnfocused"] == 0 for l in P),
          f"{[(l['page'], l['inputs'], l['inputHidden'], l['inputUnfocused']) for l in P]}", "B5; focus emulation")
    check("probe: no scroll without wheel (C7/C11)", bool(P) and all(l["x"]["scrollNoWheel"] == 0 for l in P),
          f"{[(l['page'], l['x']['scrollNoWheel'], l['x']['noWheelLog']) for l in P if l['x']['scrollNoWheel']]}",
          "C7/C11")
    allc = [dict(c, page=l["page"]) for l in P for c in l["x"]["clicks"]]
    topc = [c for c in allc if c["page"] != FRAME_PAGE]
    check("probe: every mousedown preceded by >=10 moves, buttons==1",
          bool(topc) and all(c["moves"] >= 10 for c in topc) and all(c["buttons"] == 1 for c in allc),
          f"clicks={len(allc)} min moves={min((c['moves'] for c in topc), default=None)} "
          f"moves(events, excl. coalesced)={[c['movesEv'] for c in topc]}", "C2; Integration")
    check("probe: moves before each mousedown inside an iframe (the path enters from the page around it, #187)", True,
          f"{[(c['el'], c['moves'], c['buttons']) for c in allc if c['page'] == FRAME_PAGE]}", "B13; C2 (non-gating)",
          gating=False)
    check("probe: never a mousemove at (0,0) (C10)", bool(P) and all(l["x"]["zeroMoves"] == 0 for l in P),
          f"first moves={[l['x']['firstMove'] for l in P]}", "C10")

    # issue #16: A4 headless traits, A11 cross-context consistency, B3 stack signatures (control pages excluded)
    PG = [l for l in P if l.get("tag") not in CONTROL_TAGS]

    def a4_bad(l):
        h = l.get("hw") or {}
        gl, (ow, oh), (iw, ih) = h.get("gl") or "", l["outer"], l["inner"]
        return [k for k, bad in [("gl", not gl or re.search(r"swiftshader|llvmpipe|software", gl, re.I)),
                                 ("screen", h.get("screen") in (None, [800, 600])), ("outer", ow < iw or oh <= ih),
                                 ("notif", (h.get("notif"), h.get("notifQuery")) not in
                                  {("default", "prompt"), ("granted", "granted"), ("denied", "denied")})] if bad]
    check("probe: no headless traits (A4): GPU WebGL renderer, screen != 800x600, outer > inner, notifications "
          "consistent",
          bool(PG) and not any(a4_bad(l) for l in PG),
          f"bad={[(l['page'], a4_bad(l)) for l in PG if a4_bad(l)]} hw={sorted({json.dumps(l.get('hw')) for l in PG})} "
          f"outer/inner={sorted({(tuple(l['outer']), tuple(l['inner'])) for l in PG})}", "A4 env.headless.traits")
    check("probe: iframe and worker agree with the main frame (A11)",
          bool(PG) and all((l.get("ctx") or {}).get("worker") and l["ctx"]["diff"] == [] for l in PG),
          f"pages={[(l['page'], l['tag'], (l.get('ctx') or {}).get('diff')) for l in PG]} "
          f"main={(PG[0].get('ctx') or {}).get('main') if PG else None}", "A11 env.tamper.context")
    check("probe: no foreign stack frames in hooked DOM APIs (B3)",
          bool(PG) and all((l.get("b3") or {}).get("hooked", 0) >= 10 and l["b3"]["foreign"] == 0
                           for l in PG),
          f"pages={[(l['page'], l['tag'], l.get('b3')) for l in PG]}", "B3 stack-trace format")

    # 13b upload (#8, #161): after the probe-wide checks, before the focus checks so they cover it ------------------------
    check_upload()

    check_focus(launch_end)

    # 15 B6 focus/blur per command (INFO only) -------------------------------------------------------------------------------
    fl = [dict(e, page=l["page"], pid=l["pid"]) for l in P for e in l["x"]["focusLog"]]
    for c in CMDS:
        ev = [f"{e['page'].rsplit('/', 1)[-1]}:{e['ty']}(hf={e['hf']})" for e in fl
              if c.t0 * 1000 - 100 <= e["wall"] <= c.t1 * 1000 + 300]
        check(f"B6 focus/blur during `abx {' '.join(c.argv)[:50]}`", True, ", ".join(ev) or "none", "B6 (non-gating)",
              gating=False)
    fail_unreported()
    return exit_code(RESULTS)


if __name__ == "__main__":
    rc = main()
    print(summary(RESULTS, rc))
    sys.exit(rc)
