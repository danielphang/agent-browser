"""#174: a click point under a fixed or sticky bar (header, footer) is wheeled toward the middle of the viewport, as a
person would scroll it, and the element is clicked there. What a wheel cannot clear is still refused with nothing
pressed: a full-page backdrop (at once, no wheel), a cover already mid-screen (no wheel), a cover that moves with the
element, the end of the page. A fake page stands in for Chrome; the real-Chrome proof is stealth-check/t_abx.py
"sticky: ..." on www/sticky.html."""
import asyncio

import pytest

from abx import page
from abx.page import NotClickable, Tab

VW, VH = 800, 600


class FakePage:
    """Element 5, 100x30 at page x 100 and page y `top`, in an 800x600 viewport scrolled to `scroll`; a mouse wheel
    scrolls it, within 0..`max_scroll`. The hit test at viewport y `vy` lands on node 30 (`covered by <tag>`, a viewport
    spanning backdrop with `spans`) when `covered(vy, el_vy)`, `el_vy` being the element's top in the viewport."""

    def __init__(self, top, covered, *, scroll=0, max_scroll=3000, tag="header", spans=False):
        self.top, self.covered, self.scroll, self.max_scroll = top, covered, scroll, max_scroll
        self.tag, self.spans, self.mouse, self.presses = tag, spans, [], []

    @property
    def el_vy(self):
        return self.top - self.scroll

    async def send(self, method, params=None, **kw):
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 7}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": f"obj{params['backendNodeId']}"}}
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": VW, "clientHeight": VH, "pageX": 0, "pageY": self.scroll}}
        if method == "DOM.getContentQuads":
            y = self.el_vy
            return {"quads": [[100, y, 200, y, 200, y + 30, 100, y + 30]]}
        if method == "DOM.getNodeForLocation":
            return {"backendNodeId": 30 if self.covered(params["y"] - self.scroll, self.el_vy) else 5, "frameId": "T"}
        if method == "Accessibility.getFullAXTree":
            return {"nodes": []}
        if method == "Runtime.callFunctionOn":
            fn = params["functionDeclaration"]
            if fn == page.COVER_JS:
                return {"result": {"value": f"covered by {self.tag}"}}
            if fn == page.SPANS_JS:
                return {"result": {"value": self.spans}}
            if fn == page.SCROLLER_JS:
                return {"result": {"value": None}}
            return {"result": {"value": ""}}  # STYLE_JS, BLOCKED_JS: shown and reachable
        if method == "Input.dispatchMouseEvent":
            self.mouse.append(params["type"])
            if params["type"] == "mouseWheel":
                self.scroll = max(0, min(self.max_scroll, self.scroll + params["deltaY"]))
            if params["type"] == "mousePressed":
                self.presses.append((params["y"], self.el_vy))
            return {}
        raise AssertionError(method)


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    async def instant(_):
        pass
    monkeypatch.setattr(page.asyncio, "sleep", instant)


def click(fake):
    asyncio.run(Tab(fake, "T", "S", mouse=(400.0, 300.0)).click_node(5))


def under_header(vy, el_vy):
    return vy < 120


def under_footer(vy, el_vy):
    return vy >= VH - 90


def test_element_under_a_fixed_header_is_wheeled_clear_then_clicked():
    """The issue's case: after `abx scroll down 300`, a row at page y 340 sits at viewport y 40..70, under the bar."""
    fake = FakePage(340, under_header, scroll=300)
    click(fake)
    assert "mouseWheel" in fake.mouse and fake.scroll < 300
    [(py, el_vy)] = fake.presses
    assert el_vy <= py < el_vy + 30 and not under_header(py, el_vy)


def test_element_under_a_fixed_footer_is_wheeled_clear_then_clicked():
    fake = FakePage(VH - 70, under_footer)
    click(fake)
    assert "mouseWheel" in fake.mouse and fake.scroll > 0
    [(py, el_vy)] = fake.presses
    assert el_vy <= py < el_vy + 30 and not under_footer(py, el_vy)


def test_element_under_a_full_page_backdrop_is_refused_at_once():
    """D9: a backdrop spanning the viewport covers the middle too: no wheel, no pointer input at all."""
    fake = FakePage(VH - 70, lambda vy, el_vy: True, tag="div", spans=True)
    with pytest.raises(NotClickable) as e:
        click(fake)
    assert str(e.value) == "covered by div"
    assert fake.mouse == [] and fake.scroll == 0


def test_element_covered_mid_screen_is_refused_without_a_wheel():
    """Already where a wheel would bring it: scrolling cannot clear the cover."""
    fake = FakePage(VH // 2 - 15, lambda vy, el_vy: VH // 2 - 60 <= vy < VH // 2 + 60, tag="div")
    with pytest.raises(NotClickable) as e:
        click(fake)
    assert str(e.value) == "covered by div"
    assert "mouseWheel" not in fake.mouse and fake.presses == []


def test_cover_that_moves_with_the_element_is_refused_with_at_most_one_trip_to_the_middle():
    """An overlay on the element itself (the probe's covered honeypot) follows it wherever it is wheeled."""
    fake = FakePage(VH - 70, lambda vy, el_vy: el_vy <= vy < el_vy + 30, tag="div")
    with pytest.raises(NotClickable) as e:
        click(fake)
    assert str(e.value) == "covered by div"
    assert fake.presses == [] and fake.scroll <= VH / 2


def test_element_under_the_footer_at_the_end_of_the_page_keeps_the_covers_reason():
    """The page cannot scroll further: the box stops moving and the refusal names the bar, not `off-screen`."""
    fake = FakePage(VH - 70, under_footer, max_scroll=0, tag="footer")
    with pytest.raises(NotClickable) as e:
        click(fake)
    assert str(e.value) == "covered by footer"
    assert fake.presses == []


class FakeScroller(FakePage):
    """FakePage's element in a scroll container at viewport x 0..300, y 300..600 (off the page centre) scrolled to
    `inner`: content y `top` sits at viewport y 300 + `top` - `inner`. A wheel scrolls the container only with the
    pointer over it; the page itself does not scroll."""

    def __init__(self, top, covered, inner):
        super().__init__(top, covered, max_scroll=0)
        self.inner, self.at = inner, (400.0, 300.0)

    @property
    def el_vy(self):
        return 300 + self.top - self.inner

    async def send(self, method, params=None, **kw):
        if method == "Runtime.callFunctionOn" and params["functionDeclaration"] == page.SCROLLER_JS:
            return {"result": {"value": [0, 300, 300, 300]}}
        if method == "Input.dispatchMouseEvent" and params["type"] == "mouseMoved":
            self.at = (params["x"], params["y"])
        if method == "Input.dispatchMouseEvent" and params["type"] == "mouseWheel" and self.at[0] < 300 <= self.at[1]:
            self.inner = max(0, self.inner + params["deltaY"])
        return await super().send(method, params, **kw)


def test_element_under_a_scroll_containers_sticky_header_is_wheeled_over_that_container():
    """A results pane with its own 40 px sticky header, off the page centre: the wheel has to go over the pane."""
    fake = FakeScroller(210, lambda vy, el_vy: 300 <= vy < 340, inner=200)
    click(fake)
    [(py, el_vy)] = fake.presses
    assert fake.inner < 200 and el_vy <= py < el_vy + 30 and py >= 340


def test_element_under_a_header_taller_than_a_quarter_of_the_viewport_is_wheeled_clear_then_clicked():
    """r1 verifier V3: a 200 px header on a 600 px viewport, the row at viewport y 160..190, within a quarter of the
    viewport of its middle: the middle itself is clear, so a wheel brings the row out from under the header."""
    fake = FakePage(460, lambda vy, el_vy: vy < 200, scroll=300)
    click(fake)
    [(py, el_vy)] = fake.presses
    assert "mouseWheel" in fake.mouse and el_vy <= py < el_vy + 30 and py >= 200


class FakePaneUnderPageHeader(FakeScroller):
    """FakeScroller's pane under a page-level fixed header over viewport y 0..340, its top 40 px included: a wheel with
    the pointer over the header goes to the page, which does not scroll, and the pane stays put."""

    async def send(self, method, params=None, **kw):
        if method == "Input.dispatchMouseEvent" and params["type"] == "mouseWheel" and self.at[1] < 340:
            return await FakePage.send(self, method, params, **kw)
        return await super().send(method, params, **kw)


def test_pointer_resting_on_a_page_header_inside_the_panes_box_is_moved_onto_the_pane_before_the_wheel():
    """r1 verifier V2: the pointer rests over the header, inside the pane's on-screen box; the wheel must still reach
    the pane, so the row under the header is clicked rather than refused."""
    fake = FakePaneUnderPageHeader(210, lambda vy, el_vy: vy < 340, inner=200)
    fake.at = (100.0, 320.0)
    asyncio.run(Tab(fake, "T", "S", mouse=fake.at).click_node(5))
    [(py, el_vy)] = fake.presses
    assert fake.inner < 200 and el_vy <= py < el_vy + 30 and py >= 340


class FakeFrame:
    """A page scrolled to `scroll` with a 120 px sticky header (node 30) over an in-process iframe (owner node 14,
    frame FA) at page y 420..820, x 0..600, that does not scroll itself, so a wheel over it scrolls the page. The
    frame's element 9 is 100x30 at frame y 30. Hit tests through the page return the frame's nodes with its frame id."""

    def __init__(self, scroll):
        self.scroll, self.mouse, self.presses = scroll, [], []

    @property
    def frame_vy(self):
        return 420 - self.scroll

    async def send(self, method, params=None, **kw):
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": params["frameId"]}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": str(params["backendNodeId"])}}
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": VW, "clientHeight": VH, "pageX": 0, "pageY": self.scroll}}
        if method == "DOM.getContentQuads":
            y = self.frame_vy + 30
            return {"quads": [[20, y, 120, y, 120, y + 30, 20, y + 30]]}
        if method == "DOM.getNodeForLocation":
            vy = params["y"] - self.scroll
            if vy < 120:
                return {"backendNodeId": 30, "frameId": "T"}
            if 0 <= params["x"] < 600 and self.frame_vy <= vy < self.frame_vy + 400:
                inside = 20 <= params["x"] < 120 and self.frame_vy + 30 <= vy < self.frame_vy + 60
                return {"backendNodeId": 9 if inside else 40, "frameId": "FA"}
            return {"backendNodeId": 50, "frameId": "T"}
        if method == "Accessibility.getFullAXTree":
            return {"nodes": []}
        if method == "Runtime.callFunctionOn":
            fn, node = params["functionDeclaration"], int(params["objectId"])
            if fn == page.FRAME_BOX_JS and node == 14:
                return {"result": {"value": [0, self.frame_vy, 600, 400]}}
            if fn == page.COVER_JS and params["arguments"][0]["objectId"] == "30":
                return {"result": {"value": "covered by header"}}
            if fn in (page.SPANS_JS, page.SCROLLER_JS):
                return {"result": {"value": None}}
            return {"result": {"value": ""}}
        if method == "Input.dispatchMouseEvent":
            self.mouse.append(params["type"])
            if params["type"] == "mouseWheel":
                self.scroll = max(0, self.scroll + params["deltaY"])
            if params["type"] == "mousePressed":
                self.presses.append((params["y"], self.frame_vy + 30))
            return {}
        raise AssertionError(method)


def test_element_in_a_frame_under_the_pages_sticky_header_is_wheeled_clear_then_clicked():
    """r1 verifier V1: after a scroll of 400 the frame's element sits at viewport y 50..80, under the page's header;
    the page is wheeled (over the frame) and the element is pressed below the header."""
    fake = FakeFrame(400)
    top = Tab(fake, "T", "S", mouse=(400.0, 300.0))
    asyncio.run(Tab(fake, "FA", "S", parent=top, owner=14, key=1).click_node(9))
    [(py, el_vy)] = fake.presses
    assert "mouseWheel" in fake.mouse and fake.scroll < 400 and el_vy <= py < el_vy + 30 and py >= 120


class FakeChainingFrame(FakeFrame):
    """FakeFrame where the page counts the wheel events it receives itself: those with the pointer over its own nodes.
    A wheel over the frame still scrolls the page (the frame cannot scroll), but the page sees no wheel event for that
    scroll, the scroll-with-no-wheel a page script reads as a programmatic scroll (TELLS.md C7/C11)."""

    def __init__(self, scroll):
        super().__init__(scroll)
        self.at, self.page_wheels, self.frame_wheels = (400.0, 300.0), 0, 0

    async def send(self, method, params=None, **kw):
        if method == "Input.dispatchMouseEvent" and params["type"] == "mouseMoved":
            self.at = (params["x"], params["y"])
        if method == "Input.dispatchMouseEvent" and params["type"] == "mouseWheel":
            hit = await super().send("DOM.getNodeForLocation", {"x": self.at[0], "y": self.at[1] + self.scroll})
            if hit["frameId"] == "T":
                self.page_wheels += 1
            else:
                self.frame_wheels += 1
        return await super().send(method, params, **kw)


def test_frame_under_the_pages_sticky_header_is_wheeled_with_the_pointer_over_the_page_not_the_frame():
    """The page scrolls, so the page itself must get the wheel events: none may go over the frame and chain."""
    fake = FakeChainingFrame(400)
    top = Tab(fake, "T", "S", mouse=fake.at)
    asyncio.run(Tab(fake, "FA", "S", parent=top, owner=14, key=1).click_node(9))
    [(py, el_vy)] = fake.presses
    assert fake.page_wheels > 0 and fake.frame_wheels == 0 and el_vy <= py < el_vy + 30 and py >= 120


class FakeFrameWithItsOwnBar(FakeFrame):
    """FakeFrame without the page's header: the frame, which cannot scroll, has its own 100 px fixed header (node 31)
    over its element. Every wheel scrolls the page and carries the frame, its bar and the element together."""

    async def send(self, method, params=None, **kw):
        if method == "DOM.getNodeForLocation":
            vy = params["y"] - self.scroll
            if 0 <= params["x"] < 600 and self.frame_vy <= vy < self.frame_vy + 100:
                return {"backendNodeId": 31, "frameId": "FA"}
            if not (0 <= params["x"] < 600 and self.frame_vy <= vy < self.frame_vy + 400):
                return {"backendNodeId": 50, "frameId": "T"}
        if (method == "Runtime.callFunctionOn" and params["functionDeclaration"] == page.COVER_JS
                and params["arguments"][0]["objectId"] == "31"):
            return {"result": {"value": "covered by header"}}
        return await super().send(method, params, **kw)


def test_element_under_its_frames_own_bar_is_refused_after_at_most_one_trip_to_the_frames_middle():
    """r2 verifier R2-1: the frame sits at viewport y 100..500, its element at 130..160 under the frame's own bar. A
    wheel moves the frame's middle along with the element, so the element never nears it: one trip (at most the 170 px
    from the element to the frame's middle) and the cover's refusal, not a page scrolled to its top."""
    fake = FakeFrameWithItsOwnBar(320)
    top = Tab(fake, "T", "S", mouse=(400.0, 300.0))
    with pytest.raises(NotClickable) as e:
        asyncio.run(Tab(fake, "FA", "S", parent=top, owner=14, key=1).click_node(9))
    assert str(e.value) == "covered by header"
    assert fake.presses == [] and 320 - fake.scroll <= 170
