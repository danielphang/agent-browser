"""r1 verifier: main 5aee27ca vs branch, the same t_abx.py run on the same lane, one after the other.

Compares the two results.json files row by row: (status, name) for every gating row (PASS/FAIL/NOT-EXERCISED) and for
every row, in order, and counts how often each ALL_CHECKS name was reported.
usage: python3 compare_runs.py <main results.json> <branch results.json> <branch t_abx.py>"""
import ast, json, sys
from collections import Counter

main, branch = (json.load(open(p)) for p in sys.argv[1:3])
tree = ast.parse(open(sys.argv[3]).read())
names = [e.value for e in next(n.value for n in tree.body if isinstance(n, ast.Assign)
                               and getattr(n.targets[0], "id", None) == "ALL_CHECKS").elts]

def rows(r):
    return r["results"] if isinstance(r, dict) else r

M, B = rows(main), rows(branch)
gate = lambda rs: [(r[0], r[1]) for r in rs if r[0] != "INFO"]
for label, rs in (("main", M), ("branch", B)):
    print(f"{label}: {dict(Counter(r[0] for r in rs))}")
gm, gb = gate(M), gate(B)
print(f"gating rows: main {len(gm)}, branch {len(gb)}")
print(f"gating rows equal in name, order and status: {gm == gb}")
print(f"gating names in the same order: {[n for _, n in gm] == [n for _, n in gb]}")
print("gating rows whose status differs:", [(i, a, b) for i, (a, b) in enumerate(zip(gm, gb)) if a != b])
print(f"all rows (INFO included) equal in name and order: {[r[1] for r in M] == [r[1] for r in B]}")
if [r[1] for r in M] != [r[1] for r in B]:
    a, b = Counter(r[1] for r in M), Counter(r[1] for r in B)
    print("  names only or more often in main:", list((a - b).items())[:10])
    print("  names only or more often in branch:", list((b - a).items())[:10])
for label, rs in (("main", M), ("branch", B)):
    c = Counter(r[1] for r in rs)
    print(f"{label}: ALL_CHECKS names {len(names)}; reported once {sum(c[n] == 1 for n in names)}; "
          f"never {[n for n in names if c[n] == 0]}; more than once {[(n, c[n]) for n in names if c[n] > 1]}")
    print(f"{label}: rows with the never-reported detail (#270): {[r[1] for r in rs if 'not reported' in str(r[2])]}")
    print(f"{label}: FAIL rows: {[r[1] for r in rs if r[0] == 'FAIL']}")
import re
norm = lambda rs: [re.sub(r"\b(f\d+)?e\d+\b", "e<N>", r[1]) for r in rs]
nm, nb = norm(M), norm(B)
print(f"all rows equal in name and order once ref ids (e<n> and frame refs f<n>e<n>, which differ run to run) read e<N>: {nm == nb}")
if nm != nb:
    print("  first differing row:", next((i, a, b) for i, (a, b) in enumerate(zip(nm, nb)) if a != b))
