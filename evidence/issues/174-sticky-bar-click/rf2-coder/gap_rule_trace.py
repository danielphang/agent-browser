import asyncio, sys
sys.path.insert(0, "tests")
import test_sticky_click as t
from abx import page
from abx.page import Tab, NotClickable

async def instant(_): pass
page.asyncio.sleep = instant
orig = Tab._wheel_toward
async def traced(self, py, sc, vw, vh, cover=None, px=None, gap=float("inf")):
    r = await orig(self, py, sc, vw, vh, cover, px, gap)
    print(f"  pass: py={py:.1f} area={sc} prev_gap={gap:.1f} -> returned {r} page scroll now {fake.scroll:.1f}")
    return r
Tab._wheel_toward = traced
fake = t.FakeFrameWithItsOwnBar(320)
top = Tab(fake, "T", "S", mouse=(400.0, 300.0))
try:
    asyncio.run(Tab(fake, "FA", "S", parent=top, owner=14, key=1).click_node(9))
except NotClickable as e:
    print("refused:", e, "final scroll", fake.scroll)
