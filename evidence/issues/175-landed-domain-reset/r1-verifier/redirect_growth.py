"""Finding V1, fake clock: an `open` that always redirects (twitter.com -> x.com shape). Each cycle: one 429, then
one 200, both landed via the redirect, so no two 429s are in a row. Prints the wait each cycle's 429 gets.
Usage: python3 -I redirect_growth.py <dir holding the abx package>"""
import random, sys, tempfile
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from abx.pace import Pacer
t = [1e9]
p = Pacer(Path(tempfile.mkdtemp()) / "pacing.json", clock=lambda: t[0], sleep=lambda s: None, rng=random.Random(0), env={})
waits = []
for _ in range(7):
    w = p.response("twitter.com", 429, "x.com"); waits.append(round(w)); t[0] += w + 10
    assert p.response("twitter.com", 200, "x.com") == 0; t[0] += 3600
with p._state() as st:
    print(f"{sys.argv[1]}: 429 waits per cycle = {waits}; backoff after 7 cycles = {st.get('backoff')}")
