"""#34: a tab the page opens while a non-act command runs (e.g. `click`, then `wait --text …`) is adopted by the next
command, like a tab opened after a command returned (#4 S4). Drives the real cli.Run.attach()/close() with a fake
browser connection; no Chrome needed."""
import asyncio
import json

import pytest

from abx import chrome, cli


class FakeCDP:
    def __init__(self, pages):
        self.pages = pages

    async def send(self, method, params=None, **kw):
        assert method == "Target.getTargets"
        return {"targetInfos": list(self.pages)}

    async def attach(self, tid):
        return "S-" + tid

    async def close(self):
        pass


class FakeTab:
    def __init__(self, cdp, tid, sid, mouse=None):
        self.target_id, self.mouse = tid, mouse

    async def location(self):
        return f"http://x/{self.target_id}", self.target_id


def page(tid, opener=None):
    return {"targetId": tid, "type": "page", "url": f"http://x/{tid}", "openerId": opener}


@pytest.fixture
def home(monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "Tab", FakeTab)
    monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)
    monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
    (tmp_path / "agents").mkdir()
    (tmp_path / "agents" / "main.json").write_text(json.dumps({"targetId": "A", "seen": ["A"]}))
    return tmp_path


def command(home, argv, pages):
    run = cli.Run(cli.parser().parse_args(argv), {"ABX_HOME": str(home)})
    run.state = json.loads(run.state_path.read_text())
    run.cdp = FakeCDP(pages)
    asyncio.run(run.attach())
    return run


@pytest.mark.parametrize("argv", [["wait", "--text", "Done"], ["snapshot"], ["text"]])
def test_tab_opened_during_a_non_act_command_is_adopted_next(home, argv):
    pages = [page("A")]
    run = command(home, argv, pages)
    assert run.tab.target_id == "A"
    pages.append(page("B", opener="A"))  # the page opens a tab while the command runs
    asyncio.run(run.close())

    nxt = command(home, ["snapshot"], pages)
    assert nxt.tab.target_id == "B"
    assert nxt.lines == ["new tab: http://x/B"]


def test_adopted_tab_and_known_tabs_are_not_adopted_again(home):
    """The tab the command ends on, and tabs known at its start, stay known: no `new tab:` on the next command."""
    pages = [page("A"), page("U")]  # U: a tab abx already knew about (e.g. the user's), never ours to adopt
    run = command(home, ["snapshot"], pages)
    pages.append(page("B", opener="A"))
    asyncio.run(run.switch_to("B"))  # e.g. act() adopted B
    asyncio.run(run.close())

    nxt = command(home, ["snapshot"], pages)
    assert nxt.tab.target_id == "B" and nxt.lines == []
    assert set(json.loads(nxt.state_path.read_text())["seen"]) >= {"A", "U", "B"}


class NewWindowCDP(FakeCDP):
    """Also opens a new agent window on Target.createTarget, and records each method sent."""

    def __init__(self, pages):
        super().__init__(pages)
        self.methods = []

    async def send(self, method, params=None, **kw):
        self.methods.append(method)
        if method == "Target.createTarget":
            self.pages.append(page("NEW"))
            return {"targetId": "NEW"}
        return await super().send(method, params, **kw)


def step(home, pages):
    """One `snapshot` command's tab handling against `pages`: attach, then close (which saves the agent state)."""
    run = cli.Run(cli.parser().parse_args(["snapshot"]), {"ABX_HOME": str(home)})
    run.state = json.loads(run.state_path.read_text())
    run.cdp = NewWindowCDP(pages)
    asyncio.run(run.attach())
    asyncio.run(run.close())
    return run


def test_tab_closed_since_the_last_command_continues_in_its_opener(home):
    """#146: the agent's tab closed between commands (its page called window.close() late, or the user chose "Leave"
    after a "Leave site?" hand-off). The next command continues in the tab that opened it, not in a new window."""
    pages = [page("A")]
    step(home, pages)
    pages.append(page("B", opener="A"))
    assert step(home, pages).lines == ["new tab: http://x/B"]
    del pages[1]  # B closes itself before the next command

    run = step(home, pages)
    assert run.tab.target_id == "A"
    assert run.lines == ["closed tab: http://x/B"]
    assert "Target.createTarget" not in run.cdp.methods
    nxt = step(home, pages)
    assert nxt.tab.target_id == "A" and nxt.lines == []


def test_tab_closed_with_its_opener_gone_too_opens_a_new_window(home):
    pages = [page("A")]
    step(home, pages)
    pages.append(page("B", opener="A"))
    step(home, pages)
    pages[:] = [page("U")]  # both closed; U is a tab the agent never used

    run = step(home, pages)
    assert run.tab.target_id == "NEW" and "Target.createTarget" in run.cdp.methods
    assert not any(line.startswith("closed tab:") for line in run.lines)


def test_tabs_closing_one_by_one_go_back_up_the_chain_of_openers(home):
    """A opened B and B opened C: C closing continues in B, then B closing continues in A."""
    pages = [page("A")]
    step(home, pages)
    pages.append(page("B", opener="A"))
    step(home, pages)
    pages.append(page("C", opener="B"))
    assert step(home, pages).tab.target_id == "C"

    del pages[2]
    run = step(home, pages)
    assert run.tab.target_id == "B" and run.lines == ["closed tab: http://x/C"]
    del pages[1]
    run = step(home, pages)
    assert run.tab.target_id == "A" and run.lines == ["closed tab: http://x/B"]
    assert "Target.createTarget" not in run.cdp.methods
