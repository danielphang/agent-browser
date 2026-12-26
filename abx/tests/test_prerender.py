"""#233: Chrome can show a page it prerendered (`<script type="speculationrules">`) in the agent tab. The tab keeps its
target id, and its main frame keeps the prerendered page's id, which is not the target id. Chrome then makes no
isolated world for the target id ("No frame for given id found"). On main the click that showed the page printed
`settle: timeout` and `url=?`, and every later command read an empty page
(evidence/issues/233-prerender-frame-id/r1-coder/repro/e2e-main.txt). A fake Chrome stands in, shaped as Chrome 158
answered there."""
import asyncio
import types

import pytest

from abx import chrome, cli, page
from abx.cdp import CDPError
from abx.page import Tab

LIST, DETAIL = "http://127.0.0.1:8771/prerender-list.html", "http://127.0.0.1:8771/prerender-detail.html"
BOX = (100.0, 200.0, 80.0, 30.0)  # x, y, w, h of every element, CSS px, in view
PAGES = {
    "list": {"url": LIST, "title": "Prerender results", "doc": 1.0, "text": "Results\nFirst result",
             "nodes": [("heading", "Results", 11, None), ("link", "First result", 14, DETAIL)]},
    "detail": {"url": DETAIL, "title": "Prerender detail", "doc": 2.0,
               "text": "Flight AB 123\nprerendered: true, activated\nDeparts 08:15\nArrives 11:40\nFare 210 EUR",
               "nodes": [("heading", "Flight AB 123", 2, None), ("StaticText", "prerendered: true, activated", 5, None),
                         ("button", "Save", 13, None)]},
}


class Chrome:
    """One tab: target "T", session "S". The page shown has main frame id `frame`: "T" for a page loaded in the tab,
    "M" for a prerendered page Chrome showed there. Chrome makes an isolated world only for the shown page's main frame
    id and reports that id for the main frame and for hit tests. With `activate`, the list page is shown and the press
    of a click shows the prerendered detail page."""

    def __init__(self, shown="detail", activate=False):
        self.page, self.frame, self.activate = PAGES[shown], "T" if shown == "list" else "M", activate
        self.mouse = []

    def ax(self):
        p = self.page
        root = {"nodeId": "1", "role": {"value": "RootWebArea"}, "name": {"value": p["title"]}, "backendDOMNodeId": 1,
                "frameId": self.frame, "childIds": [str(n) for _, _, n, _ in p["nodes"]]}
        return [root] + [{"nodeId": str(n), "role": {"value": role}, "name": {"value": name}, "backendDOMNodeId": n,
                          "childIds": [], "properties": [{"name": "url", "value": {"value": url}}] if url else []}
                         for role, name, n, url in p["nodes"]]

    async def send(self, method, params=None, session_id=None, **kw):
        params, p = params or {}, self.page
        if method == "Page.createIsolatedWorld":
            if params["frameId"] != self.frame:
                raise CDPError("Page.createIsolatedWorld: No frame for given id found")
            return {"executionContextId": 7}
        if method == "Page.getFrameTree":
            return {"frameTree": {"frame": {"id": self.frame, "loaderId": "L", "url": p["url"], "domainAndRegistry": "",
                                            "securityOrigin": "http://127.0.0.1:8771", "mimeType": "text/html"}}}
        if method == "Runtime.evaluate":
            expr = params["expression"]
            value = {cli.DOC_JS: [p["doc"], 200], "[location.href, document.title]": [p["url"], p["title"]],
                     page.SETTLE_JS: [p["url"], len(p["text"]), "complete", 0], page.TEXT_JS: p["text"],
                     page.FRAMES_SEEN_JS: "", cli.TRANSFER_JS: 900, cli.AGE_JS: 50.0}.get(expr, [p["title"], []])
            return {"result": {"value": value}}
        if method == "Accessibility.getFullAXTree":
            return {"nodes": self.ax()}
        if method == "Target.getTargets":
            return {"targetInfos": [{"targetId": "T", "type": "page", "url": p["url"]}]}
        if method in ("Emulation.setFocusEmulationEnabled", "Page.enable"):
            return {}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": f"obj-{params['backendNodeId']}"}}
        if method == "Runtime.callFunctionOn":  # visible, not blocked, not disabled, no scroller or strip around it
            return {"result": {"value": None}}
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": 1000, "clientHeight": 700, "pageX": 0, "pageY": 0}}
        if method == "DOM.getContentQuads":
            x, y, w, h = BOX
            return {"quads": [[x, y, x + w, y, x + w, y + h, x, y + h]]}
        if method == "DOM.getNodeForLocation":
            return {"backendNodeId": p["nodes"][-1][2], "frameId": self.frame}
        if method == "Input.dispatchMouseEvent":
            self.mouse.append(params)
            if params["type"] == "mousePressed" and self.activate:
                self.page, self.frame = PAGES["detail"], "M"
            return {}
        raise AssertionError(f"unexpected {method}")


@pytest.fixture(autouse=True)
def fake_clock(monkeypatch):
    now = [0.0]

    async def sleep(s):
        now[0] += s

    monkeypatch.setattr(page, "asyncio", types.SimpleNamespace(sleep=sleep))
    monkeypatch.setattr(page, "time", types.SimpleNamespace(monotonic=lambda: now[0]))
    monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
    monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)


def command(fake, argv, tmp_path, state=None):
    """Run one abx command against `fake`, as `cli.main` would after attaching to the agent tab "T"."""
    run = cli.Run(cli.parser().parse_args(argv), {"ABX_HOME": str(tmp_path)})
    run.cdp, run.tab, run.state = fake, Tab(fake, "T", "S"), dict(state or {})
    run.pacer.sleep = lambda s: None
    asyncio.run(getattr(run, "cmd_" + argv[0])())
    return run


def test_text_reads_the_page_chrome_showed_from_a_prerender(tmp_path):
    run = command(Chrome(), ["text"], tmp_path)
    assert run.lines == [PAGES["detail"]["text"]]
    assert run.url == DETAIL


def test_snapshot_heads_with_the_shown_pages_url_and_title(tmp_path):
    run = command(Chrome(), ["snapshot"], tmp_path)
    lines = run.lines[0].splitlines()
    assert lines[0] == f"{DETAIL} · Prerender detail"
    assert '- button "Save" [e13]' in lines


def test_click_on_a_ref_of_the_shown_page_presses_it(tmp_path):
    fake = Chrome()
    snap = command(fake, ["snapshot"], tmp_path)
    run = command(fake, ["click", "e13"], tmp_path, snap.state)
    presses = [e for e in fake.mouse if e["type"] == "mousePressed"]
    x, y, w, h = BOX
    assert len(presses) == 1 and x <= presses[0]["x"] <= x + w and y <= presses[0]["y"] <= y + h
    assert f"url={DETAIL} title=Prerender detail" in run.lines, run.lines


def test_the_click_that_shows_a_prerendered_page_reports_that_page(tmp_path):
    """The click itself makes Chrome show the prerendered page: the main frame's id changes during the command."""
    fake = Chrome("list", activate=True)
    snap = command(fake, ["snapshot"], tmp_path)
    assert snap.lines[0].splitlines()[0] == f"{LIST} · Prerender results"
    run = command(fake, ["click", "e14"], tmp_path, snap.state)
    assert [e["type"] for e in fake.mouse].count("mousePressed") == 1
    assert run.lines == [f"url={DETAIL} title=Prerender detail"], run.lines


def test_a_page_never_prerendered_keeps_its_target_id_as_frame_id(tmp_path):
    """Control: a page loaded in the tab answers for the target id, as before #233."""
    fake = Chrome("list")
    run = command(fake, ["text"], tmp_path)
    assert run.lines == [PAGES["list"]["text"]]
