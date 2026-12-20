#!/usr/bin/env python3
"""#183 verifier r1: pure-function checks of mouse_path, branch vs main (main's human.py loaded from the path given).

1. Same rng draws: for 20000 seeded moves between uniform random points in 1280x800, the branch's path with the
   viewport equals main's path exactly whenever main's path stays inside; count how often it does not (and why).
2. How often the bound changes a path at all, and how much it flattens: share kept as drawn, flipped (same size),
   shrunk (flatter), for uniform points and for top-bar moves (y 5-45). Max perpendicular deviation / distance for
   shrunk paths, against main's for the same seeds (a straight-line tell would show as ~0).
3. Any branch point outside [0, w) x [0, h) over all of the above.

    uv run --project abx python evidence/issues/183-mouse-path-viewport/r1-verifier/sim.py MAIN_ABX_PROJECT_DIR
"""
import importlib.util
import math
import random
import statistics
import sys
from pathlib import Path

from abx import human as branch

spec = importlib.util.spec_from_file_location("main_human", Path(sys.argv[1]) / "abx" / "human.py")
main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main)
W, H = 1280, 800


def dev(p, a, b):
    d = math.dist(a, b)
    return max(abs((b[0] - a[0]) * (a[1] - y) - (a[0] - x) * (b[1] - a[1])) / d for x, y, _ in p) / d


def inside(p):
    return all(0 <= x < W and 0 <= y < H for x, y, _ in p)


def run(name, pick, n=20000):
    r = random.Random(name)
    same = kept_diff = kept_shrunk = flipped = shrunk = outside_branch = 0
    main_out = 0
    ratios = []
    for i in range(n):
        a, b = pick(r), pick(r)
        if math.dist(a, b) < 1:
            continue
        tw, seed = r.uniform(20, 200), r.random()
        pm = main.mouse_path(a, b, tw, random.Random(seed))
        pb = branch.mouse_path(a, b, tw, random.Random(seed), viewport=(W, H))
        outside_branch += not inside(pb)
        if inside(pm):
            main_out += 0
            if pm == pb:
                same += 1
            else:
                kept_diff += 1
                if abs(dev(pm, a, b) - dev(pb, a, b)) > 1e-9:
                    kept_shrunk += 1
        else:
            main_out += 1
            dm, db = dev(pm, a, b), dev(pb, a, b)
            if abs(dm - db) < 1e-9:
                flipped += 1
            else:
                shrunk += 1
                ratios.append(db / dm)
    print(f"\n[{name}] {n} moves, viewport {W}x{H}")
    print(f"  main path inside: {n - main_out}; of those the branch path is identical: {same}, differs: {kept_diff} (flattened: {kept_shrunk}, the rest flipped: a control point was outside though the curve was not)")
    print(f"  main path leaves: {main_out}; branch flips it (same bow size): {flipped}; branch flattens it: {shrunk}")
    if ratios:
        q = statistics.quantiles(ratios, n=10)
        print(f"  flattened bow / main's bow for the same seed: min {min(ratios):.3f} p10 {q[0]:.3f} median "
              f"{statistics.median(ratios):.3f} (n={len(ratios)}); flattened to <10% of main's bow: "
              f"{sum(x < 0.1 for x in ratios)}")
    print(f"  branch paths with a point outside [0,{W}) x [0,{H}): {outside_branch}")


run("uniform", lambda r: (r.uniform(0, W - 1e-6), r.uniform(0, H - 1e-6)))
run("top-bar", lambda r: (r.uniform(10, W - 10), r.uniform(5, 45)))
run("edge-3px", lambda r: [(r.uniform(3, W - 3), 3), (r.uniform(3, W - 3), H - 3), (3, r.uniform(3, H - 3)),
                           (W - 3, r.uniform(3, H - 3))][r.randrange(4)])
