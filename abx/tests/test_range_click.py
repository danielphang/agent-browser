"""#346: `click` on a native <input type=range> presses its thumb. Chrome moves the thumb to a press anywhere else on the
track, which sets a new value; a press on the thumb only focuses the range. Chrome draws the thumb in the input's
user-agent shadow tree: DOM.describeNode(depth -1, pierce) shows it as a DIV with id "thumb" inside the track, with its
own box (evidence/issues/346-range-thumb-click/r1-coder/describe-range.txt, Chrome 158). The real-Chrome proof is
stealth-check/t_abx.py "range: ..."."""
import asyncio
import random

import pytest

from abx import page
from abx.page import NotClickable, Tab

RANGE = getattr(page, "RANGE_JS", None)
INPUT, TRACK, THUMB, DIALOG = 7, 16, 17, 90

# (input box, track box, thumb box) as Chrome lays them out (describe-range.txt): the thumb at the low end, at the high
# end, at the far end of a vertical range, and a 44 px custom thumb that overflows its 12 px input above and below.
LAYOUTS = {"low": ((22, 82, 400, 16), (22, 82, 400, 16), (22, 82, 16, 16)),
           "high": ((22, 82, 400, 16), (22, 82, 400, 16), (406, 82, 16, 16)),
           "vertical": ((22, 194, 16, 200), (22, 194, 16, 200), (22, 378, 16, 16)),
           "big thumb": ((22, 417, 400, 12), (22, 401, 400, 44), (378, 401, 44, 44))}


class RangeCDP:
    """Element 7 is a visible, uncovered <input type=range> laid out as `layout` in a 1000x700 viewport. Chrome
    hit-tests a point to the thumb, else the track, else the input whose box holds it, else <body> (1)."""

    def __init__(self, layout):
        box, track, thumb = layout
        self.boxes = {THUMB: thumb, TRACK: track, INPUT: box}
        self.sent = []

    def described(self):
        """DOM.describeNode(7, depth -1, pierce) as Chrome 158 answers it (describe-range.txt)."""
        def div(n, attrs, *children):
            return {"nodeName": "DIV", "backendNodeId": n, "attributes": attrs, "children": list(children)}
        track = div(TRACK, ["pseudo", "-webkit-slider-runnable-track", "id", "track"], div(THUMB, ["id", "thumb"]))
        return {"nodeName": "INPUT", "backendNodeId": INPUT, "attributes": ["type", "range", "min", "0", "max", "1000"],
                "shadowRoots": [{"nodeName": "#document-fragment", "backendNodeId": 34, "shadowRootType": "user-agent",
                                 "children": [div(35, [], track)]}]}

    async def send(self, method, params=None, **kw):
        params = params or {}
        self.sent.append((method, params))
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 1}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": f"obj-{params['backendNodeId']}"}}
        if method == "Runtime.callFunctionOn":
            return {"result": {"value": params["functionDeclaration"] == RANGE or None}}
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": 1000, "clientHeight": 700, "pageX": 0, "pageY": 0}}
        if method == "DOM.describeNode":
            return {"node": self.described()}
        if method == "DOM.getContentQuads":
            x, y, w, h = self.boxes[params["backendNodeId"]]
            return {"quads": [[x, y, x + w, y, x + w, y + h, x, y + h]]}
        if method == "DOM.getNodeForLocation":
            hit = next((n for n, (x, y, w, h) in self.boxes.items()
                        if x <= params["x"] < x + w and y <= params["y"] < y + h), 1)
            return {"backendNodeId": hit, "frameId": "T"}
        if method == "Input.dispatchMouseEvent":
            return {}
        raise AssertionError(f"unexpected {method}")


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    async def instant(_):
        pass
    monkeypatch.setattr(page.asyncio, "sleep", instant)


def buttons(cdp):
    return [p for m, p in cdp.sent if m == "Input.dispatchMouseEvent" and p["type"] != "mouseMoved"]


@pytest.mark.parametrize("layout", LAYOUTS.values(), ids=LAYOUTS)
def test_click_on_a_range_presses_inside_its_thumb(layout):
    cdp = RangeCDP(layout)
    asyncio.run(Tab(cdp, "T", "S").click_node(INPUT))
    x, y, w, h = layout[2]
    assert [(p["type"], x <= p["x"] < x + w and y <= p["y"] < y + h) for p in buttons(cdp)] == [
        ("mousePressed", True), ("mouseReleased", True)], buttons(cdp)


def ax(n, role, name, parent=None, kids=()):
    """An AX node shaped like Accessibility.getFullAXTree's; backend id = n."""
    return {"nodeId": str(n), "role": {"value": role}, "name": {"value": name}, "backendDOMNodeId": n,
            "childIds": [str(k) for k in kids], **({"parentId": str(parent)} if parent else {})}


class CoveredRangeCDP(RangeCDP):
    """RangeCDP under a cookie dialog (90, with a Close button 91) that holds every point of the viewport but is not
    the whole viewport, as the AX tree and the hit test show it."""

    async def send(self, method, params=None, **kw):
        params = params or {}
        if method == "DOM.getNodeForLocation":
            self.sent.append((method, params))
            return {"backendNodeId": DIALOG, "frameId": "T"}
        if method == "Runtime.callFunctionOn" and params["functionDeclaration"] == page.COVER_JS:
            self.sent.append((method, params))
            return {"result": {"value": "covered by div"}}
        if method == "Accessibility.getFullAXTree":
            self.sent.append((method, params))
            return {"nodes": [ax(1, "RootWebArea", "Range page", kids=(INPUT, DIALOG)), ax(INPUT, "slider", "Min price", 1),
                              ax(DIALOG, "dialog", "Cookie choices", 1, (91,)), ax(91, "button", "Close", DIALOG)]}
        return await super().send(method, params, **kw)


def test_covered_range_is_refused_naming_its_cover_before_any_press():
    cdp = CoveredRangeCDP(LAYOUTS["low"])
    with pytest.raises(NotClickable) as e:
        asyncio.run(Tab(cdp, "T", "S").click_node(INPUT))
    assert str(e.value) == 'covered by dialog "Cookie choices" (close: e91)'
    assert buttons(cdp) == []


# An overflow:hidden box around the "big thumb" range, 14 px tall: it crops the 44 px thumb above and below the 12 px
# input, as on r1-verifier's edge page (evidence/issues/346-range-thumb-click/r1-verifier/edge/clip-geometry.txt).
CLIP = (16, 414, 420, 14)


class ClippedRangeCDP(RangeCDP):
    """RangeCDP's "big thumb" range inside CLIP. Chrome hit-tests a point outside CLIP to <body> (1), which covers the
    range there, as body spans the viewport."""

    def __init__(self):
        super().__init__(LAYOUTS["big thumb"])

    async def send(self, method, params=None, **kw):
        params = params or {}
        x, y, w, h = CLIP
        if method == "DOM.getNodeForLocation" and not (x <= params["x"] < x + w and y <= params["y"] < y + h):
            self.sent.append((method, params))
            return {"backendNodeId": 1, "frameId": "T"}
        if method == "Runtime.callFunctionOn" and params["functionDeclaration"] == page.COVER_JS:
            self.sent.append((method, params))
            return {"result": {"value": "covered by body" if params["arguments"][0] == {"objectId": "obj-1"} else ""}}
        if method == "Runtime.callFunctionOn" and params["functionDeclaration"] == page.SPANS_JS:
            self.sent.append((method, params))
            return {"result": {"value": True}}
        if method == "Accessibility.getFullAXTree":
            self.sent.append((method, params))
            return {"nodes": [ax(INPUT, "slider", "Budget")]}
        return await super().send(method, params, **kw)


def on_shown_thumb(x, y):
    (tx, ty, tw, th), (cx, cy, cw, ch) = LAYOUTS["big thumb"][2], CLIP
    return tx <= x < tx + tw and ty <= y < ty + th and cx <= x < cx + cw and cy <= y < cy + ch


@pytest.mark.parametrize("seed", range(20))
def test_click_on_a_range_whose_thumb_is_cropped_presses_where_the_thumb_shows(seed):
    cdp = ClippedRangeCDP()
    tab = Tab(cdp, "T", "S")
    tab.rng = random.Random(seed)
    asyncio.run(tab.click_node(INPUT))
    assert [(p["type"], on_shown_thumb(p["x"], p["y"])) for p in buttons(cdp)] == [
        ("mousePressed", True), ("mouseReleased", True)], buttons(cdp)


@pytest.mark.parametrize("seed", range(20))
def test_hover_on_a_range_whose_thumb_is_cropped_rests_where_the_thumb_shows(seed):
    cdp = ClippedRangeCDP()
    tab = Tab(cdp, "T", "S")
    tab.rng = random.Random(seed)
    asyncio.run(tab.hover_node(INPUT))
    last = [p for m, p in cdp.sent if m == "Input.dispatchMouseEvent"][-1]
    assert buttons(cdp) == [] and last["type"] == "mouseMoved" and on_shown_thumb(last["x"], last["y"]), last


class IdThumbRangeCDP(RangeCDP):
    """RangeCDP whose page gave the input itself the id "thumb" (a thumbnail-size slider, say). Chrome lists the
    input's own attributes in its describeNode answer (describe-range.txt)."""

    def described(self):
        node = super().described()
        node["attributes"] += ["id", "thumb"]
        return node


@pytest.mark.parametrize("seed", range(20))
def test_click_on_a_range_whose_own_id_is_thumb_presses_inside_its_thumb(seed):
    """r1-review R346-1: the input's own id must not stand in for its thumb."""
    cdp = IdThumbRangeCDP(LAYOUTS["low"])
    tab = Tab(cdp, "T", "S")
    tab.rng = random.Random(seed)
    asyncio.run(tab.click_node(INPUT))
    x, y, w, h = LAYOUTS["low"][2]
    assert [(p["type"], x <= p["x"] < x + w and y <= p["y"] < y + h) for p in buttons(cdp)] == [
        ("mousePressed", True), ("mouseReleased", True)], buttons(cdp)
