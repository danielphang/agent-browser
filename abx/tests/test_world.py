"""#187: abx code runs only in its own isolated world, also after a navigation to another site. Chrome numbers
execution contexts per renderer process, so an id kept from the page before names another context in the new site's
process: on frames.html after a cross-site page, the kept id 4 was the same-origin iframe's main world
(evidence/issues/187-frame-probe/r1-coder/mechanism.txt). Fakes stand in for Chrome."""
import asyncio

from abx import chrome, cli, page
from abx.cdp import CDPError
from abx.page import Tab

A, B, FRAME = "https://a.test/", "https://b.test/", "https://b.test/frame.html"


class FakeChrome:
    """One tab. Each renderer process numbers its contexts on its own; Page.navigate to b.test commits in a new
    process whose context 4 is an iframe's main world, the id a.test's process gave the abx world."""

    def __init__(self):
        self.contexts, self.abx = {1: ("main", A, "A", 1.0)}, 4
        self.ran_in = []

    async def send(self, method, params=None, **kw):
        params = params or {}
        if method == "Page.createIsolatedWorld":
            assert params == {"frameId": "T", "worldName": "abx"}, params
            top = self.contexts[1]
            self.contexts.setdefault(self.abx, ("abx", *top[1:]))
            return {"executionContextId": self.abx}
        if method == "Target.getTargets":
            return {"targetInfos": [{"targetId": "T", "type": "page", "url": self.contexts[1][1]}]}
        if method in ("Emulation.setFocusEmulationEnabled", "Page.enable"):
            return {}
        if method == "Page.navigate":
            assert params["url"] == B
            self.contexts, self.abx = {1: ("main", B, "B", 2.0), 4: ("main", FRAME, "Frame", 3.0)}, 9
            return {"frameId": "T"}
        assert method == "Runtime.evaluate", method
        if params["contextId"] not in self.contexts:
            raise CDPError("Runtime.evaluate: Cannot find context with specified id")
        world, href, title, doc = self.contexts[params["contextId"]]
        self.ran_in.append((world, href))
        expr = params["expression"]
        value = {cli.DOC_JS: [doc, 200], "[location.href, document.title]": [href, title],
                 page.SETTLE_JS: [href, 10, "complete", 0]}.get(expr, [title, []])
        return {"result": {"value": value}}


async def no_sleep(s):
    pass


def test_open_on_another_site_reads_the_new_page_in_the_abx_world(tmp_path, monkeypatch):
    monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
    monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)
    monkeypatch.setattr(page.asyncio, "sleep", no_sleep)
    run = cli.Run(cli.parser().parse_args(["open", B]), {"ABX_HOME": str(tmp_path)})
    fake = FakeChrome()
    run.cdp, run.tab = fake, Tab(fake, "T", "S")
    run.pacer.sleep = lambda s: None
    asyncio.run(run.cmd_open())
    assert f"url={B} title=B" in run.lines, run.lines
    assert [w for w in fake.ran_in if w[0] != "abx"] == [], "abx code ran in a page's own world"
    assert ("abx", B) in fake.ran_in
