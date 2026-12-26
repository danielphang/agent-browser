"""#235: a page that Chrome holds while a navigation is pending is only slow, not hung. Once a cross-document navigation
has started, Chrome holds every call that reaches the page (reads, Page.enable, the AX tree) and answers it when the new
page commits, while it answers browser-side calls at once, a screenshot included. A JS dialog stops the screenshot too
(evidence/issues/235-slow-page-not-hung/r1-coder/repro/spike_held.txt, spike_calls.txt). Drives cli.main against a
fake Chrome on a local websocket that does the same, with abx's real CDP client and a 0.2 s call timeout, so a
navigation that commits after 1 s outlasts several calls. No Chrome needed."""
import functools
import json
import threading
import time
from contextlib import suppress

import pytest
from websockets.exceptions import ConnectionClosed
from websockets.sync.server import serve

from abx import chrome, cli
from abx.page import FRAMES_SEEN_JS, SETTLE_JS, TEXT_JS

START, SLOW, NEXT = ("http://127.0.0.1:8771/index.html", "http://127.0.0.1:8771/slow17",
                     "http://127.0.0.1:8771/next.html")
PAGES = {START: ("Start", "Slow page"), SLOW: ("Slow page", "took 17 s"), NEXT: ("Next page", "Next page")}
BROWSER = {"Target.getTargets": {"targetInfos": [{"targetId": "T", "type": "page", "url": START}]},
           "Target.attachToTarget": {"sessionId": "SID"}}
BROWSER_SIDE = {"Page.getNavigationHistory", "Page.navigateToHistoryEntry", "Page.captureScreenshot",
                "Input.dispatchMouseEvent", "Input.dispatchKeyEvent"}
HAS = ".includes("


class Tab:
    """The agent's tab showing `url`, its history [SLOW, NEXT]. A navigation to `to` starts on
    Page.navigateToHistoryEntry, on a click's mouse release, or before the command (`pending`), and commits `commit_s`
    later (None: not within the test). Until then a call that reaches the page is held, and the new page answers it at
    the commit; browser-side calls are answered at once. With `dialog`, a JS dialog the old page opened holds it too:
    Chrome then answers no screenshot either (spike_held.txt, case F)."""

    def __init__(self, url, to, commit_s=1.0, pending=False, dialog=False):
        self.url, self.to, self.commit_s, self.dialog = url, to, commit_s, dialog
        self.doc, self.held, self.lock, self.ws = 1.0, None, threading.Lock(), None
        if pending:
            self.navigate()

    def navigate(self):
        with self.lock:
            self.held = []
        if self.commit_s is not None:
            timer = threading.Timer(self.commit_s, self.commit)
            timer.daemon = True
            timer.start()

    def commit(self):
        with self.lock:
            held, self.held = self.held, None
            self.url, self.doc = self.to, self.doc + 1
        for msg in held:
            self.reply(msg)

    def handle(self, ws, msg):
        self.ws = ws
        if "sessionId" not in msg:
            return ws.send(json.dumps({"id": msg["id"], "result": BROWSER.get(msg["method"], {})}))
        method = msg["method"]
        if self.dialog and method == "Page.captureScreenshot":
            return
        if method not in BROWSER_SIDE:
            with self.lock:
                if self.held is not None:
                    return self.held.append(msg)
        self.reply(msg)
        if method == "Page.navigateToHistoryEntry" or msg["params"].get("type") == "mouseReleased":
            self.navigate()

    def reply(self, msg):
        method, params = msg["method"], msg.get("params", {})
        title, text = PAGES[self.url]
        result = {"Page.getNavigationHistory": {"currentIndex": 1, "entries": [{"id": 1, "url": SLOW},
                                                                               {"id": 2, "url": NEXT}]},
                  "Page.createIsolatedWorld": {"executionContextId": 1},
                  "Page.getLayoutMetrics": {"cssVisualViewport": {"clientWidth": 1200, "clientHeight": 800,
                                                                  "pageX": 0, "pageY": 0}},
                  "Page.captureScreenshot": {"data": ""},
                  "Accessibility.getFullAXTree": {"nodes": [{"nodeId": "1", "role": {"value": "RootWebArea"},
                                                             "name": {"value": title}, "childIds": []}]},
                  }.get(method, {})
        if method == "Runtime.evaluate":
            expr = params["expression"]
            value = {cli.DOC_JS: [self.doc, 200], SETTLE_JS: [self.url, len(text), "complete", 0],
                     "[location.href, document.title]": [self.url, title], cli.TRANSFER_JS: 1234, cli.AGE_JS: 5.0,
                     FRAMES_SEEN_JS: "", TEXT_JS: text}.get(expr)
            if TEXT_JS in expr and HAS in expr:
                value = json.JSONDecoder().raw_decode(expr, expr.index(HAS) + len(HAS))[0] in text
            elif expr.startswith("[document.title, "):
                value = [title, []]
            result = {"result": {"value": value}}
        with suppress(ConnectionClosed):  # a commit after abx has gone answers no one
            self.ws.send(json.dumps({"id": msg["id"], "sessionId": msg["sessionId"], "result": result}))


@pytest.fixture
def fake_chrome(monkeypatch, tmp_path):
    """Returns a function that makes a Tab the one the fake Chrome shows."""
    box = {}

    def handler(ws):
        for raw in ws:
            box["tab"].handle(ws, json.loads(raw))

    with serve(handler, "127.0.0.1", 0) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        port = server.socket.getsockname()[1]
        monkeypatch.setattr(chrome, "ensure", lambda *a: f"ws://127.0.0.1:{port}/devtools/browser/fake")
        monkeypatch.setattr(chrome, "user_data_dir", lambda port: None)
        monkeypatch.setattr(cli.CDP, "connect", functools.partial(cli.CDP.connect, timeout=0.2))
        monkeypatch.setattr(cli.sys, "platform", "darwin")
        for name in ("ABX_PROFILE",):
            monkeypatch.delenv(name, raising=False)
        monkeypatch.setenv("ABX_HOME", str(tmp_path))
        monkeypatch.setenv("ABX_PORT", str(port))
        monkeypatch.setenv("ABX_AGENT", "shopper")
        (tmp_path / "agents").mkdir()
        (tmp_path / "agents" / "shopper.json").write_text(json.dumps({"targetId": "T"}))
        yield lambda tab: box.update(tab=tab)


def run_abx(argv, capsys):
    with pytest.raises(SystemExit) as e:
        cli.main(argv)
    return e.value.code, capsys.readouterr().out.splitlines()


def test_back_to_a_page_whose_site_answers_after_the_call_timeout_reports_that_page(fake_chrome, capsys):
    """The issue's Done-when: Chrome fetches the previous page again and holds abx's reads until it commits."""
    fake_chrome(Tab(NEXT, SLOW))
    code, out = run_abx(["back"], capsys)
    assert (code, out[0]) == (0, "ok"), out
    assert f"url={SLOW} title=Slow page" in out


def test_click_on_a_link_to_a_slow_page_is_not_handed_off(fake_chrome, capsys):
    fake_chrome(Tab(START, SLOW))
    code, out = run_abx(["click", "10,10"], capsys)
    assert (code, out[0]) == (0, "ok"), out
    assert f"url={SLOW} title=Slow page" in out


def test_wait_keeps_waiting_while_chrome_holds_the_page_for_a_navigation(fake_chrome, capsys):
    fake_chrome(Tab(START, SLOW, pending=True))
    code, out = run_abx(["wait", "--text", "took 17", "--timeout", "5"], capsys)
    assert (code, out[0]) == (0, "ok"), out
    assert f"url={SLOW} title=Slow page" in out


def test_wait_on_a_page_that_never_arrives_ends_in_its_own_timeout(fake_chrome, capsys):
    fake_chrome(Tab(START, SLOW, commit_s=None, pending=True))
    code, out = run_abx(["wait", "--text", "took 17", "--timeout", "1"], capsys)
    assert code == 1
    assert out[0] == "error: timeout: text 'took 17' not on the page after 1 s"


def test_wait_on_a_page_still_on_its_way_ends_within_one_held_read_of_its_timeout(fake_chrome, capsys):
    """Each read of a page Chrome holds costs a whole call timeout (15 s in life, 0.2 s here). With three reads per
    poll and two more for the error screenshot, `wait --timeout 5` on a site that never answered took 75 s
    (evidence/issues/235-slow-page-not-hung/r1-coder/repro/repro-branch.jsonl, "never: wait 5 s")."""
    fake_chrome(Tab(START, SLOW, commit_s=None, pending=True))
    t0 = time.monotonic()
    code, out = run_abx(["wait", "--text", "took 17", "--timeout", "0"], capsys)
    assert code == 1
    assert out[0] == "error: timeout: text 'took 17' not on the page after 0 s"
    assert time.monotonic() - t0 < 2.5


def test_a_call_still_held_at_its_timeout_says_the_page_is_still_loading(fake_chrome, capsys):
    fake_chrome(Tab(START, SLOW, commit_s=None, pending=True))
    code, out = run_abx(["snapshot"], capsys)
    assert code == 1
    assert out[0].startswith("error: the page is still loading")


def test_text_of_a_page_still_on_its_way_says_it_is_still_loading(fake_chrome, capsys):
    """#336: `text` reads no url there, as `snapshot` does; main printed `ok` and no text."""
    fake_chrome(Tab(START, SLOW, commit_s=None, pending=True))
    code, out = run_abx(["text"], capsys)
    assert code == 1
    assert out[0].startswith("error: the page is still loading")
    assert "not responding" not in out[0]


def test_wait_still_hands_off_a_page_a_js_dialog_holds_while_it_navigates(fake_chrome, capsys):
    fake_chrome(Tab(START, SLOW, commit_s=None, pending=True, dialog=True))
    code, out = run_abx(["wait", "--text", "took 17", "--timeout", "5"], capsys)
    assert code == 3
    assert out[0].startswith("error: page not responding (JS dialog open, or page hung)")


class Leaving(Tab):
    """Chrome answers Page.navigate while another navigation is pending: it drops that one and loads the new URL, and
    the page it loads answers the held calls (spike_calls.txt G: Page.navigate is browser-side)."""

    def handle(self, ws, msg):
        if msg.get("method") != "Page.navigate":
            return super().handle(ws, msg)
        self.ws, self.to = ws, msg["params"]["url"]
        with self.lock:
            self.held = self.held or []
        self.commit()
        self.reply(msg)


def test_open_leaves_a_page_whose_site_never_answers(fake_chrome, capsys):
    """Without this an agent cannot leave a site that never answers: every command, `open` included, says the page
    is still loading (evidence/issues/235-slow-page-not-hung/r1-coder/main-vs-branch.txt, "never: open another page")."""
    fake_chrome(Leaving(START, SLOW, commit_s=None, pending=True))
    code, out = run_abx(["open", NEXT], capsys)
    assert (code, out[0]) == (0, "ok"), out
    assert f"url={NEXT} title=Next page" in out


def test_open_turns_focus_emulation_on_right_after_navigating_away_from_a_page_still_on_its_way(fake_chrome, capsys):
    """#235 R2-235-2: a tab Chrome holds for a pending navigation cannot be readied before `open`, so `open` readies it
    right after Page.navigate. Unreadied, the new page starts hidden and reads a 0x0 window, a headless trait (TELLS
    A12). The crashed tab's twin is in test_hung_page.py."""
    tab, sent = Leaving(START, SLOW, commit_s=None, pending=True), []
    handle = tab.handle

    def recorded(ws, msg):
        sent.append(msg["method"])
        return handle(ws, msg)
    tab.handle = recorded
    fake_chrome(tab)
    code, out = run_abx(["open", NEXT], capsys)
    assert (code, out[0]) == (0, "ok"), out
    assert sent[sent.index("Page.navigate") + 1] == "Emulation.setFocusEmulationEnabled"


class GoingBack(Tab):
    """#334: Chrome answers Page.navigateToHistoryEntry while another navigation is pending: it drops that one and goes
    to the entry, and the page it shows answers the held calls (evidence/issues/334-back-while-loading/r1-coder/repro/
    spike_back.txt, cases L, T and H). The entry ids are those of the history `Tab.reply` sends."""

    def handle(self, ws, msg):
        if msg.get("method") != "Page.navigateToHistoryEntry":
            return super().handle(ws, msg)
        self.ws, self.to = ws, {1: SLOW, 2: NEXT}[msg["params"]["entryId"]]
        with self.lock:
            self.held = self.held or []
        self.commit()
        self.reply(msg)


def test_back_leaves_a_page_whose_site_never_answers_for_the_entry_before_the_one_chrome_shows(fake_chrome, capsys):
    """The tab shows NEXT (history entry 2, current) while a navigation to START never commits. Chrome's history still
    marks NEXT current, so back goes to entry 1, as Chrome's Back button does. Main exits 1 `the page is still loading`
    without navigating."""
    fake_chrome(GoingBack(NEXT, START, commit_s=None, pending=True))
    code, out = run_abx(["back"], capsys)
    assert (code, out[0]) == (0, "ok"), out
    assert f"url={SLOW} title=Slow page" in out


def test_back_turns_focus_emulation_on_right_after_going_back_from_a_page_still_on_its_way(fake_chrome, capsys):
    """As `open` does after Page.navigate: unreadied, the page back shows starts hidden and reads a 0x0 window, a
    headless trait (TELLS A12)."""
    tab, sent = GoingBack(NEXT, START, commit_s=None, pending=True), []
    handle = tab.handle

    def recorded(ws, msg):
        sent.append(msg["method"])
        return handle(ws, msg)
    tab.handle = recorded
    fake_chrome(tab)
    code, out = run_abx(["back"], capsys)
    assert (code, out[0]) == (0, "ok"), out
    assert sent[sent.index("Page.navigateToHistoryEntry") + 1] == "Emulation.setFocusEmulationEnabled"
