"""#284: a "Leave site?" that an act's navigation raises (`back` through history, `open`) keeps the page, and leaving
would drop what it holds (a form the user typed into), so the act hands it to the user: exit 3, never `ok`, and no
hint that steers the agent to rerun with `--dialog accept`. Drives cli.main with a fake browser whose navigation
raises `beforeunload` the way Chrome does (the event arrives while the navigation call waits). No Chrome needed."""
import json

import pytest

from abx import chrome, cli

GUARD, PREV, NEXT = "http://shop.test/booking", "http://shop.test/search", "http://shop.test/next"
LEAVE = {"url": GUARD, "frameId": "F", "message": "", "type": "beforeunload", "hasBrowserHandler": True,
         "defaultPrompt": ""}


class GuardedPage:
    """The browser connection and the agent's tab "T" on a page whose beforeunload asks "Leave site?"."""

    def __init__(self):
        self.url, self.handlers, self.answers = GUARD, {}, []

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        if method == "Target.getTargets":
            return {"targetInfos": [{"targetId": "T", "type": "page", "url": self.url}]}
        if method == "Page.getNavigationHistory":
            return {"currentIndex": 1, "entries": [{"id": 1, "url": PREV}, {"id": 2, "url": GUARD}]}
        if method in ("Page.navigate", "Page.navigateToHistoryEntry"):
            await self.handlers["Page.javascriptDialogOpening"](LEAVE, session_id)
            if self.answers[-1:] == [True]:
                self.url = params.get("url", PREV)
            elif method == "Page.navigate":
                return {"frameId": "F", "loaderId": "L", "errorText": "net::ERR_ABORTED"}
        return {}

    async def post(self, method, params=None, *, session_id=None):
        if method == "Page.handleJavaScriptDialog":
            self.answers.append(params["accept"])

    async def attach(self, target_id):
        return "S"

    async def close(self):
        pass


class Tab:
    def __init__(self, cdp, target_id, session_id, mouse=None):
        self.cdp, self.target_id, self.sid, self.mouse = cdp, target_id, session_id, mouse

    async def send(self, method, params=None, **kw):
        return await self.cdp.send(method, params, session_id=self.sid, **kw)

    async def read(self, expr, default, wait=5.0):
        return default

    async def location(self):
        return [self.cdp.url, "Booking"]

    async def settle(self, max_s=10.0, nav_s=0.0):
        return True

    async def challenge(self):
        return None

    async def screenshot(self, path):
        return str(path)


@pytest.fixture
def page(monkeypatch, tmp_path):
    fake = GuardedPage()

    async def connect(url, **kw):
        return fake

    monkeypatch.setattr(cli.CDP, "connect", staticmethod(connect))
    monkeypatch.setattr(cli, "Tab", Tab)
    monkeypatch.setattr(chrome, "ensure", lambda *a: "ws://127.0.0.1:1/devtools/browser/fake")
    monkeypatch.setattr(chrome, "user_data_dir", lambda port: None)
    monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
    monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)
    monkeypatch.setattr(cli.human, "dialog_ms", lambda chars, rng: 0)
    monkeypatch.setattr(cli.sys, "platform", "darwin")
    for name in ("ABX_PROFILE",):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("ABX_HOME", str(tmp_path))
    monkeypatch.setenv("ABX_PORT", "9")
    monkeypatch.setenv("ABX_PACE", "0")
    monkeypatch.setenv("ABX_AGENT", "shopper")
    (tmp_path / "agents").mkdir()
    (tmp_path / "agents" / "shopper.json").write_text(json.dumps({"targetId": "T"}))
    fake.home = tmp_path
    return fake


def run_abx(argv, capsys):
    with pytest.raises(SystemExit) as e:
        cli.main(argv)
    return e.value.code, capsys.readouterr().out.splitlines()


@pytest.mark.parametrize("argv", [["back"], ["open", NEXT]], ids=["back", "open"])
def test_leave_site_keeps_the_page_and_hands_off_to_the_user(page, capsys, argv):
    code, out = run_abx(argv, capsys)

    assert code == 3, out
    assert out[0].startswith('error: this page asks before leaving ("Leave site?")') and "ask the user" in out[0], out
    assert 'dialog: beforeunload "" -> dismissed' in out
    assert "ok" not in out and not any(line.startswith("url=") for line in out)
    assert "--dialog accept" not in "\n".join(out)
    assert page.answers == [False] and page.url == GUARD  # "Stay": the page and what it holds are kept
    assert json.loads((page.home / "agents" / "shopper.json").read_text())["targetId"] == "T"


@pytest.mark.parametrize("argv, landed", [(["back", "--dialog", "accept"], PREV),
                                          (["open", NEXT, "--dialog", "accept"], NEXT)], ids=["back", "open"])
def test_dialog_accept_still_leaves(page, capsys, argv, landed):
    code, out = run_abx(argv, capsys)

    assert code == 0 and out[0] == "ok", out
    assert 'dialog: beforeunload "" -> accepted' in out
    assert out[-1] == f"url={landed} title=Booking"
    assert page.answers == [True]


class LinkTab(Tab):
    """The fake tab with a link at every point, in focus: a click on it, or Enter, starts the navigation that asks
    "Leave site?" while the Input call waits."""

    async def viewport(self):
        return 800, 600, 0, 0

    async def click_at(self, x, y):
        await self.cdp.handlers["Page.javascriptDialogOpening"](LEAVE, self.sid)

    async def keys(self, events):
        await self.cdp.handlers["Page.javascriptDialogOpening"](LEAVE, self.sid)


@pytest.mark.parametrize("argv", [["click", "300,200"], ["press", "Enter"]], ids=["click", "press"])
def test_a_click_or_a_key_that_leaves_hands_off_as_back_and_open_do(page, capsys, monkeypatch, argv):
    """#316: SKILL.md promises the same hand-off when a click or a key makes the page ask "Leave site?"."""
    monkeypatch.setattr(cli, "Tab", LinkTab)
    test_leave_site_keeps_the_page_and_hands_off_to_the_user(page, capsys, argv)
