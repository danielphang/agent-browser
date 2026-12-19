"""#34: a tab the page opens while a non-act command runs (e.g. `click`, then `wait --text …`) is adopted by the next
command, like a tab opened after a command returned (#4 S4). Drives the real cli.Run.attach()/close() with a fake
browser connection; no Chrome needed."""
import asyncio
import json
import time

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


class Browser:
    """#350: a Chrome with these page targets for `abx tabs`. Every call gets them back, and each method sent is
    recorded."""

    def __init__(self, pages):
        self.pages, self.handlers, self.sent = pages, {}, []

    async def send(self, method, params=None, **kw):
        self.sent.append(method)
        return {"targetInfos": list(self.pages)}

    async def attach(self, tid):
        self.sent.append("Target.attachToTarget")
        return "S-" + tid

    async def close(self):
        pass


def titled(tid, opener=None):
    return dict(page(tid, opener), title=f"Title {tid}")


@pytest.fixture
def tabs(monkeypatch, tmp_path):
    """`abx tabs` as cli.main runs it, in an agent window now on tab `current`, with every page in `pages` already
    known (none is adopted as new): (output lines, exit code, the fake browser)."""
    def run_tabs(pages, current, **env):
        browser = Browser(pages)

        async def connect(url, **kw):
            return browser
        monkeypatch.setattr(chrome, "ensure", lambda port, profile: "ws://fake")
        monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
        monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)
        monkeypatch.setattr(cli.CDP, "connect", connect)
        (tmp_path / "agents").mkdir(exist_ok=True)
        (tmp_path / "agents" / "main.json").write_text(
            json.dumps({"targetId": current, "seen": [p["targetId"] for p in pages]}))
        run = cli.Run(cli.parser().parse_args(["tabs"]), {"ABX_HOME": str(tmp_path), "ABX_PORT": "9399", **env})

        async def go():
            try:
                return await run.main()
            finally:
                await run.close()
        lines, code = asyncio.run(go())
        return lines, code, browser
    return run_tabs


CHAIN = [titled("R"), titled("B", opener="R"), titled("C", opener="B"),
         titled("users"), titled("other-agent"), titled("other-agent-child", opener="other-agent")]


@pytest.mark.parametrize("current, closed, want", [
    ("C", [], ["- http://x/R · Title R", "  - http://x/B · Title B", "    - http://x/C · Title C (current)"]),
    ("B", ["C"], ["- http://x/R · Title R", "  - http://x/B · Title B (current)"]),
    ("R", ["B", "C"], ["- http://x/R · Title R (current)"]),
], ids=["three deep", "after back closed the third", "the agent window alone"])
def test_tabs_lists_the_chain_root_first_with_the_current_tab_marked(tabs, current, closed, want):
    lines, code, _ = tabs([t for t in CHAIN if t["targetId"] not in closed], current)
    assert (lines, code) == (["ok", *want], 0)


def test_tabs_lists_the_tabs_a_chain_tab_opened_under_it_and_no_other(tabs):
    """A results list L opened three hotels; the agent is in H2, which opened P (abx did not adopt it). H1a was opened by
    H1, a tab off the chain, and U by nobody: neither is listed."""
    pages = [titled("L"), titled("H1", opener="L"), titled("H1a", opener="H1"), titled("H2", opener="L"),
             titled("H3", opener="L"), titled("U"), titled("P", opener="H2")]
    lines, code, _ = tabs(pages, "H2")
    assert (lines, code) == (["ok", "- http://x/L · Title L", "  - http://x/H1 · Title H1",
                              "  - http://x/H2 · Title H2 (current)", "    - http://x/P · Title P",
                              "  - http://x/H3 · Title H3"], 0)


def test_tabs_is_not_paced_and_sends_nothing_to_any_page(tabs, tmp_path):
    """The current site is held for an hour and no pacing wait is allowed (an act there would refuse): `tabs` still
    answers, leaves pacing.json as it was, and sends Chrome nothing but the target list and the session attach every
    command makes."""
    held = json.dumps({"next": {"x": time.time() + 3600}})
    (tmp_path / "pacing.json").write_text(held)
    lines, code, browser = tabs(CHAIN, "C", ABX_MAX_WAIT="0")
    assert (lines[0], code) == ("ok", 0)
    assert (tmp_path / "pacing.json").read_text() == held
    assert set(browser.sent) == {"Target.getTargets", "Target.attachToTarget"}
