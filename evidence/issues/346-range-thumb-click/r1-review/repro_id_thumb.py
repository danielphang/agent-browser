"""R346-1 reproduction: a range <input id="thumb"> gets main's press point (anywhere on the track), because
Tab.thumb's `_parts(node, "id", "thumb")` checks the input node itself before its user-agent shadow tree.
Uses test_range_click.py's fake Chrome (Chrome 158's describeNode shape, r1-coder/describe-range.txt), changing only
the input's own id attribute. Run from abx/: uv run python <this file>"""
import asyncio
import random
import sys

sys.path.insert(0, "tests")
import test_range_click as t  # noqa: E402
from abx.page import Tab  # noqa: E402


class IdThumbCDP(t.RangeCDP):
    def described(self):
        node = super().described()
        node["attributes"] += ["id", "thumb"]  # <input type=range id=thumb ...>
        return node


async def instant(_):
    pass

t.page.asyncio.sleep = instant
for label, cls in (("input id=low  ", t.RangeCDP), ("input id=thumb", IdThumbCDP)):
    inside = 0
    for seed in range(20):
        cdp = cls(t.LAYOUTS["low"])
        tab = Tab(cdp, "T", "S")
        tab.rng = random.Random(seed)
        asyncio.run(tab.click_node(t.INPUT))
        x, y, w, h = t.LAYOUTS["low"][2]
        p = t.buttons(cdp)[0]
        inside += x <= p["x"] < x + w and y <= p["y"] < y + h
    print(f"{label}: press inside the thumb box in {inside} of 20 seeded clicks; thumb() ->",
          asyncio.run(Tab(cls(t.LAYOUTS['low']), 'T', 'S').thumb(t.INPUT)), f"(thumb is {t.THUMB}, input {t.INPUT})")
