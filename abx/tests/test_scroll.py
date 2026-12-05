"""#104: `abx scroll` stops once two screenfuls in a row moved nothing, and says how far it went.
Fakes stand in for Chrome; the real-Chrome proof is stealth-check/t_abx.py (www/longlist.html)."""
import asyncio

import pytest

from abx import cli, page
from abx.cdp import CDPError
from abx.page import Tab

SCREEN = 800  # viewport height in the fake: one batch of wheel steps


class FakeChrome:
    """Viewport 1200x800. Each isolated-world read of how far the scroll moved (Runtime.evaluate) answers the next of
    `moves`, then `rest` forever (None = cannot tell, e.g. a frame under the pointer; CDPError = raise it)."""

    def __init__(self, moves=(), rest=0):
        self.moves, self.rest, self.wheel = list(moves), rest, []

    async def send(self, method, params=None, **kw):
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": 1200, "clientHeight": SCREEN, "pageX": 0, "pageY": 0}}
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 7}
        if method == "Runtime.evaluate":
            v = self.moves.pop(0) if self.moves else self.rest
            if v is CDPError:
                raise CDPError("Cannot find context with specified id")
            return {"result": {"type": "number", "value": v} if v is not None else {"type": "object", "value": None}}
        if method == "Input.dispatchMouseEvent":
            assert params["type"] == "mouseWheel"
            self.wheel.append(params["deltaY"])
            return {}
        raise AssertionError(f"unexpected {method}")


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    async def sleep(_):
        pass
    monkeypatch.setattr(page.asyncio, "sleep", sleep)


def scroll(chrome, px):
    return asyncio.run(Tab(chrome, "T", "S", mouse=(600, 400)).scroll(px))


def test_stops_after_two_screenfuls_that_moved_nothing():
    """Nothing below: `scroll down 20000` wheels at most two screenfuls, not 20000 px (the 15 s case in #104)."""
    c = FakeChrome(rest=0)
    assert scroll(c, 20000) == (0, True)
    assert 0 < sum(c.wheel) <= 2 * SCREEN


def test_scrolls_the_whole_amount_while_the_page_keeps_moving():
    c = FakeChrome(rest=SCREEN)
    moved, at_end = scroll(c, 5000)
    assert sum(c.wheel) == pytest.approx(5000, abs=0.5)
    assert at_end is False and moved > 0


def test_one_still_screenful_is_not_the_end():
    """A lazy list: at the bottom for one screenful, then the page grows and moves again."""
    c = FakeChrome(moves=[0, SCREEN, SCREEN, 0, 300, SCREEN, 0, 0], rest=0)  # first read is the baseline
    assert scroll(c, 20000) == (2700, True)
    assert sum(c.wheel) == pytest.approx(7 * SCREEN, abs=0.5)


def test_up_reports_signed_movement_and_wheels_up():
    c = FakeChrome(moves=[0, -SCREEN, -500], rest=0)
    assert scroll(c, -20000) == (-1300, True)
    assert all(d < 0 for d in c.wheel)


def test_wheel_steps_keep_their_human_shape():
    c = FakeChrome(rest=SCREEN)
    scroll(c, 3000)
    assert all(0 < d <= 120 for d in c.wheel)
    assert sum(1 for d in c.wheel if d < 80) <= 3000 // SCREEN + 1  # only each batch's last step may be short


@pytest.mark.parametrize("rest", [None, CDPError])
def test_unmeasurable_scroll_never_stops_early(rest):
    """A frame under the pointer (or a read that fails) is not "nothing moved": the whole amount is wheeled."""
    c = FakeChrome(rest=rest)
    assert scroll(c, 3000) == (None, False)
    assert sum(c.wheel) == pytest.approx(3000, abs=0.5)


@pytest.mark.parametrize("moved, at_end, px, line", [
    (1234.4, True, 20000, "scrolled: 1234px (at bottom)"),
    (-800, True, -20000, "scrolled: 800px (at top)"),
    (600, False, 600, "scrolled: 600px"),
    (0, True, 20000, "scrolled: 0px (at bottom)"),
    (None, False, 600, "scrolled: ? (could not measure the scroll under the pointer)"),
])
def test_scrolled_line(moved, at_end, px, line):
    assert cli.scrolled_line(moved, at_end, px) == line
