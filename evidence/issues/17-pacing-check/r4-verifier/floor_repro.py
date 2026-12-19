"""#17 reproduction, run unchanged against main and the branch: how close can two back-to-back acts on one paced
domain start? (1) one low log-normal draw (0.4, a real draw below 1 s); (2) 200k seeded act/open gaps at multiplier 1."""
import random, tempfile
from pathlib import Path
from abx import pace

class FakeTime:
    def __init__(self): self.t = 1_000_000.0
    def clock(self): return self.t
    def sleep(self, s): self.t += s

class LowRng:
    def lognormvariate(self, mu, sigma): return 0.4

ft = FakeTime()
p = pace.Pacer(Path(tempfile.mkdtemp()) / "pacing.json", clock=ft.clock, sleep=ft.sleep, rng=LowRng(), env={})
p.after("act", "example.com")
print(f"pace module: {pace.__file__}")
print(f"FLOOR_S: {getattr(pace, 'FLOOR_S', 'absent')}")
print(f"low draw 0.4: back-to-back wait before 2nd act = {p.before('example.com'):.3f}s")
rng = random.Random(17)
for kind in ("act", "open"):
    g = [pace.sample_gap(kind, 1.0, rng) for _ in range(200_000)]
    print(f"{kind}: n=200000 min={min(g):.3f}s under_1s={sum(x < 1.0 for x in g)} ({100*sum(x < 1.0 for x in g)/len(g):.2f}%)")
