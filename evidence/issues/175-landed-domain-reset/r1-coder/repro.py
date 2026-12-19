"""#175 repro on a fake clock: the wait for b.com's second 429 after the agent went back to a.com in between.

Run from the repo root of the checkout under test: uv run --project abx python <this file>
"""
import json
import random
import sys
import tempfile
from pathlib import Path

from abx import pace


class FakeTime:
    t = 1_800_000_000.0

    def clock(self):
        return self.t

    def sleep(self, s):
        self.t += s


def run(name, first_429, back, second_429):
    ft = FakeTime()
    with tempfile.TemporaryDirectory() as d:
        p = pace.Pacer(Path(d) / "pacing.json", clock=ft.clock, sleep=ft.sleep, rng=random.Random(0), env={})
        w1 = p.response(*first_429)
        ft.t += w1
        back_wait = p.response(*back)
        streak_after_back = json.loads((Path(d) / "pacing.json").read_text()).get("backoff", {})
        w2 = p.response(*second_429)
    ok = 240 <= w2 <= 288
    print(f"{name}: 1st 429 waits {w1:.1f}s; back {back} -> {back_wait}; backoff after back {streak_after_back}; "
          f"2nd 429 waits {w2:.1f}s; expected 240-288s: {'OK' if ok else 'WRONG'}")
    return ok


print("pace.py:", pace.__file__)
results = [
    run("open b.com, back to a.com, open b.com", ("b.com", 429, "b.com"), ("b.com", 200, "a.com"), ("b.com", 429, "b.com")),
    run("click a.com->b.com, back, click again", ("a.com", 429, "b.com"), ("b.com", 200, "a.com"), ("a.com", 429, "b.com")),
]
sys.exit(0 if all(results) else 1)
