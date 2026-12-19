"""#42: the click guard refuses an element the page made unreachable — outside an open showModal() dialog (`:modal`)
or inside an `inert` subtree — before any pointer input. Hit-testing cannot see this (DOM.getNodeForLocation still
returns the element under a modal's ::backdrop: evidence/issues/2-name-covering-dialog/r1-verifier/
baseline-vs-branch.txt on branch issue/2-name-covering-dialog). The page-side check is a function run on the element;
the real-Chrome proof is stealth-check/t_abx.py "click: refused behind a showModal() dialog" and its siblings."""
import asyncio

import pytest

from abx import page
from abx.page import NotClickable, Tab


class FakeCDP:
    """A visible, uncovered 100x40 element at (10,10) in a 800x600 viewport. Every function run on the element
    returns '' except one that checks `:modal`/`inert`, which returns `blocked`."""

    def __init__(self, blocked):
        self.blocked, self.sent = blocked, []

    async def send(self, method, params=None, **kw):
        self.sent.append(method)
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 7}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": "obj"}}
        if method == "Runtime.callFunctionOn":
            fn = params["functionDeclaration"]
            if fn == page.SCROLLER_JS:
                return {"result": {"value": None}}
            return {"result": {"value": self.blocked if ":modal" in fn and "inert" in fn else ""}}
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": 800, "clientHeight": 600, "pageX": 0, "pageY": 0}}
        if method == "DOM.getContentQuads":
            return {"quads": [[10, 10, 110, 10, 110, 50, 10, 50]]}
        if method == "DOM.getNodeForLocation":
            return {"backendNodeId": 5}
        if method == "Input.dispatchMouseEvent":
            return {}
        raise AssertionError(method)


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    async def instant(_):
        pass
    monkeypatch.setattr(page.asyncio, "sleep", instant)


@pytest.mark.parametrize("reason", ['covered by dialog "Cookie choices"', "inert"])
def test_blocked_element_is_refused_before_any_pointer_input(reason):
    cdp = FakeCDP(reason)
    with pytest.raises(NotClickable) as e:
        asyncio.run(Tab(cdp, "T", "S").click_node(5))
    assert str(e.value) == reason
    assert "Input.dispatchMouseEvent" not in cdp.sent


def test_unblocked_element_is_still_clicked():
    cdp = FakeCDP("")
    asyncio.run(Tab(cdp, "T", "S").click_node(5))
    assert cdp.sent.count("Input.dispatchMouseEvent") >= 3  # moves, press, release


class DisabledCDP(FakeCDP):
    """FakeCDP's element, natively disabled (#277): it matches `:disabled`, so a press reaches no page script. Records
    the type of each mouse event sent."""

    def __init__(self):
        super().__init__("")
        self.mouse = []

    async def send(self, method, params=None, **kw):
        if method == "Runtime.callFunctionOn" and ":disabled" in params["functionDeclaration"]:
            return {"result": {"value": "disabled"}}
        if method == "Input.dispatchMouseEvent":
            self.mouse.append(params["type"])
        return await super().send(method, params, **kw)


def test_disabled_element_is_refused_before_any_pointer_input():
    cdp = DisabledCDP()
    with pytest.raises(NotClickable) as e:
        asyncio.run(Tab(cdp, "T", "S").click_node(5))
    assert str(e.value) == "disabled"
    assert cdp.mouse == []


def test_disabled_element_is_still_hovered():
    cdp = DisabledCDP()
    asyncio.run(Tab(cdp, "T", "S").hover_node(5))
    assert "mouseMoved" in cdp.mouse and "mousePressed" not in cdp.mouse
