"""r2 review probe (#12). Run: cd abx && uv run python ../evidence/issues/12-pacing-window-caps/r2-review/probe_r2.py 2>/dev/null"""
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "abx" / "tests"))
from abx import pace
from test_pace import FakeTime, mk

def worst(slots):
    return {k: max(sum(1 for s in slots if t <= s < t + pace.window_s(k)) for t in slots) for k in pace.DEFAULT_CAPS}

print("1. test_default_caps_never_exceeded uses `ft.t += p.before()` while FakeTime.sleep also advances ft.t.")
print("   Python reads ft.t before calling before(), so the store overwrites the sleep's advance: single advance. Check:")
d = Path(tempfile.mkdtemp()); ft = FakeTime(); p = mk(d, ft, seed=4); slots = []
for _ in range(450):
    ft.t += p.before("example.com"); slots.append(ft.t); ft.t += 0.2; p.after("act", "example.com")
hist = json.loads((d / "pacing.json").read_text())["hist"]["example.com"]
print("   test-side slots == pacer hist:", all(abs(a - h) < 1e-6 for a, h in zip(slots, hist)), len(hist))
print("   worst counts on pacer hist:", worst(hist), "-> test asserts the real reserved slots (no finding)")

print("2. bad caps entry for a landed domain only: before() on the act's domain passes, after() raises once the act ran")
d = Path(tempfile.mkdtemp()); ft = FakeTime(); p = mk(d, ft)
with p._state() as st:
    st["caps"] = {"b.com": {"1m": 0}}
print("   before(a.com) ->", p.before("a.com"))
try:
    p.after("act", "a.com", landed_domain="b.com"); print("   after: no error")
except ValueError as e:
    print("   after(a.com, landed b.com) raised:", e)

print("3. user hand-edits pacing.json (as README/SKILL.md now invite) and leaves a trailing comma")
d = Path(tempfile.mkdtemp()); ft = FakeTime(); p = mk(d, ft)
p.before("example.com"); p.after("act", "example.com"); p.response("example.com", 429)
good = json.loads((d / "pacing.json").read_text())
print("   state before edit: next=%s backoff=%s hist=%s" % (good["next"], good.get("backoff"), good.get("hist")))
edited = json.dumps({**good, "caps": {"*": {"1h": 300}}})[:-1] + ",}"
(d / "pacing.json").write_text(edited)
print("   edited file ends with:", edited[-40:])
w = p.before("example.com")
print(f"   next before('example.com') waited {w:.1f}s (the 429 hold was ~120-144 s)")
print("   file after that act:", (d / "pacing.json").read_text())
