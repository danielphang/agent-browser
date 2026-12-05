"""Reviewer probes for #12 (fake clock, temp pacing.json; no browser, no network).
1. A before() whose sleep is interrupted (agent's tool timeout kills abx mid-wait) still leaves its slot in hist.
2. Longest wait a default-cap hit can impose (24h cap): how long a single abx command can sleep.
"""
import json, random, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "abx"))
from abx import pace

class FT:
    def __init__(s): s.t = 1_000_000.0
    def clock(s): return s.t
    def sleep(s, x): s.t += x

d = Path(tempfile.mkdtemp())
ft = FT()
def killed(_):
    raise KeyboardInterrupt  # stands in for SIGTERM/SIGKILL from a tool timeout
p = pace.Pacer(d / "a.json", clock=ft.clock, sleep=ft.sleep, rng=random.Random(1), env={})
with p._state() as st:
    st["caps"] = {"*": {"1m": 2}}
p.before("x.com"); p.after("act", "x.com")
ft.t += 3; p.before("x.com"); p.after("act", "x.com")
k = pace.Pacer(d / "a.json", clock=ft.clock, sleep=killed, rng=random.Random(2), env={})
try:
    k.before("x.com")
except KeyboardInterrupt:
    print("1. third act killed during its cap wait (cap=%s)" % k.cap)
hist = json.loads((d / "a.json").read_text())["hist"]["x.com"]
print("   hist after kill (rel s):", [round(h - 1_000_000.0, 2) for h in hist], "-> the killed act's slot is kept")
r = pace.Pacer(d / "a.json", clock=ft.clock, sleep=ft.sleep, rng=random.Random(3), env={})
w = r.before("x.com")
print("   retry at the same time waits %.1fs (lands t=%.1f vs 60.0 for the killed one), cap=%s: the phantom slot's"
      " gap/cap delays it a few seconds, erring toward waiting" % (w, ft.t - 1_000_000.0, r.cap))

ft2 = FT()
q = pace.Pacer(d / "b.json", clock=ft2.clock, sleep=ft2.sleep, rng=random.Random(4), env={})
longest = 0
for i in range(2001):
    w = q.before("y.com"); ft2.t += 0.2; q.after("act", "y.com")
    if w > longest: longest, who = w, q.cap
print("2. 2001 back-to-back acts, default caps: longest single wait %.0fs (%.2f h), cap=%s" % (longest, longest / 3600, who))
