"""#182: an item scrolled out of a container that scrolls sideways (a date strip, a card carousel) is clicked after abx
wheels that strip sideways with the pointer over it, as a person swipes it. The page itself is never wheeled sideways:
an element off screen with no strip around it, a strip that cannot bring the item in, or a strip with no part on
screen is still refused `off-screen`, nothing pressed. A fake page stands in for Chrome; the real-Chrome proof is
stealth-check/t_abx.py "strip: ..." on www/strip.html."""
import asyncio

import pytest

from abx import page
from abx.page import NotClickable, Tab

VW, VH = 800, 600
STRIP_JS = getattr(page, "STRIP_JS", None)


class FakeStrip:
    """An 800x600 viewport on a page scrolled to `scroll` (0..`max_scroll`) that holds a 400x40 strip at page x `sx`,
    y `top`, scrolled to `inner` (0..`max_inner`). Element 5, 80x30, sits at content x `left` in the strip. A wheel's
    deltaX scrolls the strip only with the pointer over its on-screen part; its deltaY scrolls the page. The hit test
    lands on the element where it shows (inside its box and the strip), else on node 30, a body that spans the
    viewport. `strip=False`: no scroller is reported around the element. `pane`: the rect reported as the element's
    vertical scroll container."""

    def __init__(self, left, *, inner=0, max_inner=3000, sx=50, top=100, scroll=0, max_scroll=3000, strip=True,
                 pane=None):
        self.left, self.inner, self.max_inner, self.sx, self.top = left, inner, max_inner, sx, top
        self.scroll, self.max_scroll, self.strip, self.pane = scroll, max_scroll, strip, pane
        self.at, self.moves, self.wheels, self.presses = (400.0, 300.0), [], [], []

    def strip_rect(self):
        return [self.sx, self.top - self.scroll, 400, 40]

    def el_box(self):
        return [self.sx + self.left - self.inner, self.top - self.scroll + 5, 80, 30]

    def shows(self, vx, vy):
        (x, y, w, h), (sx, sy, sw, sh) = self.el_box(), self.strip_rect()
        return x <= vx < x + w and y <= vy < y + h and sx <= vx < sx + sw and sy <= vy < sy + sh

    def over_strip(self, vx, vy):
        sx, sy, sw, sh = self.strip_rect()
        return 0 <= vx < VW and 0 <= vy < VH and sx <= vx < sx + sw and sy <= vy < sy + sh

    async def send(self, method, params=None, **kw):
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 7}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": f"obj{params['backendNodeId']}"}}
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": VW, "clientHeight": VH, "pageX": 0, "pageY": self.scroll}}
        if method == "DOM.getContentQuads":
            x, y, w, h = self.el_box()
            return {"quads": [[x, y, x + w, y, x + w, y + h, x, y + h]]}
        if method == "DOM.getNodeForLocation":
            return {"backendNodeId": 5 if self.shows(params["x"], params["y"] - self.scroll) else 30, "frameId": "T"}
        if method == "Accessibility.getFullAXTree":
            return {"nodes": []}
        if method == "Runtime.callFunctionOn":
            fn = params["functionDeclaration"]
            if fn == STRIP_JS:
                return {"result": {"value": self.strip_rect() if self.strip else None}}
            if fn == page.SCROLLER_JS:
                return {"result": {"value": self.pane}}
            if fn == page.COVER_JS:
                return {"result": {"value": "covered by body"}}
            if fn == page.SPANS_JS:
                return {"result": {"value": True}}
            return {"result": {"value": ""}}  # STYLE_JS, BLOCKED_JS: shown and reachable
        if method == "Input.dispatchMouseEvent":
            if params["type"] == "mouseMoved":
                self.at = (params["x"], params["y"])
                self.moves.append(self.at)
            if params["type"] == "mouseWheel":
                self.wheels.append((params["deltaX"], params["deltaY"]))
                if self.over_strip(*self.at):
                    self.inner = max(0, min(self.max_inner, self.inner + params["deltaX"]))
                self.scroll = max(0, min(self.max_scroll, self.scroll + params["deltaY"]))
            if params["type"] == "mousePressed":
                self.presses.append((params["x"], params["y"]))
            return {}
        raise AssertionError(method)


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    async def instant(_):
        pass
    monkeypatch.setattr(page.asyncio, "sleep", instant)


def click(fake):
    asyncio.run(Tab(fake, "T", "S", mouse=(400.0, 300.0)).click_node(5))


def pressed_where_it_shows(fake):
    return len(fake.presses) == 1 and fake.shows(*fake.presses[0])


def test_date_past_the_strips_edge_inside_the_viewport_is_wheeled_sideways_then_clicked():
    """The issue's `Dec 8`: page x 550..630, past the strip's right edge (450), inside the 800 px viewport."""
    fake = FakeStrip(500)
    click(fake)
    assert pressed_where_it_shows(fake)
    assert fake.inner > 0 and fake.scroll == 0


def test_date_past_the_viewports_edge_is_wheeled_sideways_then_clicked():
    """The issue's `Dec 25`: page x 2450, far past the viewport's right edge: several sideways gestures."""
    fake = FakeStrip(2400)
    click(fake)
    assert pressed_where_it_shows(fake)
    assert fake.inner > 1500 and fake.scroll == 0


def test_date_left_of_the_strip_is_wheeled_back_to_the_left_then_clicked():
    fake = FakeStrip(300, inner=2000)
    click(fake)
    assert pressed_where_it_shows(fake)
    assert fake.inner < 2000 and fake.scroll == 0


def test_strip_below_the_fold_is_wheeled_down_first_then_sideways():
    """The page brings the strip on screen before the strip is swiped: no sideways wheel while it is off screen."""
    fake = FakeStrip(2400, top=1000)
    click(fake)
    assert pressed_where_it_shows(fake)
    first_sideways = next(i for i, (dx, _) in enumerate(fake.wheels) if dx)
    assert all(dy == 0 for _, dy in fake.wheels[first_sideways:])
    assert any(dy > 0 for _, dy in fake.wheels[:first_sideways]) and fake.scroll > 0 and fake.inner > 0


def test_strip_inside_a_pane_that_also_cuts_the_point_off_sideways_is_wheeled_sideways():
    """The strip sits in a 500 px wide pane (its vertical scroll container): the item at page x 550 is outside both
    on the x axis, which only the strip can change."""
    fake = FakeStrip(500, max_scroll=0, pane=[0, 0, 500, 600])
    click(fake)
    assert pressed_where_it_shows(fake)
    assert fake.inner > 0


def test_element_off_screen_with_no_scroller_around_it_is_refused():
    """D9: `left:-400px` with nothing that scrolls sideways around it: never a sideways wheel, nothing pressed."""
    fake = FakeStrip(-450, strip=False)
    with pytest.raises(NotClickable) as e:
        click(fake)
    assert str(e.value) == "off-screen"
    assert fake.presses == [] and all(dx == 0 for dx, _ in fake.wheels)


def test_item_the_strip_cannot_bring_in_is_refused():
    """The strip scrolls only to 1000, so the item stays at page x 1450: refused once the box stops moving."""
    fake = FakeStrip(2400, max_inner=1000)
    with pytest.raises(NotClickable) as e:
        click(fake)
    assert str(e.value) == "off-screen"
    assert fake.presses == []


def test_strip_with_no_part_on_screen_is_refused_without_moving_the_pointer_off_the_page():
    """A strip at page x -5000 (a hidden strip): nothing on screen to swipe, so no sideways wheel and no pointer move
    outside the viewport."""
    fake = FakeStrip(600, sx=-5000)
    with pytest.raises(NotClickable) as e:
        click(fake)
    assert str(e.value) == "off-screen"
    assert fake.presses == [] and all(dx == 0 for dx, _ in fake.wheels)
    assert all(0 <= x < VW and 0 <= y < VH for x, y in fake.moves)


class WideStrip(FakeStrip):
    """FakeStrip whose strip is 1000 px wide, wider than the 800 px viewport."""

    def strip_rect(self):
        return [self.sx, self.top - self.scroll, 1000, 40]


def test_item_past_the_viewports_edge_inside_a_strip_wider_than_the_viewport_is_wheeled_sideways():
    """Page x 850..930: still inside the strip's box, but past the part of it a person can see."""
    fake = WideStrip(850, sx=0)
    click(fake)
    assert pressed_where_it_shows(fake)
    assert fake.inner > 0 and fake.scroll == 0


class FakeFrameStrip:
    """An in-process iframe (owner node 14, frame FA) whose content box sits at page x 100..700, y 50..450, holding a
    300x40 strip at frame x 20, y 40 (page x 120..420, y 90..130) scrolled to `inner`; element 9, 80x30, at content x
    `left` in it. Quads and hit tests are in the page's viewport, as for a frame that shares the page's session. A
    wheel's deltaX scrolls the strip only with the pointer over it."""

    def __init__(self, left):
        self.left, self.inner, self.at, self.presses = left, 0, (400.0, 300.0), []

    def el_box(self):
        return [120 + self.left - self.inner, 95, 80, 30]

    def shows(self, vx, vy):
        x, y, w, h = self.el_box()
        return x <= vx < x + w and y <= vy < y + h and 120 <= vx < 420 and 90 <= vy < 130

    async def send(self, method, params=None, **kw):
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": params["frameId"]}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": str(params["backendNodeId"])}}
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": VW, "clientHeight": VH, "pageX": 0, "pageY": 0}}
        if method == "DOM.getContentQuads":
            x, y, w, h = self.el_box()
            return {"quads": [[x, y, x + w, y, x + w, y + h, x, y + h]]}
        if method == "DOM.getNodeForLocation":
            x, y = params["x"], params["y"]
            if self.shows(x, y):
                return {"backendNodeId": 9, "frameId": "FA"}
            if 100 <= x < 700 and 50 <= y < 450:
                return {"backendNodeId": 40, "frameId": "FA"}
            return {"backendNodeId": 30, "frameId": "T"}
        if method == "Accessibility.getFullAXTree":
            return {"nodes": []}
        if method == "Runtime.callFunctionOn":
            fn, node = params["functionDeclaration"], int(params["objectId"])
            if fn == page.FRAME_BOX_JS and node == 14:
                return {"result": {"value": [100, 50, 600, 400]}}
            if fn == STRIP_JS and node == 9:
                return {"result": {"value": [20, 40, 300, 40]}}
            if fn in (page.SCROLLER_JS, STRIP_JS):
                return {"result": {"value": None}}
            if fn == page.COVER_JS:
                return {"result": {"value": "covered by div"}}
            if fn == page.SPANS_JS:
                return {"result": {"value": True}}
            return {"result": {"value": ""}}
        if method == "Input.dispatchMouseEvent":
            if params["type"] == "mouseMoved":
                self.at = (params["x"], params["y"])
            if params["type"] == "mouseWheel" and 120 <= self.at[0] < 420 and 90 <= self.at[1] < 130:
                self.inner = max(0, min(3000, self.inner + params["deltaX"]))
            if params["type"] == "mousePressed":
                self.presses.append((params["x"], params["y"]))
            return {}
        raise AssertionError(method)


def test_item_scrolled_out_of_a_strip_inside_an_iframe_is_wheeled_sideways_then_clicked():
    """A booking widget in an iframe with its own date strip: the item at page x 620 is inside the frame and the
    viewport but past the strip's right edge (420)."""
    fake = FakeFrameStrip(500)
    top = Tab(fake, "T", "S", mouse=fake.at)
    asyncio.run(Tab(fake, "FA", "S", parent=top, owner=14, key=1).click_node(9))
    assert len(fake.presses) == 1 and fake.shows(*fake.presses[0]) and fake.inner > 0


class NarrowFrameStrip(FakeFrameStrip):
    """FakeFrameStrip whose iframe content box is only 250 px wide (page x 100..350): the strip (page x 120..420) runs
    past the frame's right edge, where the page beside the frame shows instead. The strip shows, and gets a wheel, only
    inside the frame; a wheel with the pointer beside the frame goes to the page and is kept in `page_wheels`."""

    def __init__(self, left):
        super().__init__(left)
        self.page_wheels = []

    def shows(self, vx, vy):
        return super().shows(vx, vy) and vx < 350

    async def send(self, method, params=None, **kw):
        if method == "Runtime.callFunctionOn" and params["functionDeclaration"] == page.FRAME_BOX_JS:
            return {"result": {"value": [100, 50, 250, 400]}}
        if method == "DOM.getNodeForLocation" and params["x"] >= 350:
            return {"backendNodeId": 30, "frameId": "T"}
        if method == "Input.dispatchMouseEvent" and params["type"] == "mouseWheel" and self.at[0] >= 350:
            self.page_wheels.append((params["deltaX"], params["deltaY"]))
            return {}
        return await super().send(method, params, **kw)


def click_in_narrow_frame(fake):
    top = Tab(fake, "T", "S", mouse=(400.0, 110.0))  # on the strip's row, beside the frame: the page shows there
    asyncio.run(Tab(fake, "FA", "S", parent=top, owner=14, key=1).click_node(9))


def test_item_inside_a_strip_but_past_the_edge_of_a_frame_narrower_than_the_strip_is_wheeled_sideways():
    """The verifier's `Dec 5` (#182 V2): page x 360..440 is inside the strip's box and the viewport, but past the
    frame's right edge (350), so it does not show; the strip is wheeled with the pointer inside the frame."""
    fake = NarrowFrameStrip(240)
    click_in_narrow_frame(fake)
    assert len(fake.presses) == 1 and fake.shows(*fake.presses[0]) and fake.inner > 0
    assert fake.page_wheels == []


def test_item_far_along_a_strip_wider_than_its_frame_is_wheeled_with_the_pointer_inside_the_frame():
    """The verifier's `Dec 20` (#182 V2): many gestures away; the page beside the frame never gets a wheel, so the
    page itself is never wheeled sideways."""
    fake = NarrowFrameStrip(1500)
    click_in_narrow_frame(fake)
    assert len(fake.presses) == 1 and fake.shows(*fake.presses[0]) and fake.inner > 1000
    assert fake.page_wheels == []


class BoardStrip(FakeStrip):
    """FakeStrip whose element sits in a list that scrolls vertically inside the strip (a board's column): the
    element's vertical scroll container is that list, which moves with the strip and is off screen with the item."""

    @property
    def pane(self):
        x, y, _, _ = self.el_box()
        return [x - 10, y - 5, 100, 40]

    @pane.setter
    def pane(self, _):
        pass


def test_card_in_a_list_that_scrolls_with_its_board_is_wheeled_sideways_then_clicked():
    """The list holding the card is off screen with it, so it cannot bound the strip's on-screen part: the board is
    wheeled sideways until the card shows."""
    fake = BoardStrip(2400)
    click(fake)
    assert pressed_where_it_shows(fake)
    assert fake.inner > 1500 and fake.scroll == 0
