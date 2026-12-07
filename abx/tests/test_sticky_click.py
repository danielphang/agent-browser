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
