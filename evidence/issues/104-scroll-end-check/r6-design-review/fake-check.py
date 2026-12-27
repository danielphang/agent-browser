"""#104 design review, loop 6: do main's whole-command `scroll` tests (abx/tests/test_move.py, #288) answer the reads the
design adds to every `scroll`? Each read starts with Tab.hit_at (DOM.getNodeForLocation), then SCROLL_JS through
Tab.call, and the first read walks with DOM.describeNode (design.md 2.2, 2.6). This runs those calls against the two
fakes main's scroll tests use, on main's abx and main's tests ($MAIN_SRC = git archive origin/main abx/abx abx/tests)."""
import asyncio
import os
import sys
from pathlib import Path

src = Path(os.environ["MAIN_SRC"]) / "abx"
sys.path[:0] = [str(src), str(src / "tests")]
from abx.page import Tab  # noqa: E402
import test_move  # noqa: E402

SCROLL_JS_STANDIN = "function (first) { return first ? null : [0, true, true]; }"


async def probe(fake, name):
    tab = Tab(fake, "T", "S", mouse=(500.0, 350.0))
    for what, call in [("Tab.hit_at (every read)", lambda: tab.hit_at(500.0, 350.0)),
                       ("Tab.call(7, SCROLL_JS) (every read)", lambda: tab.call(7, SCROLL_JS_STANDIN, {"value": False})),
                       ("DOM.describeNode(...)['node'] (the walk)",
                        lambda: _describe(tab))]:
        try:
            print(f"{name:9} {what}: returns {await call()!r}")
        except Exception as e:  # noqa: BLE001 - the point is which exception type
            print(f"{name:9} {what}: raises {type(e).__name__}: {e}")


async def _describe(tab):
    return (await tab.send("DOM.describeNode", {"objectId": "obj-7", "depth": 0}))["node"]


asyncio.run(probe(test_move.Chrome(), "Chrome"))
asyncio.run(probe(test_move.Hoverable(), "Hoverable"))
