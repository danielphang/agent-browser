"""Verifier probe for R2-1: the reviewer's section-3 scenario end to end at Pacer level, plus edge paths."""
import json, tempfile
from pathlib import Path
from abx import pace

class FT:
    def __init__(self): self.t, self.slept = 1_000_000.0, []
    def clock(self): return self.t
    def sleep(self, s): self.slept.append(s); self.t += s

d = Path(tempfile.mkdtemp()); path = d / "pacing.json"
ft = FT()
mk = lambda env=None: pace.Pacer(path, clock=ft.clock, sleep=ft.sleep, env=env or {})
p = mk()
# 1. user caps + a 429 hold, as in r2-review probe section 3
path.write_text(json.dumps({"caps": {"*": {"1m": 5}}}))
p.before("example.com"); p.after("act", "example.com")
w = p.response("example.com", 429)
st = json.loads(path.read_text())
print(f"1. 429 hold set: wait={w:.1f}s next-now={st['next']['example.com']-ft.t:.1f}s caps={st['caps']} backoff={st['backoff']}")
# 2. hand-edit typo (trailing comma)
bad = path.read_text().replace('"1m": 5}', '"1m": 5,}', 1)
path.write_text(bad)
for name, call in [("before", lambda: mk().before("example.com")), ("after", lambda: mk().after("act", "example.com")),
                   ("response", lambda: mk().response("example.com", 200)), ("challenge", lambda: mk().challenge())]:
    try:
        r = call(); print(f"2. {name}: returned {r!r}  (NOT raised)")
    except ValueError as e:
        print(f"2. {name}: raised ValueError: {str(e).replace(str(d), '<tmp>')}")
print(f"2. file byte-identical after all calls: {path.read_text() == bad}; slept={ft.slept}")
# 3. after fixing the typo, the hold is still honoured
path.write_text(bad.replace('5,}', '5}'))
ft2_before = ft.t
waited = mk().before("example.com")
print(f"3. after fixing typo, before() waited {waited:.1f}s (hold preserved: {waited > 100})")
# 4. empty file is still fresh state
path.write_text("")
print(f"4. empty file: before() -> {mk().before('example.com')}, file now valid JSON: {bool(json.loads(path.read_text()))}")
# 5. skipped domain (localhost / ABX_PACE=0) with a broken file: before() skips, after() reads state
path.write_text(bad)
p5 = mk({"ABX_PACE": "0"})
print(f"5. ABX_PACE=0 before() -> {p5.before('example.com')} (no state read)")
try:
    p5.after("act", "example.com"); print("5. ABX_PACE=0 after(): returned")
except ValueError as e:
    print(f"5. ABX_PACE=0 after(): raised ValueError (act already ran) ; file unchanged: {path.read_text() == bad}")
# 6. valid JSON that is not an object
path.write_text("[]")
try:
    mk().before("example.com"); print("6. '[]': returned")
except Exception as e:
    print(f"6. '[]': raised {type(e).__name__}: {e}; file unchanged: {path.read_text() == '[]'}")
