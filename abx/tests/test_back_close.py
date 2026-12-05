"""#106: `abx back` in an adopted tab with no previous page closes it (like Cmd+W) and continues in the tab that opened
it. Drives the real cli.Run.attach()/cmd_back()/close() with a fake browser connection; no Chrome needed."""
import asyncio
import json

import pytest

from abx import chrome, cli


class FakeCDP:
    def __init__(self, pages):
        self.pages, self.calls = pages, []

    async def send(self, method, params=None, *, session_id=None, **kw):
        self.calls.append((method, params, session_id))
        if method == "Target.getTargets":
            return {"targetInfos": list(self.pages)}
        if method == "Target.closeTarget":
            self.pages[:] = [p for p in self.pages if p["targetId"] != params["targetId"]]
            return {"success": True}
        return {}

    async def attach(self, tid):
        return "S-" + tid

    async def close(self):
        pass

    def sent(self, method):
        return [(p, s) for m, p, s in self.calls if m == method]


class FakeTab:
    history = {}  # targetId -> currentIndex of its navigation history
    visible = {}  # targetId -> document.visibilityState

    def __init__(self, cdp, tid, sid, mouse=None):
        self.cdp, self.target_id, self.sid, self.mouse = cdp, tid, sid, mouse

    async def send(self, method, params=None, **kw):
        if method == "Page.getNavigationHistory":
            i = self.history[self.target_id]
            return {"currentIndex": i, "entries": [{"id": n, "url": f"http://x/{self.target_id}/{n}"}
                                                   for n in range(i + 1)]}
        return await self.cdp.send(method, params, session_id=self.sid, **kw)

    async def read(self, expr, default, wait=5.0):
        if "visibilityState" in expr:
            return self.visible.get(self.target_id, "visible")
        return default

    async def location(self):
        return [f"http://x/{self.target_id}", f"title {self.target_id}"]

    async def settle(self, max_s=10.0, nav_s=0.0):
        return True

    async def challenge(self):
        return None

    async def screenshot(self, path):
        return path


def page(tid, opener=None):
    return {"targetId": tid, "type": "page", "url": f"http://x/{tid}", "openerId": opener}


@pytest.fixture
def home(monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "Tab", FakeTab)
    monkeypatch.setattr(FakeTab, "history", {})
    monkeypatch.setattr(FakeTab, "visible", {})
    monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)
    monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
    (tmp_path / "agents").mkdir()
    return tmp_path


def back(home, current, pages):
    """Run `abx back` with the agent on `current`; returns (run, exit line 1 or the error, cdp)."""
    (home / "agents" / "main.json").write_text(json.dumps({"targetId": current, "seen": [p["targetId"] for p in pages]}))
    run = cli.Run(cli.parser().parse_args(["back"]), {"ABX_HOME": str(home), "ABX_PACE": "0"})
    run.state = json.loads(run.state_path.read_text())
    run.cdp = cdp = FakeCDP(pages)

    async def go():
        await run.attach()
        try:
            await run.cmd_back()
            return "ok"
        except cli.Fail as e:
            return f"error: {e}"
        finally:
            await run.close()
    return run, asyncio.run(go()), cdp


def test_back_with_no_history_closes_the_adopted_tab_and_continues_in_its_opener(home):
    pages = [page("A"), page("B", opener="A")]
    FakeTab.history = {"A": 2, "B": 0}
    run, line1, cdp = back(home, "B", pages)

    assert line1 == "ok"
    assert cdp.sent("Target.closeTarget") == [({"targetId": "B"}, None)]  # browser-level, not on the tab's session
    assert not cdp.sent("Page.navigateToHistoryEntry")
    assert run.tab.target_id == "A"
    assert "closed tab: http://x/B" in run.lines
    assert run.lines[-1] == "url=http://x/A title=title A"
    assert json.loads(run.state_path.read_text())["targetId"] == "A"


def test_next_command_after_closing_stays_in_the_opener(home):
    pages = [page("A"), page("B", opener="A")]
    FakeTab.history = {"A": 2, "B": 0}
    back(home, "B", pages)

    nxt = cli.Run(cli.parser().parse_args(["snapshot"]), {"ABX_HOME": str(home)})
    nxt.state = json.loads(nxt.state_path.read_text())
    nxt.cdp = FakeCDP(pages)
    asyncio.run(nxt.attach())
    assert nxt.tab.target_id == "A" and nxt.lines == []  # no new window, no `new tab:`


def test_back_with_history_navigates_in_the_tab_and_closes_nothing(home):
    pages = [page("A"), page("B", opener="A")]
    FakeTab.history = {"A": 2, "B": 1}
    run, line1, cdp = back(home, "B", pages)

    assert line1 == "ok"
    assert cdp.sent("Page.navigateToHistoryEntry") == [({"entryId": 0}, "S-B")]
    assert not cdp.sent("Target.closeTarget")
    assert run.tab.target_id == "B"


@pytest.mark.parametrize("pages", [
    [page("A")],                      # the agent's own window: no opener
    [page("B", opener="GONE")],       # its opener was closed
    [page("B", opener="A"), {"targetId": "A", "type": "iframe", "url": "http://x/A", "openerId": None}],  # not a page
], ids=["no-opener", "opener-gone", "opener-not-a-page"])
def test_back_with_no_history_and_no_open_opener_refuses_and_closes_nothing(home, pages):
    current = pages[0]["targetId"]
    FakeTab.history = {current: 0}
    run, line1, cdp = back(home, current, pages)

    assert line1 == "error: no previous page in this tab"
    assert not cdp.sent("Target.closeTarget")
    assert run.tab.target_id == current
    assert json.loads(run.state_path.read_text())["targetId"] == current


def test_opener_reported_hidden_after_the_close_still_continues_there(home):
    """visibilityState is no signal for "Chrome shows another tab": an occluded window (locked screen, covered window)
    reports hidden and focus emulation reports visible (r1-coder/spike-visibility-NOTE.md). So no check on it."""
    pages = [page("A"), page("B", opener="A"), page("C", opener="A")]
    FakeTab.history = {"A": 2, "B": 0}
    FakeTab.visible = {"A": "hidden"}
    run, line1, cdp = back(home, "B", pages)

    assert line1 == "ok"
    assert cdp.sent("Target.closeTarget") == [({"targetId": "B"}, None)]
    assert run.lines[-1] == "url=http://x/A title=title A"
    assert json.loads(run.state_path.read_text())["targetId"] == "A"  # never left pointing at the closed tab
