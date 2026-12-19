#!/usr/bin/env python3
"""#183 fix wave 1: what a click at the resting point sends on a document that loaded under the pointer. For rest
points anywhere in a 1280x800 viewport (and 1 px in from each edge and corner), 2000 seeds each: the approach start
(`human.approach_start`), then the moves `Tab.move_to` sends (`mouse_path(...)[1:]`). Reports the fewest moves, the
fewest distinct pixels (int x, int y), the fewest pixel changes between consecutive moves, the distance range, and
whether any move or start fell outside the viewport. Then the same table for fixed approach lengths 5-60 px, to show why
20 px is the floor. Run from the worktree root: uv run --project abx python <this file>"""
import math
import random

from abx import human

VIEW = (1280, 800)


def stats(rest, start_of, seeds=2000):
    out = {"moves": 10**9, "pixels": 10**9, "changes": 10**9, "dmin": 1e9, "dmax": 0, "outside": 0}
    for seed in range(seeds):
        r = random.Random(seed)
        start = start_of(rest, r)
        pts = human.mouse_path(start, rest, 40, r, VIEW)[1:]
        px = [(int(x), int(y)) for x, y, _ in pts]
        d = math.dist(start, rest)
        out["moves"] = min(out["moves"], len(pts))
        out["pixels"] = min(out["pixels"], len(set(px)))
        out["changes"] = min(out["changes"], 1 + sum(a != b for a, b in zip(px, px[1:])))
        out["dmin"], out["dmax"] = min(out["dmin"], d), max(out["dmax"], d)
        out["outside"] += not all(0 <= x < VIEW[0] and 0 <= y < VIEW[1] for x, y, _ in [(*start, 0), *pts])
    return out


w, h = VIEW
rests = {"centre": (640.0, 400.0), "topbar link": (350.0, 22.0), "top edge": (640.0, 1.0),
         "bottom edge": (640.0, h - 1.0), "left edge": (1.0, 400.0), "right edge": (w - 1.0, 400.0),
         "top-left corner": (1.0, 1.0), "bottom-right corner": (w - 1.0, h - 1.0)}
print("approach_start (20-40 px, mirrored inside), target_width 40 (click x,y):")
for name, rest in rests.items():
    s = stats(rest, lambda p, r: human.approach_start(p, VIEW, r))
    print(f"  {name:20} rest={rest}: moves>={s['moves']} distinct pixels>={s['pixels']} pixel changes>={s['changes']} "
          f"distance {s['dmin']:.1f}-{s['dmax']:.1f} px, paths with a point outside the viewport: {s['outside']}")

print("fixed approach length from a random direction, rest (640,400):")
for d in (5, 10, 20, 30, 40, 60):
    def start_of(p, r, d=d):
        a = r.uniform(0, 2 * math.pi)
        return p[0] + d * math.cos(a), p[1] + d * math.sin(a)
    s = stats((640.0, 400.0), start_of)
    print(f"  {d:>2} px: moves>={s['moves']} distinct pixels>={s['pixels']} pixel changes>={s['changes']}")
