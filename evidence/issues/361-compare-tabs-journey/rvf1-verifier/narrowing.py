"""#361 review R1 re-check: is check 278's new deal_ok (5c2e550a) only stricter than the old one (810e9e93), and does it
reject every pre-redirect URL the old one let through? Lifts deal_ok from both commits by AST (git show) and runs both
on the output the full run saw for each deal and on single-field mutations of it.

    python3 rvf1-verifier/narrowing.py <worktree>

Prints each case where the two disagree and a count line; exit 1 if the new one accepts anything the old one rejects."""
import ast
import itertools
import subprocess
import sys

BASE = "http://127.0.0.1:8871"
DEALS = [("$212", "8.7"), ("$164", "9.1"), ("$238", "7.9")]


def lift(rev):
    src = subprocess.run(["git", "-C", sys.argv[1], "show", f"{rev}:stealth-check/t_abx.py"],
                         capture_output=True, text=True, check=True).stdout
    fn = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == "deal_ok")
    ns = {"BASE": BASE, "deals": DEALS}
    exec(ast.get_source_segment(src, fn), ns)
    return ns["deal_ok"]


old, new = lift("810e9e93"), lift("5c2e550a")
start = f"{BASE}/tabsjourney.html?tag=tj0"
landed = ["id=1", "id=2", "id=3&r=1"]
urls = [f"{BASE}/tabsdetail.html?{q}" for q in ["id=1", "id=2", "id=3", "id=3&r=1", "id=3&r=1#x", "id=1x"]] + ["?"]
url_lines = [f"url={start} title=Hotel results", f"url={start} title=Deal", f"url={start}", "url=about:blank title="]

cases = []
for k in range(3):
    for nt, ct, ul in itertools.product(urls, urls, url_lines):
        for read in (DEALS[k], DEALS[(k + 1) % 3], (None, None)):
            for exits in ([0] * 5, [0, 0, 1, 0, 0]):
                d = {"exits": exits, "new tab": f"new tab: {nt}", "read": read, "back": [f"closed tab: {ct}", ul]}
                cases.append((k, d))
        cases.append((k, {"exits": [0] * 5, "new tab": None, "read": DEALS[k], "back": [f"closed tab: {ct}", ul]}))
    seen = f"{BASE}/tabsdetail.html?{landed[k]}"
    cases.append((k, {"exits": [0] * 5, "new tab": f"new tab: {seen}", "read": DEALS[k],
                      "back": [f"closed tab: {seen}", url_lines[0], "extra line"]}))

widened, narrowed, both = [], [], 0
for k, d in cases:
    o, n = old(start, k, d), new(start, k, d)
    both += o and n
    if n and not o:
        widened.append((k, d))
    if o and not n:
        narrowed.append((k, d))

real = [{"exits": [0] * 5, "new tab": f"new tab: {BASE}/tabsdetail.html?{landed[k]}", "read": DEALS[k],
         "back": [f"closed tab: {BASE}/tabsdetail.html?{landed[k]}", url_lines[0]]} for k in range(3)]
print("output the run saw, per deal: old ->", [old(start, k, d) for k, d in enumerate(real)],
      "new ->", [new(start, k, d) for k, d in enumerate(real)])
print(f"cases {len(cases)}: both accept {both}; new accepts and old rejects {len(widened)}; "
      f"old accepts and new rejects {len(narrowed)}")
for k, d in narrowed:
    print(f"  only old accepts: deal {k + 1} new tab={d['new tab'].split('?')[-1]!r} "
          f"closed tab={d['back'][0].split('?')[-1]!r} url line={d['back'][1].split(' ', 1)[-1]!r}")
for k, d in widened:
    print(f"  WIDENED: deal {k + 1} {d}")
sys.exit(1 if widened else 0)
