"""#361 review R1: does check 278's deal_ok reject a stale URL for the redirecting deal? Lifts deal_ok by AST from
stealth-check/t_abx.py at <rev> (git show) and runs it on the output the full run saw and on three stale variants:
the pre-redirect URL `tabsdetail.html?id=3` in `new tab:`, in `closed tab:`, and in both.

    python3 rvf1-coder/stale_url.py <worktree> <rev>"""
import ast
import subprocess
import sys

src = subprocess.run(["git", "-C", sys.argv[1], "show", f"{sys.argv[2]}:stealth-check/t_abx.py"],
                     capture_output=True, text=True, check=True).stdout
fn = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == "deal_ok")
BASE = "http://127.0.0.1:8871"
ns = {"BASE": BASE, "deals": [("$212", "8.7"), ("$164", "9.1"), ("$238", "7.9")]}
exec(ast.get_source_segment(src, fn), ns)
start = f"{BASE}/tabsjourney.html?tag=tj0"
live, stale = f"{BASE}/tabsdetail.html?id=3&r=1", f"{BASE}/tabsdetail.html?id=3"
url = f"url={start} title=Hotel results"


def seen(new, closed):
    return {"exits": [0] * 5, "new tab": f"new tab: {new}", "read": ("$238", "7.9"),
            "back": [f"closed tab: {closed}", url]}


print(f"rev {sys.argv[2]} deal_ok source:\n" + ast.get_source_segment(src, fn))
for name, d in [("output the run saw (?id=3&r=1 in both lines)", seen(live, live)),
                ("stale ?id=3 in new tab:", seen(stale, live)),
                ("stale ?id=3 in closed tab:", seen(live, stale)),
                ("stale ?id=3 in both lines", seen(stale, stale))]:
    print(f"{name}: deal_ok -> {ns['deal_ok'](start, 2, d)}")
