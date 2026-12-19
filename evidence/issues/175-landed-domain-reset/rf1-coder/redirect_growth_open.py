"""V1 after the fix wave: r1-verifier/redirect_growth.py with kind="open", which is how cli.py's `open` now calls
Pacer.response (Run.act passes its kind to check_status; pinned by test_status.py
test_a_200_ends_the_streak_of_each_domain_that_answered[open-redirects]). Same seed and sequence as the verifier's
script, so the waits compare 1:1 with main's in r1-verifier/redirect-growth.txt.
Usage: python3 -I redirect_growth_open.py <dir holding the abx package>"""
import random, sys, tempfile
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from abx.pace import Pacer
t = [1e9]
p = Pacer(Path(tempfile.mkdtemp()) / "pacing.json", clock=lambda: t[0], sleep=lambda s: None, rng=random.Random(0), env={})
waits = []
for _ in range(7):
    w = p.response("twitter.com", 429, "x.com", kind="open"); waits.append(round(w)); t[0] += w + 10
    assert p.response("twitter.com", 200, "x.com", kind="open") == 0; t[0] += 3600
with p._state() as st:
    print(f"{sys.argv[1]}: 429 waits per cycle = {waits}; backoff after 7 cycles = {st.get('backoff')}")
