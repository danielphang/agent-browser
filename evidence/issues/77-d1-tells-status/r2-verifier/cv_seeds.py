"""V1 fix robustness: the Pacer-path CV bound in test_gap_medians (0.3..0.6) across 200 seeds, same setup as the test."""
import random, statistics, sys, tempfile, pathlib
from abx import pace
class FT:
    t = 1_800_000_000.0
    def clock(self): return self.t
    def sleep(self, s): self.t += s
out = []
for seed in range(200):
    d = pathlib.Path(tempfile.mkdtemp())
    ft = FT(); p = pace.Pacer(d / "pacing.json", clock=ft.clock, sleep=ft.sleep, rng=random.Random(seed), env={})
    for kind in ("open", "act"):
        g = [p.after(kind, "example.com") for _ in range(600)]
        out.append(statistics.pstdev(g) / statistics.mean(g))
print(f"n={len(out)} min CV={min(out):.3f} max CV={max(out):.3f} mean={statistics.mean(out):.3f}")
bad = [c for c in out if not 0.3 <= c <= 0.6]
print("outside [0.3, 0.6]:", len(bad)); sys.exit(1 if bad else 0)
