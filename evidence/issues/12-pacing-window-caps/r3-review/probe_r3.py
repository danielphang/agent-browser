"""R3 probe: what an agent sees when ~/.abx/pacing.json has a hand-edit typo, and what deleting it (as the message says) costs."""
import json, sys, tempfile, random
from pathlib import Path
from abx import pace
d = Path(tempfile.mkdtemp()); p = d / "pacing.json"
t = [1000.0]
mk = lambda: pace.Pacer(p, clock=lambda: t[0], sleep=lambda s: t.__setitem__(0, t[0] + s), rng=random.Random(1), env={})
mk().response("example.com", 429)
st = json.loads(p.read_text()); st["caps"] = {"*": {"1h": 300}}; p.write_text(json.dumps(st))
print("1. 429 hold + user caps set; next-now =", round(st["next"]["example.com"] - t[0], 1))
p.write_text(p.read_text().replace('{"1h": 300}', '{"1h": 300,}'))  # user typo
for dom in ("example.com", "other-site.org"):
    try: mk().before(dom)
    except Exception as e: print(f"2. before({dom!r}) -> {type(e).__name__}: {str(e).replace(str(d), '<tmp>')}")
p.unlink()  # what the message tells the reader to do
print("3. after deleting as told: before('example.com') waited", mk().before("example.com"), "s (hold was ~120 s; caps gone)")
