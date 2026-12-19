"""Consecutive mousemoves at an unchanged integer pixel, per path, from main's human.mouse_path (no viewport arg), by
move length. Shows whether the 20-40 px approach's repeats are a property of any short move on main. Run with main's
abx on sys.path: uv run --project <main abx> python dup_sim.py"""
import math
import random
import statistics
from abx import human

for lo, hi in [(20, 40), (100, 200), (400, 900)]:
    rng = random.Random(183)
    fr = []
    for _ in range(2000):
        a, d = rng.uniform(0, 2 * math.pi), rng.uniform(lo, hi)
        s = (640.0, 400.0)
        e = (s[0] + d * math.cos(a), s[1] + d * math.sin(a))
        pts = [(int(x), int(y)) for x, y, _ in human.mouse_path(s, e, 40, rng)[1:]]
        fr.append(sum(p == q for p, q in zip(pts, pts[1:])) / max(1, len(pts) - 1))
    print(f"move {lo}-{hi} px: share of consecutive moves at an unchanged pixel, median {statistics.median(fr):.3f}, "
          f"p90 {sorted(fr)[int(0.9 * len(fr))]:.3f} (2000 seeded paths)")
