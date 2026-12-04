"""r2-verifier F1 repro: one abx movement with a single 160 ms delivery stall partway through (as farbtn in
integration-branch/probe-abx.jsonl: 160.3 ms gap, pointer still moving 395 px across it). Branch movestats cuts the
movement at the stall and judges only its tail. Pure; run from the worktree root."""
import random, sys
sys.path[:0] = ["stealth-check", "abx"]
import movestats
from abx import human
CASES = [((96, 440), (34, 1430), 40), ((50, 50), (640, 400), 640), ((100, 700), (1100, 300), 80)]
for start, end, width in CASES:
    for frac in (0.3, 0.5, 0.7):
        bad = 0
        for seed in range(200):
            p = [[t, x, y] for x, y, t in human.mouse_path(start, end, width, random.Random(seed))]
            k = int(len(p) * frac)
            p = p[:k] + [[t + 150.0, x, y] for t, x, y in p[k:]]
            if movestats.path_problems(movestats.path_stats(p)):
                bad += 1
        print(f"{start}->{end} w={width} stall at {frac:.0%} of moves: {bad}/200 abx paths flagged")
# the real farbtn path
import json
for line in open("evidence/issues/71-move-timing-probe/r2-verifier/integration-branch/probe-abx.jsonl"):
    for c in json.loads(line)["x"]["clicks"]:
        if c["el"] == "farbtn":
            fp = c["path"]
s = movestats.path_stats(fp)
print("farbtn (real, branch):", "n", s["n"], "bow %.4f" % s["bow"], movestats.path_problems(s))
