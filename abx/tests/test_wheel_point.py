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


def test_with_no_point_that_wheels_the_page_the_act_is_off_screen_after_one_wheel_step_into_the_pane():
    """Verifier finding V287-1: a pane fills the viewport, so no point on screen wheels the page. The act ends
    `off-screen`, as on main, but the pane takes one wheel step, where main gave it a burst and r1 two: once a step
    has moved nothing, abx wheels again only from a point that passes, and none does."""
    fake = FakePage((0, 0, 800, 4000), "pane", PANE)
    with pytest.raises(page.NotClickable, match="off-screen"):
        click(fake, (100.0, 300.0))
    assert fake.wheels == ["pane"] and fake.presses == []


def test_a_pane_across_every_row_of_the_target_column_is_wheeled_around_from_the_page_below_it():
    """Verifier finding V287-3: a pane spans the width and the top 96% of the viewport, so every point in the target's
    column on the rows tried first, and beside it, is over it. The wheel goes from the strip of page below it, the
    pane stays put and the far click lands."""
    fake = FakePage((0, 0, 800, 575), "pane", PANE)
    click(fake, (100.0, 300.0))
    assert fake.presses == [5] and fake.pane == 0 and "pane" not in fake.wheels


def test_a_node_that_takes_the_wheel_unseen_gets_one_wheel_step_not_a_burst():
    """Verifier finding V287-4: a map under the first point tried zooms on a wheel, and nothing on the page shows it
    will. The target did not move after one step, so the rest of the burst is not sent there: the zoom moves one step
    and the far click lands from a point off the map."""
    fake = FakePage((0, 100, 800, 500), "eats", None)
    click(fake, (600.0, 200.0))
    assert fake.presses == [5] and fake.zoom == 9


def test_the_wheel_does_not_start_above_a_map_the_page_would_carry_under_the_pointer():
    """Found in the rf1 fix wave (map.html?tall): each wheel step goes to whatever is under the pointer when it fires.
    The map fills the viewport but for a strip above and one below it. After the map takes one step, a wheel from the
    strip above would carry the map under the pointer within the burst; the wheel goes from the strip below, and the
    zoom moves that one step only."""
    fake = FakePage((0, 100, 800, 590), "eats", None)
    click(fake, (600.0, 200.0))
    assert fake.presses == [5] and fake.zoom == 9


def test_a_scroll_box_the_page_carries_under_the_pointer_mid_burst_ends_that_burst():
    """Found in the rf1 fix wave (grid90.html): each wheel step goes to whatever is under the pointer when it fires, so
    a pane that was below the viewport when the burst began scrolls up under the pointer. The step it takes ends the
    burst, and the next one starts off the pane: it never takes two steps in a row, and the far click lands."""
    fake = FakePage((0, 620, 800, 820), "pane", PANE)
    click(fake, (500.0, 500.0))
    assert fake.presses == [5] and not any(a == b == "pane" for a, b in zip(fake.wheels, fake.wheels[1:]))


class BusyPage(FakePage):
    """FakePage whose main thread runs a 400 ms task every 450 ms (reviewer r1's busytell.html). Chrome answers each read
    and acknowledges each input only between tasks, so a call made during one returns when it ends. `steps` logs the
    page time (ms) at which each wheel step reached the page: its timeStamp is when Chrome took it, not when the page
    ran its listener."""

    def __init__(self, *a):
        super().__init__(*a)
        self.now, self.steps = 0.0, []

    async def sleep(self, s):
        self.now += s * 1000

    async def send(self, method, params=None, **kw):
        if method == "Input.dispatchMouseEvent" and params["type"] == "mouseWheel":
            self.steps.append(self.now)
        if self.now % 450 < 400:
            self.now += 400 - self.now % 450
        return await super().send(method, params, **kw)


def test_no_wheel_step_reaches_the_page_just_after_one_of_its_long_tasks_ends(monkeypatch):
    """Reviewer finding R287-R1-1: abx waits on the page for each read (the box re-read after a step, the hit tests
    before a burst), so a step sent the moment a read answers reaches the page just after one of its long tasks ends,
    every time, where a person's wheel is timed by their hand. No step of the far click arrives within 8 ms after a
    task ends."""
    fake = BusyPage((0, 0, 240, 4000), "pane", PANE)
    monkeypatch.setattr(page.asyncio, "sleep", fake.sleep)
    click(fake, (500.0, 300.0))
    assert fake.presses == [5] and len(fake.steps) > 10
    assert [round(t) for t in fake.steps if (t - 400) % 450 < 8] == []
