"""Tab.move_to (#183): every mouseMoved it sends stays inside the viewport Page.getLayoutMetrics reports (the page sees
no document mouseleave), and a click where the pointer already rests sends no mouseMoved at all."""
import asyncio
import random

from abx.page import Tab

VW, VH = 1000, 700


class FakeCDP:
    def __init__(self):
        self.sent = []

    async def send(self, method, params=None, session_id=None, **kw):
        self.sent.append((method, params or {}))
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": VW, "clientHeight": VH, "pageX": 0, "pageY": 0}}
        if method == "Input.dispatchMouseEvent":
            return {}
        raise AssertionError(f"unexpected {method}")


def mouse_events(cdp):
    return [p for m, p in cdp.sent if m == "Input.dispatchMouseEvent"]


def test_moves_between_top_bar_links_stay_inside_viewport():
    cdp = FakeCDP()
    tab = Tab(cdp, "T", "S", mouse=(60.0, 12.0))
    tab.rng = random.Random(0)

    async def go():
        for x in (940.0, 60.0, 940.0, 60.0):
            await tab.move_to(x, 12.0, 400)
    asyncio.run(go())
    pts = [(e["x"], e["y"]) for e in mouse_events(cdp)]
    assert len(pts) >= 40
    assert all(0 <= x < VW and 0 <= y < VH for x, y in pts), [p for p in pts if not 0 <= p[1] < VH][:3]
    assert tab.mouse == (60.0, 12.0)


def test_click_where_pointer_rests_sends_no_move():
    cdp = FakeCDP()
    tab = Tab(cdp, "T", "S", mouse=(640.0, 500.0))
    asyncio.run(tab.click_at(640.0, 500.0))
    ev = mouse_events(cdp)
    assert [e["type"] for e in ev] == ["mousePressed", "mouseReleased"]
    assert all((e["x"], e["y"]) == (640.0, 500.0) for e in ev)
