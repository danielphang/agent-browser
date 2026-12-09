"""#287: a far target is wheeled into view from a point where the wheel moves the page, not wherever the pointer
rests: not over a side pane that scrolls on its own, not over the focused field (Chrome steps a number field's value),
and after a wheel that moved nothing (a map that zooms on it) from another node. A fake page stands in for Chrome; the
real-Chrome proof is stealth-check/t_abx.py "wheel: ..." on grid.html, sidenav.html, longform.html and map.html."""
import asyncio

import pytest

from abx import page
from abx.page import Tab

VW, VH = 800, 600
PANE = [0, 0, 240, 600]


class FakePage:
    """An 800x600 viewport over a page scrolled to `scroll` (0..3000); element 5 (100x30) at page x 300, y 2000, and node
    20 over `region` (x0, y0, x1, y1, page px). A wheel over node 20 does what `kind` says and the page stays put:
    "pane" scrolls a side pane (`pane`), "focused" steps the focused number field (`value`), "eats" zooms a map (`zoom`).
    A wheel anywhere else scrolls the page; `wheels` logs where each went. A script run on a hit node answers `answer`
    for node 20 and None (the page) for node 50, the page content: the scroll container a wheel there moves, or
    "focused". A map's wheel listener is invisible to a script, so its answer is None."""

    def __init__(self, region, kind, answer):
        self.region, self.kind, self.answer = region, kind, answer
        self.scroll, self.pane, self.value, self.zoom = 0, 0, 12, 10
        self.events, self.wheels, self.presses = [], [], []

    def node_at(self, x, y):
        x0, y0, x1, y1 = self.region
        if x0 <= x < x1 and y0 <= y < y1:
            return 20
        return 5 if 300 <= x < 400 and 2000 <= y < 2030 else 50

    def wheel(self, x, y, dy):
        if self.node_at(x, y + self.scroll) != 20:
            self.wheels.append("page")
            self.scroll = max(0, min(3000, self.scroll + dy))
            return
        self.wheels.append(self.kind)
        step = 1 if dy > 0 else -1
        if self.kind == "pane":
            self.pane = max(0, self.pane + dy)
        elif self.kind == "focused":
            self.value -= step
        else:
            self.zoom -= step

    async def send(self, method, params=None, **kw):
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 7}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": f"obj{params['backendNodeId']}"}}
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": VW, "clientHeight": VH, "pageX": 0, "pageY": self.scroll}}
        if method == "DOM.getContentQuads":
            y = 2000 - self.scroll
            return {"quads": [[300, y, 400, y, 400, y + 30, 300, y + 30]]}
        if method == "DOM.getNodeForLocation":
            return {"backendNodeId": self.node_at(params["x"], params["y"]), "frameId": "T"}
        if method == "Runtime.callFunctionOn":
            if params["objectId"] == "obj20":
                return {"result": {"value": self.answer}}
            if params["objectId"] == "obj50":
                return {"result": {"value": None}}
            fn = params["functionDeclaration"]
            return {"result": {"value": None if fn in (page.SCROLLER_JS, page.STRIP_JS) else ""}}
        if method == "Input.dispatchMouseEvent":
            self.events.append(params["type"])
            if params["type"] == "mouseWheel":
                self.wheel(params["x"], params["y"], params["deltaY"])
            if params["type"] == "mousePressed":
                self.presses.append(self.node_at(params["x"], params["y"] + self.scroll))
            return {}
        raise AssertionError(method)


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    async def instant(_):
        pass
    monkeypatch.setattr(page.asyncio, "sleep", instant)


def click(fake, rest):
    asyncio.run(Tab(fake, "T", "S", mouse=rest).click_node(5))


def test_pointer_resting_over_a_side_pane_that_scrolls_is_moved_off_it_and_the_far_click_lands():
    """The issue's fixed sidebar and data grid: the pane under the pointer would take every wheel and stay the only
    thing that moves."""
    fake = FakePage((0, 0, 240, 4000), "pane", PANE)
    click(fake, (100.0, 300.0))
    assert fake.presses == [5] and fake.pane == 0 and "pane" not in fake.wheels


def test_pointer_resting_over_the_focused_number_field_is_moved_off_it_and_its_value_is_kept():
    """The issue's booking form: `type` left the pointer over the number field it focused, which a wheel steps."""
    fake = FakePage((250, 280, 550, 320), "focused", "focused")
    click(fake, (400.0, 300.0))
    assert fake.presses == [5] and fake.value == 12 and "focused" not in fake.wheels


def test_a_wheel_that_moved_nothing_is_tried_once_more_from_another_node_and_the_far_click_lands():
    """The issue's map: nothing shows it takes the wheel, so abx wheels over it once; the box does not move, and the
    next wheel goes from a point off the map instead of ending in `off-screen`."""
    fake = FakePage((0, 100, 800, 500), "eats", None)
    click(fake, (600.0, 200.0))
    first_page = fake.wheels.index("page")
    assert fake.presses == [5] and "eats" not in fake.wheels[first_page:]


def test_pointer_resting_over_the_page_is_not_moved_before_the_wheel():
    """Where the wheel already reaches the page, the pointer stays put, as a person's hand on the wheel does."""
    fake = FakePage((0, 0, 240, 4000), "pane", PANE)
    click(fake, (500.0, 300.0))
    assert fake.events[0] == "mouseWheel" and fake.presses == [5]
