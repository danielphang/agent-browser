"""#171: `abx back` prints the page it went back to, not the page it left. Chrome answers Page.navigateToHistoryEntry
when it takes the back, but the page being left stays live, calm and complete until the back commits: Chrome first waits
for every frame's beforeunload (a cross-site iframe's can hold it for seconds while the page itself answers), then for
the previous page's server (r1-verifier/repro-iframe-*.jsonl, rf1-coder/entry-probe.jsonl). Drives the real
Run.attach()/cmd_back() and a real Tab on a fake Chrome and a fake clock; no Chrome needed."""
import asyncio
import itertools
import json
import sys
import time
import types

import pytest

from abx import chrome, cli, page

S, L = "http://x/s", "http://x/l"
DOCS = {S: {"title": "Page S", "origin": 100.0}, L: {"title": "Page L", "origin": 200.0}}


class Chrome:
    """A tab on L with history [S, L]. Chrome takes the back at once (its history points at S from then on), then
    commits it `commit_s` later or drops it `drop_s` later ("Leave site?" answered Cancel: its history points at L
    again). Until either, L answers every read. `same_doc`: the back stays in L's document (an entry the page pushed
    with the same URL); only the history entry the page shows changes. `opaque`: both documents have an opaque origin
    (data: URLs), where navigation.currentEntry is null (rf1-coder/entry-probe-opaque.jsonl). Chrome's history lists
    each entry with the URL the page shows there (rf1-coder/entry-probe.jsonl, samepush)."""

    def __init__(self, now, commit_s=None, drop_s=None, same_doc=False, opaque=False):
        self.now, self.commit_s, self.drop_s, self.same_doc, self.opaque = now, commit_s, drop_s, same_doc, opaque
        self.index, self.taken, self.shown = 1, None, (L, "entry-l")

    def tick(self):
        self.now[0] += 0.001
        if self.taken is None:
            return
        since = self.now[0] - self.taken
        if self.commit_s is not None and since >= self.commit_s:
            self.shown, self.taken = ((L, "entry-s") if self.same_doc else (S, "entry-s")), None
        elif self.drop_s is not None and since >= self.drop_s:
            self.index, self.taken = 1, None

    def value(self, expr):
        url, key = self.shown
        href = L if self.same_doc else url
        doc = DOCS[url]
        if expr == cli.DOC_JS:
            return [doc["origin"], 200]
        if expr == page.SETTLE_JS:
            return [href, 500, "complete", 7]
        if expr == "[location.href, document.title]":
            return [href, doc["title"]]
        if expr.startswith("[document.title, "):
            return [doc["title"], []]
        if expr == cli.AGE_JS:
            return 50.0
        if expr == cli.TRANSFER_JS:
            return 900
        entry = None if self.opaque else key
        identity = [v for k, v in (("timeOrigin", doc["origin"]), ("location.href", href), ("currentEntry", entry))
                    if k in expr]
        assert identity, f"unexpected read: {expr[:80]}"
        return identity

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        self.tick()
        if method == "Target.getTargets":
            return {"targetInfos": [{"targetId": "T", "type": "page", "url": self.shown[0]}]}
        if method == "Page.getNavigationHistory":
            return {"currentIndex": self.index,
                    "entries": [{"id": 1, "url": L if self.same_doc else S}, {"id": 2, "url": L}]}
        if method == "Page.navigateToHistoryEntry":
            assert params == {"entryId": 1}
            self.index, self.taken = 0, self.now[0]
            self.tick()
            return {}
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 1}
        if method == "Runtime.evaluate":
            return {"result": {"value": self.value(params["expression"])}}
        return {}

    async def attach(self, tid):
        return "S1"

    async def close(self):
        pass


@pytest.fixture
def back(monkeypatch, tmp_path):
    """Run `abx back` on a Chrome built by `Chrome(now, **kw)`; returns (output lines, seconds the command took)."""
    now = [0.0]

    async def sleep(s):
        now[0] += s
        assert now[0] < 60, "abx back still waiting after 60 s"

    clock = types.SimpleNamespace(monotonic=lambda: now[0], strftime=time.strftime, time=time.time)
    for mod in (cli, page):
        monkeypatch.setattr(mod, "time", clock)
        monkeypatch.setattr(mod, "asyncio", types.SimpleNamespace(sleep=sleep))
    monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
    monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)
    (tmp_path / "agents").mkdir()
    (tmp_path / "agents" / "main.json").write_text(json.dumps({"targetId": "T", "seen": ["T"]}))

    def run(**kw):
        r = cli.Run(cli.parser().parse_args(["back"]), {"ABX_HOME": str(tmp_path), "ABX_PACE": "0"})
        r.state = json.loads(r.state_path.read_text())
        r.cdp = Chrome(now, **kw)

        async def go():
            await r.attach()
            await r.cmd_back()
        asyncio.run(go())
        return r.lines, now[0]
    return run


@pytest.mark.parametrize("commit_s, opaque", [(1.5, False), (3.0, False), (6.0, False), (3.0, True)],
                         ids=["1.5s", "3s", "6s", "3s-opaque-origin"])
def test_back_that_commits_late_prints_the_page_it_went_back_to(back, commit_s, opaque):
    lines, secs = back(commit_s=commit_s, opaque=opaque)
    assert f"url={S} title=Page S" in lines, lines
    assert not any(line.startswith(f"url={L}") for line in lines)
    assert commit_s <= secs < commit_s + 1.5


def test_back_from_the_back_forward_cache_is_not_slowed(back):
    lines, secs = back(commit_s=0)
    assert f"url={S} title=Page S" in lines
    assert secs < 1.5


def test_back_to_an_entry_with_the_same_url_in_the_same_document_is_not_slowed(back):
    lines, secs = back(commit_s=0, same_doc=True)
    assert f"url={L} title=Page L" in lines
    assert secs < 1.5


def test_back_chrome_drops_prints_the_page_it_stayed_on_without_waiting_it_out(back):
    lines, secs = back(drop_s=0.5)
    assert f"url={L} title=Page L" in lines
    assert secs < 2.0


def test_back_chrome_neither_commits_nor_drops_gives_up_after_10s_on_the_page_it_left(back):
    lines, secs = back()
    assert f"url={L} title=Page L" in lines
    assert 10 <= secs < 12


def test_back_to_the_page_without_its_fragment_on_an_opaque_origin_is_not_slowed(back, monkeypatch):
    """RV2-1: on an http page sent with Content-Security-Policy: sandbox (an opaque origin, where
    navigation.currentEntry is null) the agent clicked a same-page link. The back returns to the page without its
    #below in the same document: timeOrigin stays, and only the URL shows that it committed (c2-coder/repro-*.jsonl
    rows P: main 1.1 s, the branch at e33022b 11.2 s). Here the fake's S is the page and its L the page at #below."""
    here, url = sys.modules[__name__], L
    monkeypatch.setattr(here, "S", url)
    monkeypatch.setattr(here, "L", url + "#below")
    monkeypatch.setitem(DOCS, url + "#below", DOCS[url])
    lines, secs = back(commit_s=0, opaque=True)
    assert f"url={url} title=Page L" in lines, lines
    assert secs < 1.5


def test_back_that_leaves_what_the_page_shows_as_it_was_is_not_slowed(back):
    """Once the back commits, the page answers exactly as before, and Chrome's history lists both entries with its
    URL: an entry an opaque-origin page pushed with its own URL (navigation.currentEntry is null), or an iframe's
    entry, when the agent clicked a link inside an iframe and the back moves only the iframe. url= is the same either
    way (c2-coder/repro-*.jsonl rows Q and F: main 1.1 s, the branch at e33022b 11.1-11.3 s)."""
    lines, secs = back(commit_s=0, same_doc=True, opaque=True)
    assert f"url={L} title=Page L" in lines, lines
    assert secs < 1.5


def test_back_to_a_page_that_sends_the_user_on_to_the_page_left_prints_it_when_it_commits(back, monkeypatch):
    """S is a sign-in page that Chrome fetches again on the back, and its server sends the signed-in user on (302) to
    L, the page being left. The back commits a new document (here S's) at L's URL, so only the document shows that it
    committed (c2-coder/repro-*.jsonl rows R: main and the branch print the account page's url= in 1.1-1.2 s)."""
    class SignedIn(Chrome):
        def value(self, expr):
            v = super().value(expr)
            return [L if x == S else x for x in v] if self.shown[0] == S and isinstance(v, list) else v
    monkeypatch.setattr(sys.modules[__name__], "Chrome", SignedIn)
    lines, secs = back(commit_s=1.5)
    assert f"url={L} title=Page S" in lines, lines
    assert 1.5 <= secs < 3.0


def test_back_that_commits_after_settle_stopped_on_a_carousel_prints_no_note_about_the_page_left(back, monkeypatch):
    """RV3-1: the page being left is a carousel, so settle stops on it with "cycling". The back commits 3 s later to a
    calm page. A note about the page left, printed beside the url= of the page gone back to, sends the agent to wait
    for content that page never lacked (r3-review/carousel-branch.txt)."""
    slides = itertools.cycle([7, 8])

    class Carousel(Chrome):
        def value(self, expr):
            if expr == page.SETTLE_JS and self.shown[0] == L:
                h = next(slides)
                return [L, 500 + h, "complete", h]
            return super().value(expr)
    monkeypatch.setattr(sys.modules[__name__], "Chrome", Carousel)
    lines, secs = back(commit_s=3.0)
    assert f"url={S} title=Page S" in lines, lines
    assert not any(line.startswith("settle:") for line in lines), lines


def test_back_from_a_page_that_never_calms_gives_up_10s_after_the_back(back, monkeypatch):
    """RV3-2: the page being left never calms, so settle stops at its own 10 s limit, and the back neither commits nor
    drops. The 10 s bound counts from the back, so back ends there with one timeout note, as main does
    (r3-review/never-calm.txt: main 10.3 s and one 'settle: timeout'; the branch at 51d0b06 20.6 s and two)."""
    polls = itertools.count(500)

    class NeverCalm(Chrome):
        def value(self, expr):
            if expr == page.SETTLE_JS:
                n = next(polls)
                return [L, n, "complete", n]
            return super().value(expr)
    monkeypatch.setattr(sys.modules[__name__], "Chrome", NeverCalm)
    lines, secs = back()
    assert f"url={L} title=Page L" in lines, lines
    assert lines.count("settle: timeout") == 1, lines
    assert 10 <= secs < 11


def test_back_keeps_the_line_for_a_dialog_abx_answered_while_the_back_waited(back, monkeypatch):
    """While the back waits, the page being left opens a dialog, and abx answers it (`abx back --dialog accept`). The
    back then commits. The dialog line reports what abx did, so it stays in the output; only the first settle's note
    was about the page left."""
    class Asks(Chrome):
        asked = False

        async def send(self, method, params=None, *, session_id=None, timeout=None):
            if self.taken is not None and self.now[0] - self.taken >= 1.5 and not self.asked:
                self.asked = True
                await self.handlers["Page.javascriptDialogOpening"]({"type": "beforeunload", "message": ""}, "S1")
            return await super().send(method, params, session_id=session_id, timeout=timeout)

        async def post(self, method, params=None, *, session_id=None):
            assert (method, params) == ("Page.handleJavaScriptDialog", {"accept": True})
    attach = cli.Run.attach

    async def wired(run):
        run.args.dialog = "accept"
        run.cdp.handlers = {"Page.javascriptDialogOpening": run.on_dialog}
        await attach(run)
    monkeypatch.setattr(cli.Run, "attach", wired)
    monkeypatch.setattr(sys.modules[__name__], "Chrome", Asks)
    lines, secs = back(commit_s=3.0)
    assert f"url={S} title=Page S" in lines, lines
    assert 'dialog: beforeunload "" -> accepted' in lines, lines


def test_back_that_a_single_page_app_answers_by_restoring_the_url_it_left_is_not_slowed(back, monkeypatch):
    """RV4-1: a single-page app's popstate handler cancels the back and puts the URL it left back with
    history.replaceState (a leave guard). The back commits in L's document at once; the page then shows L's URL again,
    and Chrome lists L at the entry the back went to. url= is L's either way (review2/spa-guard-*.txt: main 1.1-1.2 s,
    the branch at 66ae3e8 10.3 s). Before the back, Chrome lists S at that entry."""
    class Guard(Chrome):
        async def send(self, method, params=None, *, session_id=None, timeout=None):
            r = await super().send(method, params, session_id=session_id, timeout=timeout)
            if method == "Page.getNavigationHistory" and self.shown == (L, "entry-l"):
                r["entries"][0]["url"] = S
            return r
    monkeypatch.setattr(sys.modules[__name__], "Chrome", Guard)
    lines, secs = back(commit_s=0, same_doc=True)
    assert f"url={L} title=Page L" in lines, lines
    assert secs < 1.5


def test_back_still_on_its_way_after_10s_says_so(back):
    """V6-1 (#236): a cross-site iframe's beforeunload holds the back past the 10 s wait. Main and the branch at
    22d9e732 both printed only the url= of the page being left, main in 1.13 s, the branch in 10.25 s
    (r4-verifier-loop6/regress row M). An agent that reads that line alone runs back again and goes two pages back."""
    lines, secs = back()
    assert any(line.startswith(f"back: still on its way to {S};") for line in lines), lines
    assert f"url={L} title=Page L" in lines, lines


@pytest.mark.parametrize("kw", [{"commit_s": 9.5}, {"drop_s": 0.5}], ids=["commits-at-9.5s", "dropped"])
def test_back_that_commits_or_is_dropped_within_10s_says_nothing_about_a_back_on_its_way(back, kw):
    lines, secs = back(**kw)
    assert not any(line.startswith("back:") for line in lines), lines
