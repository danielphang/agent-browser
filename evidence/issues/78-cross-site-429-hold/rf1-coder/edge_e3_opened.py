"""rf1-coder #78: the r1-verifier's E3 (open a.test, redirected to a different 429 host each try) and E6 (open a.test ->
localhost 429) as check_status now calls them after `open` (opened=True), plus E3 as a cross-site click (opened=False).
Same Clock/seed as r1-verifier/edge_cases.py. Run from <tree>/abx: uv run python <this file>."""
import json, pathlib, random, tempfile
from abx.pace import Pacer

class Clock:
    t = 1_000_000.0
    def __call__(self): return self.t

def mk():
    d = pathlib.Path(tempfile.mkdtemp()); c = Clock()
    return Pacer(d / "pacing.json", clock=c, sleep=lambda s: None, rng=random.Random(7), env={}), c, d

def show(p, c, d, *doms):
    st = json.loads((d / "pacing.json").read_text()) if (d / "pacing.json").exists() else {}
    held = {x: round(float(st["next"][x]) - c.t) if st.get("next", {}).get(x) else None for x in doms}
    print(f"    streaks={st.get('backoff')} held_s={held}")

for opened in (True, False):
    print(f"E3 opened={opened}: a.test -> cdn<i>.a-edge.test 429, retried after each hold")
    p, c, d = mk()
    for i in range(4):
        w = p.response("a.test", 429, f"cdn{i}.a-edge.test", opened=opened); print(f"  try {i+1}: wait={w:.0f}"); show(p, c, d, "a.test")
        c.t += w + 1
print("E6 opened=True: open a.test -> redirect -> localhost 429")
p, c, d = mk(); w = p.response("a.test", 429, "localhost", opened=True); print(f"  wait={w:.0f}"); show(p, c, d, "a.test", "localhost")
