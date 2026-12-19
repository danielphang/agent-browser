#!/usr/bin/env python3
"""#183 simulation (the issue's): 2000 moves between two top-bar items (y 15-45, 400-1100 px apart) in a 1280x800
viewport, through the given abx package's mouse_path exactly as its Tab.move_to calls it (main: no viewport argument;
branch: the viewport). Counts paths with a point outside the viewport. Usage: python3 sim.py <dir holding abx/>"""
import inspect
import random
import sys

sys.path.insert(0, sys.argv[1])
from abx import human  # noqa: E402

W, H = 1280, 800
bounded = "viewport" in inspect.signature(human.mouse_path).parameters
r = random.Random(183)
out, worst = 0, 0.0
for _ in range(2000):
    x0 = r.uniform(20, W - 420)
    x1 = min(W - 20, x0 + r.uniform(400, 1100))
    a, b = (x0, r.uniform(15, 45)), (x1, r.uniform(15, 45))
    if r.random() < 0.5:
        a, b = b, a
    p = human.mouse_path(a, b, 60, r, (W, H)) if bounded else human.mouse_path(a, b, 60, r)
    bad = [y for x, y, _ in p if not (0 <= x < W and 0 <= y < H)]
    out += bool(bad)
    worst = min([worst, *bad])
print(f"abx from {sys.argv[1]} (viewport passed: {bounded}): {out}/2000 paths leave the viewport "
      f"({100 * out / 2000:.1f}%), lowest y {worst:.1f}")
