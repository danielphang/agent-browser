#!/usr/bin/env python3
"""Verifier r2 (#1): the three regressions found in real Chrome (settle_repro.jsonl, settle_trace.txt), replayed
against Tab.settle on a fake clock, for whichever abx is on sys.path (run with --project <branch or base abx>).
Each case is a candidate unit test for the coder; 'want' is what a correct settle should do.
usage: uv run --project <abx project> python <this>
"""
import asyncio, types
from abx import page

def run(state, **kw):
    now = [0.0]
    async def sleep(s): now[0] += s
    async def read(expr, default, wait=5.0):
        v = state(now[0])
        return v if "getElementsByTagName" in expr else v[:3]   # base polls 3 fields
    page.asyncio = types.SimpleNamespace(sleep=sleep)
    page.time = types.SimpleNamespace(monotonic=lambda: now[0])
    tab = page.Tab(None, "T", "S"); tab.read = read
    ok = asyncio.run(tab.settle(**kw))
    return ok, round(now[0], 2)

CASES = [
    ("hidden-nodes: text static, +1 invisible element / 200 ms forever (open, max 20 s)",
     lambda t: ["http://x/", 45, "complete", 10 + int(t / 0.2)], dict(max_s=20), "settle <= 1.5 s (base: ~0.9 s)"),
    ("stream-carousel: carousel (slides 37/7 chars, 3 s each) + answer +4 chars / 300 ms for 5 s, then stops (open)",
     lambda t: ["http://x/", 20 + (37, 7)[int(t / 3) % 2] + 4 * min(int(t / 0.3), 16), "complete", 9], dict(max_s=20),
     "not before 4.8 s (answer still streaming); a timeout is the old bug"),
    ("refilter: same href; old 12 rows (len 178) kept 0.4 s, cleared, new rows +13 chars / 300 ms until 4.0 s (click)",
     lambda t: ["http://x/", 178 if t < 0.4 else 20 + 13 * min(int((t - 0.4) / 0.3) + 1, 12), "complete",
                21 if t < 0.4 else 9 + min(int((t - 0.4) / 0.3) + 1, 12)], dict(nav_s=1.5),
     "not before 4.0 s (rows still rendering)"),
]
for name, state, kw, want in CASES:
    ok, secs = run(state, **kw)
    print(f"{name}\n   settled={ok} at {secs} s   want: {want}")
