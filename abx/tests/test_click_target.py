"""#180: some controls a person clicks somewhere other than their own box: a checkbox or radio drawn by its label (the
input itself is 1x1, clipped or lets the pointer through), or a link whose own box is empty (its content floats or is
positioned). The page names the node to press instead; the press lands inside that node's box, and `click` says so
when it was the label. A fake Chrome stands in for the browser; the real-Chrome proof is stealth-check/t_abx.py
"hidden guard: ..." on checks.html."""
import asyncio

import pytest

from abx import cli, page
from abx.page import Tab

BOXES = {5: (40, 40, 1, 1), 9: (200, 100, 100, 30), 11: (300, 300, 120, 60), 12: (500, 200, 80, 30)}  # x, y, w, h
TAGS = {9: "label", 11: "img", 12: "input"}


class FakeCDP:
    """A page where node 5 names `target` (a backend id, or None) as the node a person presses for it, and every other
    node names none. The guards pass: visible, not blocked, not covered."""

    def __init__(self, target):
        self.target, self.sent = target, []

    async def send(self, method, params=None, session_id=None, **kw):
        self.sent.append((method, params or {}))
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 1}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": f"obj-{params['backendNodeId']}"}}
        if method == "Runtime.callFunctionOn":
            if params.get("returnByValue") is False:  # asks the page for a node, not a value
                t = self.target if params["objectId"] == "obj-5" else None
                return {"result": {"type": "object", "subtype": "node", "objectId": f"node-{t}"} if t
                        else {"type": "object", "subtype": "null", "value": None}}
            return {"result": {"value": None if params["functionDeclaration"] == page.SCROLLER_JS else ""}}
        if method == "DOM.describeNode":
            n = int(params["objectId"].removeprefix("node-"))
            return {"node": {"backendNodeId": n, "localName": TAGS[n], "nodeName": TAGS[n].upper()}}
        if method == "DOM.getContentQuads":
            x, y, w, h = BOXES[params["backendNodeId"]]
            return {"quads": [[x, y, x + w, y, x + w, y + h, x, y + h]]}
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": 1000, "clientHeight": 700, "pageX": 0, "pageY": 0}}
        if method == "DOM.getNodeForLocation":
            return {"backendNodeId": 9, "frameId": "T"}
        if method == "Input.dispatchMouseEvent":
            return {}
        raise AssertionError(f"unexpected {method}")


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    async def instant(_):
        pass
    monkeypatch.setattr(page.asyncio, "sleep", instant)


def presses(cdp):
    return [(p["x"], p["y"]) for m, p in cdp.sent if m == "Input.dispatchMouseEvent" and p["type"] == "mousePressed"]


def inside(point, node):
    x, y, w, h = BOXES[node]
    return x <= point[0] <= x + w and y <= point[1] <= y + h


@pytest.mark.parametrize("target, label", [(9, True), (11, False)])
def test_press_lands_on_the_node_the_page_names(target, label):
    cdp = FakeCDP(target)
    said = asyncio.run(Tab(cdp, "T", "S").click_node(5))
    assert len(presses(cdp)) == 1 and inside(presses(cdp)[0], target)
    assert bool(said) is label


def test_a_node_that_names_none_is_pressed_itself():
    cdp = FakeCDP(9)
    said = asyncio.run(Tab(cdp, "T", "S").click_node(12))
    assert len(presses(cdp)) == 1 and inside(presses(cdp)[0], 12)
    assert not said


def test_hover_goes_to_the_named_node_without_a_press():
    cdp = FakeCDP(9)
    tab = Tab(cdp, "T", "S")
    asyncio.run(tab.hover_node(5))
    assert not presses(cdp) and inside(tab.mouse, 9)


@pytest.mark.parametrize("target, lines", [(9, ["clicked its label"]), (11, []), (None, [])])
def test_click_says_when_it_pressed_the_label(monkeypatch, target, lines):
    run = cli.Run(cli.parser().parse_args(["click", "e5"]), {})
    run.cdp = FakeCDP(target)
    run.tab = Tab(run.cdp, "T", "S")

    async def act(kind, fn, domain=None):
        await fn()

    async def nothing(*a, **k):
        pass
    monkeypatch.setattr(run, "act", act)
    monkeypatch.setattr(run, "check_ref", nothing)
    monkeypatch.setattr(run, "settle", nothing)
    asyncio.run(run.cmd_click())
    assert run.lines == lines
    assert len(presses(run.cdp)) == 1 and inside(presses(run.cdp)[0], target or 5)


class InlineLabelCDP(FakeCDP):
    """Node 9 is an inline <label> as Chrome reports it: its quads are its pieces in order, and the first is its 1x1
    visually hidden input (checks.html's sr-only toggle, measured: evidence/issues/180-*/r1-coder/quads.txt)."""

    async def send(self, method, params=None, session_id=None, **kw):
        if method == "DOM.getContentQuads" and params["backendNodeId"] == 9:
            self.sent.append((method, params))
            return {"quads": [[11, 143, 12, 143, 12, 144, 11, 144], [12, 144, 56, 144, 56, 168, 12, 168],
                              [56, 146, 133, 146, 133, 163, 56, 163]]}
        return await super().send(method, params, session_id, **kw)


def test_an_inline_label_is_pressed_on_its_first_piece_a_person_could_press():
    cdp = InlineLabelCDP(9)
    assert asyncio.run(Tab(cdp, "T", "S").click_node(5))
    (x, y), = presses(cdp)
    assert 12 <= x <= 56 and 144 <= y <= 168


def test_drag_presses_the_named_node_and_releases_at_the_drop():
    """`drag` (#347) goes through click_node with `then`: the button goes down on the node the page names, as a click's
    press would, and comes up at the drop point, not where it went down."""
    cdp = FakeCDP(11)
    tab = Tab(cdp, "T", "S")

    async def drop(x, y):
        return 700, 500
    asyncio.run(tab.click_node(5, then=lambda x, y: tab.drag(x, y, drop)))
    ups = [(p["x"], p["y"]) for m, p in cdp.sent if m == "Input.dispatchMouseEvent" and p["type"] == "mouseReleased"]
    assert len(presses(cdp)) == 1 and inside(presses(cdp)[0], 11)
    assert ups == [(700, 500)]
