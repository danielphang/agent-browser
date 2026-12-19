"""Finding V2, fake clock: a results list on list.com whose links open in a new tab, worked as SKILL.md says (click a
result, `abx back` closes the tab without an act). Each click is paced on list.com and lands on a result site; cycle =
a result that answers 429, then one that answers 200 (different sites each time), so no two 429s are in a row. Calls
Pacer.response exactly as Run.check_status does for a click (kind "act" where the method takes it).
Usage: python3 -I newtab_growth.py <dir holding the abx package>"""
import inspect, random, sys, tempfile
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from abx.pace import Pacer
t = [1e9]
p = Pacer(Path(tempfile.mkdtemp()) / "pacing.json", clock=lambda: t[0], sleep=lambda s: None, rng=random.Random(0), env={})
kw = {"kind": "act"} if "kind" in inspect.signature(p.response).parameters else {}
waits = []
for i in range(7):
    w = p.response("list.com", 429, f"busy{i}.com", **kw); waits.append(round(w)); t[0] += w + 10
    assert p.response("list.com", 200, f"ok{i}.com", **kw) == 0; t[0] += 3600
with p._state() as st:
    print(f"{sys.argv[1]}: 429 waits per cycle = {waits}; backoff after 7 cycles = {st.get('backoff')}")
