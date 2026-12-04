"""r1-verifier #78: Pacer.response / after edge cases, run unchanged against main and the branch.
Run from <tree>/abx: uv run python <this file>. Prints facts only; the reader compares the two outputs."""
import json, pathlib, random, tempfile
from abx.pace import Pacer

class Clock:
    t = 1_000_000.0
    def __call__(self): return self.t

def mk(env=None):
    d = pathlib.Path(tempfile.mkdtemp())
    c = Clock()
    return Pacer(d / "pacing.json", clock=c, sleep=lambda s: None, rng=random.Random(7), env=env or {}), c, d

def show(tag, p, c, d, *doms):
    st = json.loads((d / "pacing.json").read_text()) if (d / "pacing.json").exists() else {}
    held = {x: round(float(st.get("next", {}).get(x, 0)) - c.t) if st.get("next", {}).get(x) else None for x in doms}
    print(f"{tag}: streaks={st.get('backoff')} held_s={held}")

print("E1 R2-1: open a.test -> redirect -> b.test 429")
p, c, d = mk(); w = p.response("a.test", 429, "b.test"); print(f"  wait={w:.0f}"); show("  ", p, c, d, "a.test", "b.test")

print("E2 retry the same open twice more (time advanced past each hold)")
for i in range(2):
    c.t += 2000; w = p.response("a.test", 429, "b.test"); print(f"  retry {i+1}: wait={w:.0f}"); show("  ", p, c, d, "a.test", "b.test")

print("E3 open a.test redirects to a different host each time (cdn0..cdn3), all 429, retried after each hold")
p, c, d = mk()
for i in range(4):
    w = p.response("a.test", 429, f"cdn{i}.a-edge.test"); print(f"  try {i+1}: wait={w:.0f}"); show("  ", p, c, d, "a.test")
    c.t += w + 1

print("E4 status 0 between two 429s on the same site")
p, c, d = mk(); c.t += p.response("x.test", 429); print(f"  status0 -> {p.response('x.test', 0)}"); show("  ", p, c, d, "x.test")
print(f"  next 429 wait={p.response('x.test', 429):.0f}")

print("E5 a.test has its own streak 1; then open a.test -> redirect -> b.test 200; then a.test 429 again")
p, c, d = mk(); c.t += p.response("a.test", 429) + 1; p.response("a.test", 200, "b.test"); show("  after 200 on b", p, c, d, "a.test")
print(f"  next a.test 429 wait={p.response('a.test', 429):.0f}")

print("E6 open a.test -> redirect -> localhost 429 (C2)")
p, c, d = mk(); w = p.response("a.test", 429, "localhost"); print(f"  wait={w}"); show("  ", p, c, d, "a.test", "localhost")

print("E7 click from localhost page onto busy.test 429")
p, c, d = mk(); w = p.response("localhost", 429, "busy.test"); print(f"  wait={w:.0f}"); show("  ", p, c, d, "localhost", "busy.test")

print("E8 ABX_PACE=0")
p, c, d = mk({"ABX_PACE": "0"}); print(f"  wait={p.response('a.test', 429, 'b.test')}"); show("  ", p, c, d, "a.test", "b.test")

print("E9 (pre-existing?) busy.test held by a 429; within the hold a click from search.test lands on busy.test; Pacer.after then runs")
p, c, d = mk(); w = p.response("busy.test", 429); show(f"  after 429 (wait {w:.0f})", p, c, d, "busy.test")
c.t += 10; g = p.after("act", "search.test", "busy.test"); show(f"  after Pacer.after(act, search.test, busy.test) gap={g:.1f}", p, c, d, "busy.test")
print(f"  then status 0 for that landing -> {p.response('search.test', 0, 'busy.test')}"); show("  ", p, c, d, "busy.test")
