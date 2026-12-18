"""Run every test in tests/test_sticky_click.py N times (fresh unseeded rng each time) and count failures."""
import collections, sys, traceback
sys.path.insert(0, "tests")
import test_sticky_click as t
from abx import page

async def instant(_):
    pass
page.asyncio.sleep = instant
n = int(sys.argv[1])
fails = collections.Counter()
for name in sorted(k for k in dir(t) if k.startswith("test_")):
    for _ in range(n):
        try:
            getattr(t, name)()
        except Exception:
            fails[name] += 1
            if fails[name] == 1:
                traceback.print_exc(limit=2)
    print(f"{name}: {n - fails[name]}/{n} passed")
print("total failures:", sum(fails.values()))
