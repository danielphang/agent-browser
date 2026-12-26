"""#181: a click point is drawn from the part of the element its containers let show. A link cut by an ellipsis in
its list item or table cell, or a button half shown at the end of a horizontal strip, is pressed on its visible part
every time; one that a box shows nothing of is refused before any pointer input. A vertical scroller keeps its wheel.

A fake page stands in for Chrome. It reports the boxes that clip the element as the page script does (CLIPS_JS rows
[x, y, w, h, wheel]; main asks SCROLLER_JS, the nearest vertical scroller, instead) and hit-tests the element only
where it shows, elsewhere the body. The real-Chrome proof is stealth-check/t_abx.py "clipped: ..." on
www/clipped.html."""
import asyncio
import random

import pytest

from abx import page
from abx.page import NotClickable, Tab

VW, VH = 800, 600
CLIPS_JS, SCROLLER_JS = getattr(page, "CLIPS_JS", None), getattr(page, "SCROLLER_JS", None)


def inside(x, y, r):
    return r[0] <= x < r[0] + r[2] and r[1] <= y < r[1] + r[3]


class FakePage:
    """Element 5 with box `box` ([x, y, w, h], viewport px) inside the boxes `clips` that clip it, innermost first;
    `scroller` is the one that scrolls vertically, if any. The hit test lands on the element only inside its box and
    every clip, elsewhere on the body (node 30). Nothing scrolls."""

    def __init__(self, box, clips, scroller=None):
        self.box, self.clips, self.scroller = box, clips, scroller
        self.at, self.mouse, self.presses = (400.0, 300.0), [], []

    def hit(self, x, y):
        return 5 if inside(x, y, self.box) and all(inside(x, y, c) for c in self.clips) else 30

    async def send(self, method, params=None, **kw):
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 7}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": str(params["backendNodeId"])}}
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": VW, "clientHeight": VH, "pageX": 0, "pageY": 0}}
        if method == "DOM.getContentQuads":
            x, y, w, h = self.box
            return {"quads": [[x, y, x + w, y, x + w, y + h, x, y + h]]}
        if method == "DOM.getNodeForLocation":
            return {"backendNodeId": self.hit(params["x"], params["y"]), "frameId": "T"}
        if method == "Accessibility.getFullAXTree":
            return {"nodes": []}
        if method == "Runtime.callFunctionOn":
            fn = params["functionDeclaration"]
            if fn == page.COVER_JS:
                return {"result": {"value": {"30": "covered by body", "31": "covered by header"}[
                    params["arguments"][0]["objectId"]]}}
            answers = {CLIPS_JS: self.clips, SCROLLER_JS: self.scroller and self.scroller[:4], page.SPANS_JS: False}
            return {"result": {"value": answers.get(fn, "")}}  # STYLE_JS, BLOCKED_JS: shown and reachable
        if method == "Input.dispatchMouseEvent":
            self.mouse.append(params["type"])
            if params["type"] == "mouseMoved":
                self.at = (params["x"], params["y"])
            if params["type"] == "mousePressed":
                self.presses.append((params["x"], params["y"]))
            return {}
        raise AssertionError(method)


def click(fake, seed=0):
    tab = Tab(fake, "T", "S", mouse=fake.at)
    tab.rng = random.Random(seed)
    asyncio.run(tab.click_node(5))


@pytest.mark.parametrize("box, clip", [
    ((20, 100, 683, 20), (20, 98, 253, 24)),     # the issue's <li>: 253 of the link's 683 px shown
    ((300, 200, 413, 20), (300, 198, 152, 24)),  # its fixed-width <td>: 152 of 413 px
    ((240, 300, 120, 30), (0, 300, 280, 30)),    # a horizontal strip: 40 of its last button's 120 px
    ((20, 400, 200, 60), (10, 400, 300, 20)),    # a box that clips the bottom 40 px off and does not scroll
], ids=["list-item", "table-cell", "strip-edge", "cut-height"])
def test_every_press_lands_on_the_part_its_container_shows(box, clip):
    for seed in range(20):
        fake = FakePage(box, [[*clip, False]])
        click(fake, seed)
        [(px, py)] = fake.presses
        assert fake.hit(px, py) == 5, f"seed {seed}: pressed ({px:.1f}, {py:.1f}) on the hidden part"


@pytest.mark.parametrize("box, clip", [
    ((360, 300, 120, 30), (0, 300, 280, 30)),  # wholly past the right end of a horizontal strip
    ((20, 100, 200, 30), (20, 100, 300, 0)),   # in a collapsed panel (height 0, overflow hidden)
], ids=["past-strip-end", "collapsed-panel"])
def test_element_its_container_shows_nothing_of_is_refused_with_no_pointer_input(box, clip):
    fake = FakePage(box, [[*clip, False]])
    with pytest.raises(NotClickable) as e:
        click(fake)
    assert str(e.value) == "scrolled out of its container"
    assert fake.mouse == []


class FakePane(FakePage):
    """A results pane at viewport x 0..300, y 300..600 that scrolls vertically, scrolled to `inner`, with a 40 px
    sticky header over its top (node 31). In it a card at content y `top`..`top`+60, x 10..290, clips its content
    (overflow:hidden) and holds element 5 at content y `top`+15, x 20..270, 30 px high. A wheel scrolls the pane only
    with the pointer over it; the page does not scroll."""

    def __init__(self, top, inner):
        self.top, self.inner = top, inner
        super().__init__(None, None, scroller=[0, 300, 300, 300, True])
        self.place()

    def place(self):
        y = 300 + self.top - self.inner
        self.box, self.clips = (20, y + 15, 250, 30), [[10, y, 280, 60, False], self.scroller]

    def hit(self, x, y):
        return 31 if inside(x, y, (0, 300, 300, 40)) else super().hit(x, y)

    async def send(self, method, params=None, **kw):
        if method == "Input.dispatchMouseEvent" and params["type"] == "mouseWheel" and inside(*self.at, self.scroller):
            self.inner = max(0, self.inner + params["deltaY"])
            self.place()
        return await super().send(method, params, **kw)


def test_element_below_a_vertical_scrollers_visible_part_is_still_wheeled_into_it():
    """The card sits 100 px below the pane's bottom edge: the pane is wheeled until the element shows, then pressed."""
    fake = FakePane(top=400, inner=0)
    click(fake)
    [(px, py)] = fake.presses
    assert fake.inner > 0 and fake.hit(px, py) == 5


def test_element_under_the_panes_sticky_header_is_wheeled_over_the_pane_not_its_card():
    """The element sits under the pane's header, inside a card that clips it: the wheel goes toward the pane's middle,
    which clears the header, not the card's, which the header still covers."""
    fake = FakePane(top=200, inner=200)
    click(fake)
    [(px, py)] = fake.presses
    assert fake.inner < 200 and "mouseWheel" in fake.mouse and fake.hit(px, py) == 5


class FakeShell(FakePane):
    """FakePane inside an app shell at viewport x 0..`width`, y 260..600 that clips (overflow:hidden) and does not
    scroll: the pane's list scrolls inside it."""

    def __init__(self, top, inner, width):
        self.width = width
        super().__init__(top, inner)

    def place(self):
        super().place()
        self.clips.append([0, 260, self.width, 340, False])


@pytest.mark.parametrize("width", [300, 120], ids=["shell-as-wide-as-the-pane", "shell-cuts-the-panes-right-side"])
def test_element_below_a_scroller_inside_a_box_that_clips_is_wheeled_in_and_pressed_where_it_shows(width):
    """The shell bounds where the pane shows its list, not where the list can scroll to: the element 100 px below the
    pane's bottom edge is wheeled in, not refused. The shell's width still cuts where it is pressed."""
    for seed in range(5):
        fake = FakeShell(top=400, inner=0, width=width)
        click(fake, seed)
        [(px, py)] = fake.presses
        assert fake.inner > 0 and fake.hit(px, py) == 5, f"seed {seed}: pressed ({px:.1f}, {py:.1f})"


class FakeStrip(FakePage):
    """#182 meets #181: a strip at viewport x 0..280, y 300..330 that scrolls sideways (overflow-x:auto, 200 px to
    scroll), scrolled to `inner`, holds element 5 (120x30) at content x `left`. The page script reports the strip as a
    box that clips the element (CLIPS_JS) and as the strip around it (STRIP_JS). A wheel's deltaX scrolls the strip
    only with the pointer over it."""

    def __init__(self, left):
        self.left, self.inner, self.wheels = left, 0, []
        super().__init__(None, [[0, 300, 280, 30, False]])

    @property
    def box(self):
        return (self.left - self.inner, 300, 120, 30)

    @box.setter
    def box(self, _):
        pass

    async def send(self, method, params=None, **kw):
        if method == "Runtime.callFunctionOn" and params["functionDeclaration"] == page.STRIP_JS:
            return {"result": {"value": [0, 300, 280, 30]}}
        if method == "Input.dispatchMouseEvent" and params["type"] == "mouseWheel":
            self.wheels.append(params["deltaX"])
            if inside(*self.at, (0, 300, 280, 30)):
                self.inner = max(0, min(200, self.inner + params["deltaX"]))
        return await super().send(method, params, **kw)


@pytest.fixture
def no_sleep(monkeypatch):
    async def instant(_):
        pass
    monkeypatch.setattr(page.asyncio, "sleep", instant)


def test_button_wholly_past_the_end_of_a_strip_that_scrolls_sideways_is_wheeled_into_it_and_pressed(no_sleep):
    """The strip shows none of the button (content x 360..480), but a sideways wheel brings it in (#182): it is wheeled,
    not refused `scrolled out of its container`, and the press lands on it."""
    fake = FakeStrip(360)
    click(fake)
    [(px, py)] = fake.presses
    assert fake.inner > 0 and any(fake.wheels) and fake.hit(px, py) == 5


def test_button_partly_shown_at_the_end_of_a_strip_that_scrolls_sideways_is_pressed_where_it_shows(no_sleep):
    """40 of its 120 px show: every press lands on that part, with no wheel."""
    for seed in range(20):
        fake = FakeStrip(240)
        click(fake, seed)
        [(px, py)] = fake.presses
        assert fake.wheels == [] and fake.hit(px, py) == 5, f"seed {seed}: pressed ({px:.1f}, {py:.1f})"
