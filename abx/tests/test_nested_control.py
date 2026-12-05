"""#165: a click on a card ref must not press a control inside the card (its own "Add to cart" button) and report ok.

A fake CDP stands in for the page: card 10 is a 320x200 box at (100, 100); its own button 11 fills `button` (a rect in
page px), and a foreign overlay 20 fills `cover`. Hit-testing a point returns the node there. The page's answer to
COVER_JS for a hit on the button is what Chrome's walk returns for a control inside the element
(`covered by its own button "Add to cart"`); for the overlay, main's `covered by div`. Which nodes Chrome counts as a
control of the card's own, and that a menu item wrapping its link is not one, is proven in real Chrome by
stealth-check/t_abx.py (#165 checks on card.html)."""
import asyncio
import random

import pytest

from abx import page
from abx.page import NotClickable, Tab

CARD = (100.0, 100.0, 320.0, 200.0)
BOTTOM_HALF = (100.0, 200.0, 320.0, 100.0)
OWN = 'covered by its own button "Add to cart"'
AX = [{"nodeId": "1", "role": {"value": "RootWebArea"}, "name": {"value": "card"}, "childIds": ["10", "20"],
       "backendDOMNodeId": 1, "ignored": False, "properties": []},
      {"nodeId": "10", "parentId": "1", "role": {"value": "link"}, "name": {"value": "Red shoe"}, "childIds": ["11"],
       "backendDOMNodeId": 10, "ignored": False, "properties": []},
      {"nodeId": "11", "parentId": "10", "role": {"value": "button"}, "name": {"value": "Add to cart"},
       "childIds": [], "backendDOMNodeId": 11, "ignored": False, "properties": []},
      {"nodeId": "20", "parentId": "1", "role": {"value": "generic"}, "name": {"value": ""}, "childIds": [],
       "backendDOMNodeId": 20, "ignored": False, "properties": []}]


def inside(rect, x, y):
    return rect is not None and rect[0] <= x < rect[0] + rect[2] and rect[1] <= y < rect[1] + rect[3]


class FakeCDP:
    """`reveal`: the button only shows once the pointer has moved (a card that shows "Add to cart" on hover)."""

    def __init__(self, button=None, cover=None, reveal=False):
        self.button, self.cover, self.reveal, self.moved = button, cover, reveal, False
        self.sent, self.hits = [], []

    async def send(self, method, params=None, session_id=None, **kw):
        params = params or {}
        self.sent.append((method, params))
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 7}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": f"obj{params['backendNodeId']}"}}
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": 1000, "clientHeight": 800, "pageX": 0, "pageY": 0}}
        if method == "DOM.getContentQuads":
            x, y, w, h = CARD
            return {"quads": [[x, y, x + w, y, x + w, y + h, x, y + h]]}
        if method == "DOM.getNodeForLocation":
            x, y = params["x"], params["y"]
            hit = (20 if inside(self.cover, x, y) else
                   11 if inside(self.button, x, y) and (self.moved or not self.reveal) else 10)
            self.hits.append(hit)
            return {"backendNodeId": hit, "frameId": "T"}
        if method == "Accessibility.getFullAXTree":
            return {"nodes": AX}
        if method == "Runtime.callFunctionOn":
            fn = params["functionDeclaration"]
            if fn == page.SCROLLER_JS:
                return {"result": {"value": None}}
            if fn == page.COVER_JS:
                hit = params["arguments"][0]["objectId"]
                return {"result": {"value": {"obj11": OWN, "obj20": "covered by div"}[hit]}}
            if fn == page.SPANS_JS:
                return {"result": {"value": False}}
            return {"result": {"value": ""}}
        if method == "Input.dispatchMouseEvent":
            self.moved = self.moved or params["type"] == "mouseMoved"
            return {}
        raise AssertionError(method)


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    async def instant(_):
        pass
    monkeypatch.setattr(page.asyncio, "sleep", instant)


def presses(cdp):
    return [(p["x"], p["y"]) for m, p in cdp.sent if m == "Input.dispatchMouseEvent" and p["type"] == "mousePressed"]


def click(cdp, seed, press=True):
    tab = Tab(cdp, "T", "S")
    tab.rng = random.Random(seed)
    asyncio.run(tab.click_node(10, press=press))


@pytest.mark.parametrize("seed", range(40))
def test_press_lands_on_the_card_never_on_its_own_button(seed):
    cdp = FakeCDP(button=BOTTOM_HALF)
    click(cdp, seed)
    assert len(presses(cdp)) == 1
    assert not inside(BOTTOM_HALF, *presses(cdp)[0]) and inside(CARD, *presses(cdp)[0])


def test_the_seeds_do_draw_points_on_the_button():
    """The test above is not vacuous: about half its first points are on the button and must be drawn again."""
    firsts = []
    for seed in range(40):
        cdp = FakeCDP(button=BOTTOM_HALF)
        click(cdp, seed)
        firsts.append(cdp.hits[0])
    assert firsts.count(11) >= 10


def test_no_free_point_is_refused_naming_the_button_and_nothing_pressed():
    cdp = FakeCDP(button=CARD)
    with pytest.raises(NotClickable) as e:
        click(cdp, 0)
    assert str(e.value) == OWN
    assert presses(cdp) == []


@pytest.mark.parametrize("seed", range(20))
def test_button_revealed_under_the_pointer_by_the_hover_is_avoided(seed):
    """The pointer reaches a free point, the hover shows "Add to cart" there: draw again, never press it."""
    cdp = FakeCDP(button=BOTTOM_HALF, reveal=True)
    click(cdp, seed)
    assert len(presses(cdp)) == 1
    assert not inside(BOTTOM_HALF, *presses(cdp)[0]) and inside(CARD, *presses(cdp)[0])


def test_a_foreign_cover_is_still_refused_at_once():
    """An overlay that is not part of the card (a sticky bar over its top half) is refused as before, never dodged:
    the agent has to deal with it (close a banner) before clicking."""
    for seed in range(40):
        cdp = FakeCDP(cover=(100.0, 100.0, 320.0, 100.0))
        tab = Tab(cdp, "T", "S")
        tab.rng = random.Random(seed)
        try:
            asyncio.run(tab.click_node(10))
        except NotClickable as e:
            assert str(e) == "covered by div" and presses(cdp) == [] and cdp.hits == [20]
            return
    raise AssertionError("no seed drew a first point under the overlay")


def test_hover_on_the_cards_own_button_hovers_the_card():
    """A hover presses nothing, and the pointer on the card's own button is on the card (V3): no refusal, no press,
    the pointer rests inside the card."""
    cdp = FakeCDP(button=CARD)
    click(cdp, 0, press=False)
    moves = [(p["x"], p["y"]) for m, p in cdp.sent if m == "Input.dispatchMouseEvent" and p["type"] == "mouseMoved"]
    assert presses(cdp) == [] and moves and inside(CARD, *moves[-1])


def test_a_point_half_a_pixel_above_the_button_is_not_pressed(monkeypatch):
    """Chrome presses the nearest whole pixel (y 199.7 lands on y 200, the button's first row: rf1-coder/edge.txt), so
    a point there counts as on the button and is drawn again; the press lands where the second point is."""
    points = iter([(0.5, (199.7 - CARD[1]) / CARD[3]), (0.5, 0.3)])
    monkeypatch.setattr(page.human, "click_point", lambda box, rng: next(points))
    cdp = FakeCDP(button=BOTTOM_HALF)
    click(cdp, 0)
    (x, y), = presses(cdp)
    assert not inside(BOTTOM_HALF, round(x), round(y)) and (round(x), round(y)) == (260, 160)
