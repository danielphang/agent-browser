"""#374: compare two t_abx.py runs' results.json, and count how often the branch run reported each ALL_CHECKS name.

Usage: python compare_results.py <main results.json> <branch results.json> <branch t_abx.py>
results.json rows are [status, name, detail, design]. INFO rows (non-gating, some named per command) are counted only.
"""
import ast
import json
import sys
from collections import Counter

main, branch = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3])
tree = ast.parse(open(sys.argv[3], encoding="utf-8").read())
names = [e.value for e in next(n.value for n in tree.body if isinstance(n, ast.Assign)
                               and getattr(n.targets[0], "id", None) == "ALL_CHECKS").elts]

for label, rows in (("main", main), ("branch", branch)):
    print(f"{label}: {dict(Counter(r[0] for r in rows))}")
gated = [[(r[0], r[1]) for r in rows if r[0] != "INFO"] for rows in (main, branch)]
print(f"gating rows: main {len(gated[0])}, branch {len(gated[1])}")
print(f"same names in the same order: {[n for _, n in gated[0]] == [n for _, n in gated[1]]}")
diff = [(i, a, b) for i, (a, b) in enumerate(zip(*gated)) if a != b]
print(f"rows whose status differs: {diff}")
seen = Counter(r[1] for r in branch)
print(f"branch: ALL_CHECKS names {len(names)}; reported once {sum(seen[n] == 1 for n in names)}; "
      f"never {[n for n in names if seen[n] == 0]}; more than once {[(n, seen[n]) for n in names if seen[n] > 1]}")
print(f"branch rows with the never-reported detail: {[r[1] for r in branch if r[2].startswith('not reported')]}")
