"""#114 verifier: edge paths the #114 tests do not cover, fake clock, run on main's and the branch's pace.py.
    uv run --project <abx project> python edge_probe.py
Each line: case, then the numbers that decide it.
"""
import random
import tempfile
from pathlib import Path

from abx import pace

TMP = Path(tempfile.mkdtemp())
D = "example.com"


class Clock:
    def __init__(self):
        self.t = 1_800_000_000.0

    def __call__(self):
        return self.t


def mk(name, clock, seed, env=None):
    return pace.Pacer(TMP / f"{name}.json", clock=clock, sleep=lambda s: None, rng=random.Random(seed),
                      env={} if env is None else env)


# 1. A paces a.com and lands on b.com; B reserved a turn on a.com during the act (the paced domain of a redirect).
c = Clock()
a, b = mk("redir-paced", c, 1), mk("redir-paced", c, 2)
a.before("a.com"); c.t += 0.1
b.before("a.com"); b_res = b.next_allowed("a.com"); c.t += 0.2
a.after("open", "a.com", "b.com")
print(f"1 redirect, B's turn on the paced domain: next(a.com) - B's reservation = {a.next_allowed('a.com') - b_res:+.3f} s")

# 2. An ABX_PACE=0 agent (before() skipped) acts on a domain another agent holds with a 429.
c = Clock()
a, b = mk("pace0", c, 1, {"ABX_PACE": "0"}), mk("pace0", c, 2)
held = c.t + b.response(D, 429); c.t += 0.3
a.before(D); c.t += 0.3
a.after("act", D)
print(f"2 ABX_PACE=0 agent's after() on a held domain: next - hold end = {a.next_allowed(D) - held:+.1f} s")

# 3. A single agent whose before() was moved by a cap (caps "10s": 1 in pacing.json): next slot is still act end + gap.
c = Clock()
(TMP / "cap.json").write_text('{"caps": {"*": {"10s": 1}}}')
p = mk("cap", c, 3)
p.before(D); c.t += 0.3; p.after("act", D); c.t += 0.1
w = p.before(D); c.t += w + 0.3
g = p.after("act", D)
print(f"3 cap-moved slot (cap={p.cap}, waited {w:.1f} s): next - (act end + gap) = {p.next_allowed(D) - (c.t + g):+.6f} s")

# 4. A Pacer whose before() raised never reaches after() in cli.act; a Pacer that calls after() with no before()
#    (no production caller) keeps the later slot.
c = Clock()
p, q = mk("nobefore", c, 4), mk("nobefore", c, 5)
q.before(D); q_res = q.next_allowed(D); c.t += 0.1
g = p.after("act", D)
print(f"4 after() with no before(): next - other's reservation = {p.next_allowed(D) - q_res:+.3f} s, "
      f"next - (now + gap) = {p.next_allowed(D) - (c.t + g):+.3f} s")

# 5. B's whole command (before, act, after) runs inside A's long act; A's after must keep B's new next slot.
c = Clock()
a, b = mk("nested", c, 6), mk("nested", c, 7)
a.before(D); a_res = a.next_allowed(D)
c.t = a_res  # A's act runs past its own reserved gap
b.before(D); c.t += 0.2; b.after("act", D); b_next = b.next_allowed(D); c.t += 0.2
a.after("act", D)
print(f"5 B acted inside A's act: next - B's after() slot = {a.next_allowed(D) - b_next:+.3f} s")
