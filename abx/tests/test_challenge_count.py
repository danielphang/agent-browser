"""#166: a challenge counts once per document. The skill tells the agent to `snapshot` after the user's hand-off; if the
check is still showing, that look must not double the pacing multiplier again. A fake Chrome stands in for one tab, and
each command runs as cli.main runs it (Run.main, then Run.close), so the agent state file carries what one command saw
to the next."""
import asyncio

import pytest

from abx import chrome, cli, pace, page
from abx.cdp import CDPError


class FakeChrome:
    """One tab at `href` showing a block page; `doc` is its document's performance.timeOrigin, so a new value is a new
    document. Calls that need no answer get {}."""

    def __init__(self, href):
        self.href, self.title, self.doc, self.handlers = href, "Just a moment...", 1.0, {}

    async def send(self, method, params=None, **kw):
        if method == "Target.getTargets":
            return {"targetInfos": [{"targetId": "T", "type": "page", "url": self.href}]}
        if method == "Target.createTarget":
            return {"targetId": "T"}
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 7}
        if method == "Accessibility.getFullAXTree":
            return {"nodes": [{"nodeId": "1", "role": {"value": "RootWebArea"}, "name": {"value": self.title}}]}
        if method != "Runtime.evaluate":
            return {}
        if params["expression"] == cli.DOC_JS and self.doc is None:
            raise CDPError("Runtime.evaluate: Cannot find context with specified id")
        values = {cli.DOC_JS: [self.doc, 200], "[location.href, document.title]": [self.href, self.title],
                  f"[document.title, {page.FRAMES_JS}]": [self.title, []],
                  page.SETTLE_JS: [self.href, 9, "complete", 0]}
        return {"result": {"value": values.get(params["expression"])}}

    async def attach(self, target_id):
        return "S"

    async def close(self):
        pass


@pytest.fixture
def tab(monkeypatch):
    """The fake every command connects to. ABX_PORT alone (see `command`) means no profile check probes a port."""
    fake = FakeChrome("https://shop.test/")

    async def connect(url, **kw):
        return fake
    monkeypatch.setattr(chrome, "ensure", lambda port, profile: "ws://fake")
    monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
    monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)
    monkeypatch.setattr(cli.CDP, "connect", connect)
    return fake


def command(home, *argv, **env):
    """`abx <argv>`: (output lines, exit code)."""
    run = cli.Run(cli.parser().parse_args(argv), {"ABX_HOME": str(home), "ABX_PORT": "9399", **env})
    run.state_path.parent.mkdir(parents=True, exist_ok=True)

    async def go():
        try:
            return await run.main()
        finally:
            await run.close()
    return asyncio.run(go())


def handed_off(result):
    lines, code = result
    return code == 3 and any(line.startswith("challenge: block page") for line in lines)


def multiplier(home):
    return pace.Pacer(home / "pacing.json").multiplier()


def test_looking_again_at_the_same_challenge_does_not_count_it_again(tmp_path, tab):
    results = [command(tmp_path, "open", tab.href), command(tmp_path, "snapshot"), command(tmp_path, "snapshot")]
    assert all(map(handed_off, results))
    assert multiplier(tmp_path) == 2.0


def test_a_new_challenge_document_counts_again(tmp_path, tab):
    command(tmp_path, "open", tab.href)
    assert multiplier(tmp_path) == 2.0
    tab.doc = 2.0  # the site served the check again (a reload, or the next page)
    assert handed_off(command(tmp_path, "snapshot"))
    assert multiplier(tmp_path) == 4.0


@pytest.mark.parametrize("href, env", [("http://127.0.0.1:8771/challenge.html", {}),
                                       ("https://shop.test/", {"ABX_PACE": "0"})], ids=["127.0.0.1", "ABX_PACE=0"])
def test_a_challenge_where_pacing_is_off_leaves_the_multiplier_alone(tmp_path, tab, href, env):
    tab.href = href
    assert handed_off(command(tmp_path, "open", href, **env))
    assert handed_off(command(tmp_path, "snapshot", **env))
    assert multiplier(tmp_path) == 1.0


def test_a_challenge_whose_document_cannot_be_read_counts(tmp_path, tab):
    tab.doc = None
    assert handed_off(command(tmp_path, "open", tab.href))
    assert multiplier(tmp_path) == 2.0


def test_a_challenge_that_clears_and_returns_in_the_same_document_counts_again(tmp_path, tab):
    assert handed_off(command(tmp_path, "open", tab.href))
    tab.title = "Shop"
    assert command(tmp_path, "snapshot")[1] == 0
    tab.title = "Just a moment..."
    assert handed_off(command(tmp_path, "snapshot"))
    assert multiplier(tmp_path) == 4.0


class FramedChrome(FakeChrome):
    """The tab's page holds an iframe, frame F, whose document shows a captcha frame. Snapshot looks into F and sees it;
    an act looks only at the page, so to it there is no challenge."""

    def __init__(self, href):
        super().__init__(href)
        self.title = "Shop"

    async def send(self, method, params=None, **kw):
        params = params or {}
        in_f = params.get("frameId") == "F" or params.get("contextId") == 8
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 8 if in_f else 7}
        if method == "DOM.describeNode":
            return {"node": {"frameId": "F"}}
        if method == "Accessibility.getFullAXTree":
            iframe = [] if in_f else [{"nodeId": "2", "role": {"value": "Iframe"}, "backendDOMNodeId": 5}]
            return {"nodes": [{"nodeId": "1", "role": {"value": "RootWebArea"}, "name": {"value": "x"}}, *iframe]}
        if method == "Runtime.evaluate" and in_f:
            captcha = {"src": "https://www.google.com/recaptcha/api2/anchor", "width": 304, "height": 78}
            values = {cli.DOC_JS: [5.0, 200], f"[document.title, {page.FRAMES_JS}]": ["Frame", [captcha]]}
            return {"result": {"value": values.get(params["expression"])}}
        return await super().send(method, params, **kw)


def test_a_frame_challenge_counts_once_across_an_act_that_cannot_see_it(tmp_path, tab, monkeypatch):
    framed = FramedChrome(tab.href)

    async def connect(url, **kw):
        return framed
    monkeypatch.setattr(cli.CDP, "connect", connect)

    def captcha_handed_off(result):
        lines, code = result
        return code == 3 and any(line.startswith("challenge: captcha") for line in lines)
    assert captcha_handed_off(command(tmp_path, "snapshot"))
    assert multiplier(tmp_path) == 2.0
    assert command(tmp_path, "press", "Escape")[1] == 0
    assert captcha_handed_off(command(tmp_path, "snapshot"))
    assert multiplier(tmp_path) == 2.0
