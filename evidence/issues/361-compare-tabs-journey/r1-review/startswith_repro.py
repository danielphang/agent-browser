"""#361 review R1: check 278's deal_ok (stealth-check/t_abx.py, `def deal_ok`) accepts the pre-redirect URL for the
redirecting deal. Runs deal_ok's own source, lifted from t_abx.py by AST, on the output the full run saw and on the
same output with the pre-redirect URL `tabsdetail.html?id=3` (no `&r=1`) in `new tab:` and `closed tab:`.

    python3 r1-review/startswith_repro.py <worktree>"""
import ast
import sys
from pathlib import Path

src = (Path(sys.argv[1]) / "stealth-check" / "t_abx.py").read_text()
fn = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == "deal_ok")
BASE = "http://127.0.0.1:8871"
ns = {"BASE": BASE, "deals": [("$212", "8.7"), ("$164", "9.1"), ("$238", "7.9")]}
exec(ast.get_source_segment(src, fn), ns)
start = f"{BASE}/tabsjourney.html?tag=tj0"
seen = {"exits": [0] * 5, "new tab": f"new tab: {BASE}/tabsdetail.html?id=3&r=1", "read": ("$238", "7.9"),
        "back": [f"closed tab: {BASE}/tabsdetail.html?id=3&r=1", f"url={start} title=Hotel results"]}
stale = dict(seen, **{"new tab": f"new tab: {BASE}/tabsdetail.html?id=3",
                      "back": [f"closed tab: {BASE}/tabsdetail.html?id=3", f"url={start} title=Hotel results"]})
print("deal_ok source:\n" + ast.get_source_segment(src, fn))
print(f"output the run saw (post-redirect ?id=3&r=1): deal_ok -> {ns['deal_ok'](start, 2, seen)}")
print(f"pre-redirect URL ?id=3 in new tab: and closed tab: -> {ns['deal_ok'](start, 2, stale)}")
