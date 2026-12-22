"""#351: `abx forward` loads the next page in the tab's history, as Cmd+] does, with the call `back` uses, paced on that
page's site as `back` is (#275). At the newest entry it exits 1 and sends nothing. A "Leave site?" it raises is handed
to the user, as `back` does (#284). Drives cli.main with a fake browser; no Chrome needed."""
import json
import re
import time

import pytest

from abx import chrome, cli

A, B, C, D = "http://a.test/", "http://b.test/", "http://c.test/", "http://d.test/"


class Browser:
    """The browser connection and the agent's tab "T". Its history is `urls`, at entry `at` (entry ids 100, 101, ...).
    Page.navigateToHistoryEntry loads the entry it names; leaving a page in `guarded` raises "Leave site?" while the
    call waits, as Chrome does, and the page stays unless it is accepted. `sent` lists every CDP method received."""

    def __init__(self, urls, at, guarded=()):
        self.urls, self.at, self.guarded = list(urls), at, guarded
        self.handlers, self.sent, self.answers = {}, [], []

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        self.sent.append((method, params))
        if method == "Target.getTargets":
            return {"targetInfos": [{"targetId": "T", "type": "page", "url": self.urls[self.at]}]}
        if method == "Page.getNavigationHistory":
            return {"currentIndex": self.at, "entries": [{"id": 100 + i, "url": u} for i, u in enumerate(self.urls)]}
        if method == "Page.navigateToHistoryEntry":
            if self.urls[self.at] in self.guarded:
                await self.handlers["Page.javascriptDialogOpening"](
                    {"url": self.urls[self.at], "frameId": "F", "message": "", "type": "beforeunload",
                     "hasBrowserHandler": True, "defaultPrompt": ""}, session_id)
                if not self.answers[-1]:
                    return {}
            self.at = params["entryId"] - 100
        return {}

    async def post(self, method, params=None, *, session_id=None):
        if method == "Page.handleJavaScriptDialog":
            self.answers.append(params["accept"])

    async def attach(self, target_id):
        return "S"

    async def close(self):
        pass

    def methods(self):
        return [m for m, _ in self.sent]


class Tab:
    def __init__(self, cdp, target_id, session_id, mouse=None):
        self.cdp, self.target_id, self.sid, self.mouse = cdp, target_id, session_id, mouse

    async def send(self, method, params=None, **kw):
        return await self.cdp.send(method, params, session_id=self.sid, **kw)

    async def read(self, expr, default, wait=5.0):
        return default

    async def location(self):
        return [self.cdp.urls[self.cdp.at], "Page"]

    async def settle(self, max_s=10.0, nav_s=0.0):
        return True

    async def challenge(self):
        return None

    async def screenshot(self, path):
        return str(path)


@pytest.fixture
def home(monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "Tab", Tab)
    monkeypatch.setattr(chrome, "ensure", lambda *a: "ws://127.0.0.1:1/devtools/browser/fake")
    monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
    monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)
    monkeypatch.setattr(cli.human, "dialog_ms", lambda chars, rng: 0)
    monkeypatch.setattr(cli.sys, "platform", "darwin")
    for name in ("ABX_PROFILE", "ABX_PROFILE_NAME", "ABX_AGENT", "ABX_PACE", "ABX_MAX_WAIT"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("ABX_HOME", str(tmp_path))
    monkeypatch.setenv("ABX_PORT", "9")
    (tmp_path / "agents").mkdir()
    (tmp_path / "agents" / "main.json").write_text(json.dumps({"targetId": "T"}))
    return tmp_path


def run_abx(argv, browser, monkeypatch, capsys):
    async def connect(url, **kw):
        return browser

    monkeypatch.setattr(cli.CDP, "connect", staticmethod(connect))
    with pytest.raises(SystemExit) as e:
        cli.main(argv)
    return e.value.code, capsys.readouterr().out.splitlines()


def test_forward_loads_the_next_page_in_the_tab(home, monkeypatch, capsys):
    """a, b, c, then `back` to b: `forward` loads c, the entry after the current one."""
    browser = Browser([A, B, C], at=1)
    code, out = run_abx(["forward"], browser, monkeypatch, capsys)

    assert (code, out[0]) == (0, "ok"), out
    assert out[-1] == f"url={C} title=Page"
    assert [p for m, p in browser.sent if m == "Page.navigateToHistoryEntry"] == [{"entryId": 102}]
    assert browser.at == 2


def test_forward_at_the_newest_page_exits_1_and_sends_nothing(home, monkeypatch, capsys):
    browser = Browser([A, B], at=1)
    code, out = run_abx(["forward"], browser, monkeypatch, capsys)

    assert (code, out[0]) == (1, "error: no next page in this tab"), out
    assert not any(line.startswith("url=") for line in out)
    assert set(browser.methods()) <= {"Target.getTargets", "Page.getNavigationHistory"}  # read only: no act began
    assert not (home / "pacing.json").exists()  # no pacing turn taken
    assert browser.at == 1


def hold(home, domain, seconds=3600):
    (home / "pacing.json").write_text(json.dumps({"next": {domain: time.time() + seconds}, "backoff": {domain: 5}}))
    return json.loads((home / "pacing.json").read_text())


def test_forward_into_a_site_held_over_the_limit_is_refused_and_names_it(home, monkeypatch, capsys):
    """Going forward to a held site is an act there, as going `back` to it is (#275): refused at once, nothing sent."""
    held = hold(home, "c.test")
    browser = Browser([A, C], at=0)
    code, out = run_abx(["forward"], browser, monkeypatch, capsys)

    assert code == 1
    assert re.fullmatch(r"error: paced: next act on c\.test allowed in 3(599|600)s "
                        r"\(backoff after HTTP 429/503\); not waiting", out[0]), out
    assert "Page.navigateToHistoryEntry" not in browser.methods()
    assert json.loads((home / "pacing.json").read_text()) == held


def test_forward_out_of_a_held_site_loads_the_free_one_at_once_and_keeps_the_hold(home, monkeypatch, capsys):
    """Leaving a site sends it nothing: `forward` paces on the page it loads, not on the one it leaves."""
    held = hold(home, "a.test")
    browser = Browser([A, C], at=0)
    code, out = run_abx(["forward"], browser, monkeypatch, capsys)

    st = json.loads((home / "pacing.json").read_text())
    assert (code, out[0]) == (0, "ok"), out
    assert out[-1] == f"url={C} title=Page"
    assert st["next"]["a.test"] == held["next"]["a.test"] and st["backoff"] == {"a.test": 5}


def test_forward_from_a_page_that_asks_before_leaving_hands_off_to_the_user(home, monkeypatch, capsys):
    browser = Browser([A, B], at=0, guarded={A})
    code, out = run_abx(["forward"], browser, monkeypatch, capsys)

    assert code == 3, out
    assert out[0].startswith('error: this page asks before leaving ("Leave site?")') and "ask the user" in out[0], out
    assert 'dialog: beforeunload "" -> dismissed' in out
    assert "ok" not in out and not any(line.startswith("url=") for line in out)
    assert browser.answers == [False] and browser.at == 0


def test_forward_with_dialog_accept_leaves_a_page_that_asks_before_leaving(home, monkeypatch, capsys):
    browser = Browser([A, B], at=0, guarded={A})
    code, out = run_abx(["forward", "--dialog", "accept"], browser, monkeypatch, capsys)

    assert (code, out[0]) == (0, "ok"), out
    assert 'dialog: beforeunload "" -> accepted' in out
    assert out[-1] == f"url={B} title=Page"
    assert browser.answers == [True]


@pytest.mark.parametrize("argv, before, after, error", [
    (["forward"], ([A, B, C], 1), ([A, B, D], 2), "error: no next page in this tab"),  # b navigated to d
    (["back"], ([A, B], 1), ([A, B], 0), "error: no previous page in this tab"),  # the page went back itself
], ids=["forward", "back"])
def test_no_entry_left_that_way_after_the_pacing_wait_loads_nothing(home, monkeypatch, capsys, argv, before, after,
                                                                    error):
    """The entry is read again after the pacing wait (R106-1). A page that navigates meanwhile drops the entries after
    it, and one that goes back on its own can reach the oldest: then there is no entry to load, and abx loads none
    rather than another one."""
    browser = Browser(*before)

    def page_moves(self, domain):
        browser.urls, browser.at = after
        return 0.0
    monkeypatch.setattr(cli.pace.Pacer, "before", page_moves)
    code, out = run_abx(argv, browser, monkeypatch, capsys)

    assert (code, out[0]) == (1, error), out
    assert "Page.navigateToHistoryEntry" not in browser.methods()
    assert browser.at == after[1]
