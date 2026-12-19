"""Edges of the #189 limit on a fake clock, against the branch's pace.py (as cli.Run builds the Pacer:
max_wait=float(ABX_MAX_WAIT)).
1. ABX_MAX_WAIT values float() accepts but that are not a sane limit: nan, inf, -1, 0, on a site with no wait due.
2. The message at the edge: a wait of 540.4 s under the 540 s default.
3. The residual of the #189 bug when the agent's tool timeout is under ABX_MAX_WAIT (Claude Code's Bash default is
   120 s when no timeout is passed): cap 1 per 5m, retry every 120 s, each wait over 120 s killed.

Usage: python pacer_edges.py <dir holding the abx package>"""
import random
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, sys.argv[1])
from abx import pace  # noqa: E402

T0 = 1_800_000_000.0


class Killed(Exception):
    pass


class Clock:
    def __init__(self, timeout=None):
        self.t, self.timeout = T0, timeout

    def clock(self):
        return self.t

    def sleep(self, s):
        if self.timeout is not None and s > self.timeout:
            self.t += self.timeout
            raise Killed(s)
        self.t += s


def pacer(c, max_wait, caps=None):
    p = pace.Pacer(Path(tempfile.mkdtemp()) / "pacing.json", clock=c.clock, sleep=c.sleep, rng=random.Random(0),
                   env={}, max_wait=max_wait)
    if caps:
        with p._state() as st:
            st["caps"] = caps
    return p


print("1. odd ABX_MAX_WAIT values, first act on a fresh site (no wait due):")
for value in ("nan", "inf", "-1", "0"):
    c = Clock()
    p = pacer(c, float(value))
    try:
        print(f"   {value:>4}: first act waited {p.before('site.test'):.0f}s", end="")
        p.after("act", "site.test")
        c.t += 1
        p.response("site.test", 429)
        for _ in range(4):
            p.response("site.test", 429)  # 5th 429 in a row: a 1920-2304 s hold
        print(f"; after five 429s, next act waited {p.before('site.test'):.0f}s (not refused)")
    except pace.TooLong as e:
        print(f" -> TooLong: {e}")

print("2. a 540.4 s wait under the 540 s default:")
c = Clock()
p = pacer(c, pace.MAX_WAIT_S)
with p._state() as st:
    st["next"]["site.test"] = T0 + 540.4
try:
    p.before("site.test")
    print("   slept")
except pace.TooLong as e:
    print(f"   TooLong: {e}")

print("3. tool timeout 120 s (no timeout passed to Bash), default ABX_MAX_WAIT 540, cap 1 per 5m, retry every 120 s:")
c = Clock(timeout=120)
p = pacer(c, pace.MAX_WAIT_S, {"*": {"5m": 1}})
p.before("site.test")
p.after("act", "site.test")
for attempt in range(1, 9):
    start = c.t
    try:
        waited = p.before("site.test")
        p.after("act", "site.test")
        outcome = f"ACTED after {waited:.0f}s"
    except Killed as e:
        outcome = f"killed at +120 s while waiting {e.args[0]:.0f}s"
    except pace.TooLong as e:
        outcome = f"refused: {e}"
        c.t += 120
    hist = [round(x - T0) for x in p._state().__enter__()["hist"]["site.test"]]
    print(f"   attempt {attempt} t=+{start - T0:.0f}s: {outcome}; hist={hist}")
    if outcome.startswith("ACTED"):
        break
