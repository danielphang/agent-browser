"""When does Tab.settle(nav_s=1.5) (what `type --settle` runs) return on a page whose list appears `at` s after it
starts, with nothing changing before? Fake clock, as abx/tests/test_settle.py drives it.

uv run --project abx python evidence/issues/345-type-settle/r1-coder/slow-list.py
"""
import asyncio
import types

from abx import page


def settle_on(at):
    now = [0.0]

    async def sleep(s):
        now[0] += s

    async def read(expr, default, wait=5.0):
        shown = now[0] >= at
        return ["http://x/", 60 if shown else 20, "complete", 2 if shown else 1]

    page.asyncio = types.SimpleNamespace(sleep=sleep)
    page.time = types.SimpleNamespace(monotonic=lambda: now[0])
    tab = page.Tab(None, "T", "S")
    tab.read = read
    done = asyncio.run(tab.settle(nav_s=1.5))
    return done, round(now[0], 2), now[0] >= at


for at in (0.9, 1.4, 1.6, 2.0, 3.0):
    done, secs, seen = settle_on(at)
    print(f"list appears {at:.1f} s after settle starts: settle returns {done!r} at {secs:.1f} s; list in the page then: {seen}")
