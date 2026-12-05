"""#114: two agents' Pacers on one pacing.json, fake clock, N seeds. Run it on main's pace.py and on the branch's:
    uv run --project abx python evidence/issues/114-pacer-turns/r1-coder/turns_sim.py [N]

turns:  A's slot at t0; B asks for its turn at a random moment of A's act; A's act ends; A's next command 0.1 s later.
hold:   A's slot; another agent's 429 sets a hold mid-act; A's act ends.
single: one agent, act 0.3 s, next command 0.1 s later; gap from act end to the next slot (D1 lognormal, median 2.5 s).
"""
import random
import statistics
import sys
import tempfile
from pathlib import Path

from abx import pace

D, N = "example.com", int(sys.argv[1]) if len(sys.argv) > 1 else 2000
TMP = Path(tempfile.mkdtemp())


class Clock:
    t = 1_800_000_000.0

    def __call__(self):
        return self.t


def agents(name, seed, n=2):
    clock = Clock()
    return clock, [pace.Pacer(TMP / f"{name}-{seed}.json", clock=clock, sleep=lambda s: None,
                              rng=random.Random(seed * n + i), env={}) for i in range(n)]


def turns(seed, act):
    clock, (a, b) = agents(f"turns{act}", seed)
    t0 = clock.t
    a.before(D)
    clock.t = t0 + act * random.Random(-seed).random()
    slot_b = clock.t + b.before(D)
    b_gap_end = b.next_allowed(D)
    clock.t = t0 + act
    a.after("act", D)
    clock.t += 0.1
    slot_a = clock.t + a.before(D)
    return slot_a - slot_b, slot_a - b_gap_end


def hold(seed):
    clock, (a, b) = agents("hold", seed)
    a.before(D)
    clock.t += 0.15
    held_until = clock.t + b.response(D, 429)
    clock.t += 0.15
    a.after("act", D)
    return a.next_allowed(D) - held_until


def single(seed):
    clock, (a,) = agents("single", seed, 1)
    a.before(D)
    clock.t += 0.3
    a.after("act", D)
    end = clock.t
    clock.t += 0.1
    return clock.t + a.before(D) - end


print(f"pace.py: {pace.__file__}  seeds: {N}")
for act in (0.3, 1.0, 3.0):
    r = [turns(s, act) for s in range(N)]
    print(f"turns, act {act}s: A's next slot within 1.0 s of B's slot {sum(abs(x) < 1.0 for x, _ in r)}/{N}, "
          f"before B's slot {sum(x < 0 for x, _ in r)}/{N}, inside B's gap {sum(y < -1e-6 for _, y in r)}/{N}, "
          f"closest {min(abs(x) for x, _ in r) * 1000:.0f} ms")
h = [hold(s) for s in range(N)]
print(f"hold: shortened by after() {sum(x < -1e-6 for x in h)}/{N}, worst {min(h):.1f} s, "
      f"median kept {statistics.median(h):.1f} s past the hold end")
g = [single(s) for s in range(N)]
print(f"single agent: gap from act end to next slot median {statistics.median(g):.3f} s, "
      f"CV {statistics.pstdev(g) / statistics.mean(g):.3f}")
