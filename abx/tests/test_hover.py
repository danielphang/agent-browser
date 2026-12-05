"""`abx hover <ref>` (#7): the click's guarded pointer path, minus the press. Fake CDP answers the calls the guards make."""
import asyncio

import pytest

from abx import cli
from abx.page import COVER_JS, STYLE_JS, NotClickable, Tab

BOX = (100.0, 200.0, 80.0, 30.0)  # x, y, w, h of the element, CSS px, in view


class FakeCDP:
    def __init__(self, style=""):
        self.style, self.sent = style, []

    async def send(self, method, params=None, session_id=None, **kw):
        self.sent.append((method, params or {}))
        x, y, w, h = BOX
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 1}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": f"obj-{params['backendNodeId']}"}}
        if method == "Runtime.callFunctionOn":
            return {"result": {"value": self.style if params["functionDeclaration"] == STYLE_JS else None}}
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": 1000, "clientHeight": 700, "pageX": 0, "pageY": 0}}
        if method == "DOM.getContentQuads":
            return {"quads": [[x, y, x + w, y, x + w, y + h, x, y + h]]}
        if method == "DOM.getNodeForLocation":
            return {"backendNodeId": 7, "frameId": "T"}
        if method == "Input.dispatchMouseEvent":
            return {}
        if method == "Accessibility.getFullAXTree":  # #2: a covered-click error reads the AX tree to name the cover
            return {"nodes": []}
        raise AssertionError(f"unexpected {method}")


def mouse_events(cdp):
    return [p for m, p in cdp.sent if m == "Input.dispatchMouseEvent"]


def test_hover_parses_ref_only():
    assert cli.parser().parse_args(["hover", "e12"]).ref == 12
    with pytest.raises(SystemExit) as e:
        cli.parser().parse_args(["hover", "300,200"])
    assert e.value.code == 2


def test_hover_moves_into_element_without_pressing():
    cdp = FakeCDP()
    tab = Tab(cdp, "T", "S", mouse=(500.0, 600.0))
    asyncio.run(tab.hover_node(7))
    ev = mouse_events(cdp)
    assert ev and all(e["type"] == "mouseMoved" and e["buttons"] == 0 for e in ev)
    assert len(ev) >= 10
    x, y, w, h = BOX
    assert x <= ev[-1]["x"] <= x + w and y <= ev[-1]["y"] <= y + h
    assert tab.mouse == (ev[-1]["x"], ev[-1]["y"])  # the pointer stays on the element


def test_hover_refuses_hidden_element_like_click():
    cdp = FakeCDP(style="hidden")
    with pytest.raises(NotClickable, match="hidden"):
        asyncio.run(Tab(cdp, "T", "S", mouse=(500.0, 600.0)).hover_node(7))
    assert mouse_events(cdp) == []


def test_cmd_hover_refuses_stale_ref(tmp_path):
    class FakeTab:
        target_id = "T"

        async def location(self):
            return "http://x/b.html", "b"

    run = cli.Run(cli.parser().parse_args(["hover", "e7"]), {"ABX_HOME": str(tmp_path)})
    run.tab, run.state = FakeTab(), {"snapshot": {"targetId": "T", "url": "http://x/a.html"}}
    with pytest.raises(cli.Fail, match="stale ref"):
        asyncio.run(run.cmd_hover())


class ClosingMenuCDP(FakeCDP):
    """The element is hit before the pointer moves; once the pointer has moved, a hover menu closed and <p> is hit."""

    async def send(self, method, params=None, session_id=None, **kw):
        moved = any(m == "Input.dispatchMouseEvent" for m, _ in self.sent)
        if method == "DOM.getNodeForLocation" and moved:
            self.sent.append((method, params or {}))
            return {"backendNodeId": 9, "frameId": "T"}
        if method == "Runtime.callFunctionOn" and params["functionDeclaration"] == COVER_JS:
            self.sent.append((method, params))
            return {"result": {"value": "covered by p"}}
        return await super().send(method, params, session_id, **kw)


def test_click_refuses_when_target_gone_after_move():
    """R2V1: a nested hover menu can close on the way; never press whatever is under the pointer."""
    cdp = ClosingMenuCDP()
    with pytest.raises(NotClickable, match="covered by p"):
        asyncio.run(Tab(cdp, "T", "S", mouse=(500.0, 600.0)).click_node(7))
    ev = mouse_events(cdp)
    assert ev and all(e["type"] == "mouseMoved" for e in ev)


def test_hover_ok_when_what_it_reveals_covers_the_element():
    """R3V1: a product card's hover overlay ('Quick view') covers the hovered link; that is the hover working."""
    cdp = ClosingMenuCDP()  # after the move another node is hit, as when the overlay appears
    tab = Tab(cdp, "T", "S", mouse=(500.0, 600.0))
    asyncio.run(tab.hover_node(7))
    ev = mouse_events(cdp)
    assert ev and all(e["type"] == "mouseMoved" for e in ev)
    assert tab.mouse == (ev[-1]["x"], ev[-1]["y"])


class HiddenAfterMoveCDP(FakeCDP):
    """Shown before the pointer moves; once it has moved, the menu holding the element closed (display:none)."""

    async def send(self, method, params=None, session_id=None, **kw):
        self.style = "hidden" if any(m == "Input.dispatchMouseEvent" for m, _ in self.sent) else ""
        return await super().send(method, params, session_id, **kw)


def test_hover_refuses_when_element_hidden_after_move():
    """R3V1 fix keeps R2V1 for hover: a nested menu that closed on the way is an error, not ok."""
    cdp = HiddenAfterMoveCDP()
    with pytest.raises(NotClickable, match="hidden"):
        asyncio.run(Tab(cdp, "T", "S", mouse=(500.0, 600.0)).hover_node(7))
    ev = mouse_events(cdp)
    assert ev and all(e["type"] == "mouseMoved" for e in ev)
