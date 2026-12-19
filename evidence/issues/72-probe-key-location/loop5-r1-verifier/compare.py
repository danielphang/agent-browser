# usage: compare.py <main results.json> <branch results.json> <branch t_abx.py> [<main t_abx.py>]
# INFO-only rows (B6 focus/blur, named by ref) are not compared: their names shift with every ref number.
# Per check name: main vs branch status; regressions = PASS on main, not PASS on branch.
# Also: every ALL_CHECKS name in the branch file reported exactly once on the branch.
import ast, json, sys
from collections import Counter
m, b = (json.load(open(p)) for p in sys.argv[1:3])
for n in ast.parse(open(sys.argv[3]).read()).body:
    if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS":
        names = [ast.literal_eval(e) for e in n.value.elts]
mnames = []
if len(sys.argv) > 4:
    for n in ast.parse(open(sys.argv[4]).read()).body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS":
            mnames = [ast.literal_eval(e) for e in n.value.elts]
def tally(r): return Counter(st for st, *_ in r)
print("main:", dict(tally(m)), " branch:", dict(tally(b)))
ms = {}; bs = {}
for st, name, *_ in m: ms.setdefault(name, []).append(st)
for st, name, *_ in b: bs.setdefault(name, []).append(st)
for name in sorted(set(ms) | set(bs)):
    if ms.get(name) != bs.get(name) and not {*ms.get(name, []), *bs.get(name, [])} <= {"INFO"}:
        print(f"DIFF {name[:120]!r}: main={ms.get(name)} branch={bs.get(name)}")
print("regressions (PASS on main, not all PASS on branch):",
      [n[:100] for n in ms if "PASS" in ms[n] and set(bs.get(n, [])) != {"PASS"}])
lock = lambda d: "NOT EXERCISED" in d or "screen locked" in d
for side, r in (("main", m), ("branch", b)):
    print(f"{side} FAIL lines not lock-forced:", [(nm[:100], d[:160]) for st, nm, d, *_ in r if st == "FAIL" and not lock(d)])
cnt = Counter(name for _, name, *_ in b)
print("branch ALL_CHECKS names reported != once:", [(n[:100], cnt[n]) for n in names if cnt[n] != 1])
mcnt = Counter(name for _, name, *_ in m)
print("main ALL_CHECKS names reported != once:", [(n[:100], mcnt[n]) for n in mnames if mcnt[n] != 1])
c13 = [x for x in b if "(C13)" in x[1]]
print("C13 rows on branch:", json.dumps(c13)[:600])
