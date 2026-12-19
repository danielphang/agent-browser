"""Compare t_abx.py gating checks (non-INFO) of two results.json files: main's code vs the branch, same tests."""
import json
import sys
from collections import Counter

main, branch = (json.load(open(p)) for p in sys.argv[1:3])
m = [(r[0], r[1]) for r in main if r[0] != "INFO"]
b = [(r[0], r[1]) for r in branch if r[0] != "INFO"]
print(f"# main={sys.argv[1]} branch={sys.argv[2]}")
print(f"# gating checks: main {len(m)}, branch {len(b)}; same names in the same order: {[n for _, n in m] == [n for _, n in b]}")
print(f"# main: {dict(Counter(s for s, _ in m))}  branch: {dict(Counter(s for s, _ in b))}")
pairs = list(zip(m, b))
groups = {
    "PASS on main, not PASS on branch": [(x, y) for x, y in pairs if x[0] == "PASS" and y[0] != "PASS"],
    "not PASS on main, PASS on branch": [(x, y) for x, y in pairs if x[0] != "PASS" and y[0] == "PASS"],
    "FAIL on both": [(x, y) for x, y in pairs if x[0] == y[0] == "FAIL"],
    "NOT-EXERCISED on both": [(x, y) for x, y in pairs if x[0] == y[0] == "NOT-EXERCISED"],
}
for title, rows in groups.items():
    print(f"\n{title} ({len(rows)}):")
    for x, y in rows:
        print(f"  {x[0]} -> {y[0]}: {x[1]}")
