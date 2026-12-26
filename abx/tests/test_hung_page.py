"""#185: a page that stops answering (a JS dialog abx did not open, or a hung page) must end the command with the exit-3
hand-off SKILL.md tells agents to stop on, and the action log must keep only the length of what was typed. Drives
cli.main against a fake Chrome on a local websocket: the browser answers, the page's session never does, and the real
CDP client times out. No Chrome needed."""
import functools
import json
import threading

import pytest
from websockets.sync.server import serve

from abx import chrome, cli
from abx.page import SETTLE_JS

BROWSER = {"Target.getTargets": {"targetInfos": [{"targetId": "T", "type": "page", "url": "http://127.0.0.1/"}]},
           "Target.attachToTarget": {"sessionId": "S"}}
PAGE = None  # #289: the PageSession that answers the page's session; with none it never answers
URL = "http://127.0.0.1:8771/index.html?tag=after"


class PageSession:
    """#289: the agent's tab as Chrome 158 answers a fresh session on it, measured in
    evidence/issues/289-crashed-tab-open/r1-coder/repro/spike_methods.txt and spike_shot.txt. The browser answers
    Page.getNavigationHistory and Page.navigate, and a navigation loads a new document even in a crashed tab, closing
    any JS dialog left open. Until then nothing in the page answers, but the browser refuses a crashed tab's
    screenshot at once. After a navigation the new document answers as a plain page."""

    def __init__(self, crashed):
        self.crashed, self.url, self.sent = crashed, None, []
        self.age = 0.0

    def answer(self, msg):
        method, params = msg["method"], msg.get("params", {})
        self.sent.append(method)
        if method == "Page.getNavigationHistory":
            return {"result": {"currentIndex": 0, "entries": [{"id": 1, "url": "http://127.0.0.1/"}]}}
        if method == "Page.navigate":
            self.url = params["url"]
            return {"result": {"frameId": "T", "loaderId": "L"}}
        if self.url is None:
            if self.crashed and method == "Page.captureScreenshot":
                return {"error": {"code": -32603, "message": "Internal error"}}
            return None
        if method == "Page.createIsolatedWorld":
            return {"result": {"executionContextId": 1}}
        if method != "Runtime.evaluate":
            return {"result": {}}
        if params["expression"] == cli.AGE_JS:
            return {"result": {"result": {"value": self.age}}}
        value = {cli.DOC_JS: [2.0, 200], SETTLE_JS: [self.url, 4, "complete", 0],
                 "[location.href, document.title]": [self.url, "Probe"]}.get(params["expression"], ["Probe", []])
        return {"result": {"result": {"value": value}}}


@pytest.fixture
def hung_page(monkeypatch, tmp_path):
    def handler(ws):
        for raw in ws:
            msg = json.loads(raw)
            if "sessionId" not in msg:
                ws.send(json.dumps({"id": msg["id"], "result": BROWSER.get(msg["method"], {})}))
            elif PAGE and (reply := PAGE.answer(msg)):
                ws.send(json.dumps({"id": msg["id"], "sessionId": msg["sessionId"], **reply}))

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
        (tmp_path / "agents" / "shopper.json").write_text(json.dumps({"targetId": "T", "snapshot": {"targetId": "T"}}))
        yield tmp_path


def run_abx(argv, capsys):
    with pytest.raises(SystemExit) as e:
        cli.main(argv)
    return e.value.code, capsys.readouterr().out.splitlines()


def test_hung_page_hands_off_with_exit_3(hung_page, capsys):
    code, out = run_abx(["snapshot"], capsys)
    assert code == 3
    assert out[0].startswith("error: page not responding (JS dialog open, or page hung)")
    assert '"shopper" window' in out[0]


def test_typed_text_stays_out_of_the_action_log(hung_page, capsys):
    run_abx(["type", "e12", "hunter2 pw"], capsys)
    log = next(hung_page.glob("runs/*/actions.jsonl")).read_text()
    assert "hunter2" not in log
    (row,) = map(json.loads, log.splitlines())
    assert row["args"]["text"] == "<10 chars>"


@pytest.fixture
def crashed_tab(hung_page, monkeypatch):
    monkeypatch.setitem(globals(), "PAGE", PageSession(crashed=True))
    return PAGE


@pytest.fixture
def dialog_tab(hung_page, monkeypatch):
    monkeypatch.setitem(globals(), "PAGE", PageSession(crashed=False))
    return PAGE


def test_open_loads_the_url_in_a_crashed_tab(crashed_tab, capsys):
    code, out = run_abx(["open", URL], capsys)
    assert (code, out[0]) == (0, "ok")
    assert f"url={URL} title=Probe" in out


def test_a_command_on_a_crashed_tab_says_so_and_that_open_reloads_it(crashed_tab, capsys):
    code, out = run_abx(["snapshot"], capsys)
    assert code == 1
    assert out[0].startswith('error: the tab crashed ("Aw, Snap!")')
    assert "abx open" in out[0]
    assert "Page.navigate" not in crashed_tab.sent


def test_open_hands_off_a_tab_a_js_dialog_holds_and_leaves_the_dialog_up(dialog_tab, capsys):
    code, out = run_abx(["open", URL], capsys)
    assert code == 3
    assert out[0].startswith("error: page not responding (JS dialog open, or page hung)")
    assert "Page.navigate" not in dialog_tab.sent


def test_open_in_a_crashed_tab_turns_focus_emulation_on_right_after_navigating(crashed_tab, capsys):
    """Without it the new document starts hidden and reads a 0x0 window, a headless trait (TELLS A12;
    evidence/issues/289-crashed-tab-open/r1-coder/repro/spike_outer.txt)."""
    run_abx(["open", URL], capsys)
    navigated = crashed_tab.sent.index("Page.navigate")
    assert crashed_tab.sent[navigated + 1] == "Emulation.setFocusEmulationEnabled"


def test_open_judges_a_tab_a_js_dialog_holds_with_one_screenshot(dialog_tab, capsys):
    """#235 R235-1: each judgment waits 1 s for a screenshot the held page never sends; `open` sent three
    (evidence/issues/235-slow-page-not-hung/r1-review/probe-count.txt)."""
    code, _ = run_abx(["open", URL], capsys)
    assert code == 3
    assert dialog_tab.sent.count("Page.captureScreenshot") == 1


def test_a_command_judges_a_crashed_tab_with_one_screenshot(crashed_tab, capsys):
    code, out = run_abx(["snapshot"], capsys)
    assert code == 1
    assert out[0].startswith('error: the tab crashed ("Aw, Snap!")')
    assert crashed_tab.sent.count("Page.captureScreenshot") == 1


class CrashedWithHistory(PageSession):
    """#334: a crashed tab with a previous page. The browser answers Page.navigateToHistoryEntry and goes back, as it
    does Page.navigate (evidence/issues/334-back-while-loading/r1-coder/repro/spike_back.txt, case K)."""

    def answer(self, msg):
        if msg["method"] == "Page.getNavigationHistory":
            self.sent.append(msg["method"])
            return {"result": {"currentIndex": 1,
                               "entries": [{"id": 1, "url": URL}, {"id": 2, "url": "http://127.0.0.1/"}]}}
        if msg["method"] == "Page.navigateToHistoryEntry":
            self.sent.append(msg["method"])
            self.url = {1: URL}[msg["params"]["entryId"]]
            return {"result": {}}
        return super().answer(msg)


def test_back_goes_back_in_a_crashed_tab(hung_page, monkeypatch, capsys):
    monkeypatch.setitem(globals(), "PAGE", CrashedWithHistory(crashed=True))
    code, out = run_abx(["back"], capsys)
    assert (code, out[0]) == (0, "ok"), out
    assert f"url={URL} title=Probe" in out


class BackToAPacedSite(PageSession):
    """V334-1: a tab still loading or crashed on busy.test, after a page of shop.test, a site abx paces (it never paces
    127.0.0.1). While it holds a loading tab's calls, Chrome answers its screenshot (#235). `age` is what the page
    `back` lands on reads on its own clock: a minute when the back/forward cache restores it, since it began before the
    command, and 0 when the site sends it again (evidence/issues/334-back-while-loading/rf1-coder/repro/)."""

    def __init__(self, crashed, age):
        super().__init__(crashed)
        self.age = age

    def answer(self, msg):
        method = msg["method"]
        if method == "Page.getNavigationHistory":
            return {"result": {"currentIndex": 1, "entries": [{"id": 1, "url": "http://shop.test/list"},
                                                               {"id": 2, "url": "http://busy.test/x"}]}}
        if method == "Page.navigateToHistoryEntry":
            self.url = "http://shop.test/list"
            return {"result": {}}
        if method == "Page.captureScreenshot" and self.url is None and not self.crashed:
            return {"result": {"data": ""}}
        return super().answer(msg)


@pytest.mark.parametrize("crashed", [False, True], ids=["loading", "crashed"])
@pytest.mark.parametrize("age, streak", [(60_000.0, {"shop.test": 1}), (0.0, {})], ids=["restored", "sent"])
def test_back_from_a_tab_still_loading_or_crashed_ends_a_backoff_streak_only_on_a_page_the_site_sent(
        hung_page, monkeypatch, capsys, crashed, age, streak):
    """shop.test answered 429 once (streak 1). A page the back/forward cache restores sent nothing, so the streak stays
    and the next 429 there waits twice as long. A page the site sends again is its 200, which ends the streak."""
    (hung_page / "pacing.json").write_text(json.dumps({"backoff": {"shop.test": 1}}))
    monkeypatch.setitem(globals(), "PAGE", BackToAPacedSite(crashed, age))
    code, out = run_abx(["back"], capsys)
    assert (code, out[0]) == (0, "ok"), out
    assert "url=http://shop.test/list title=Probe" in out
    assert json.loads((hung_page / "pacing.json").read_text())["backoff"] == streak
