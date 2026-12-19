"""Compare a scratch t_abx.py run (31 check_* calls removed) with the names those functions report.

usage: python3 -I analyze_scratch.py <t_abx.py of the tree> <results.json of the scratch run> <removed-calls.list>

For each removed function it lists the ALL_CHECKS indices it reports (constant subscripts, plus the literal loop
tuples for the five functions that index with a loop variable) and the status each name got in the scratch run."""
import ast
import json
import sys
from collections import Counter

LOOPS = {  # functions whose ALL_CHECKS subscripts use a loop variable: indices read from the loop's literal tuple
    "check_cut_emoji": [104, 105], "check_strip": [137, 138, 139], "check_wheel_point": [203, 204],
    "check_leave_site_stays": [192, 193], "check_download": [214, 215]}
tree = ast.parse(open(sys.argv[1]).read())
allc = next(ast.literal_eval(n.value) for n in tree.body
            if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
rows = json.load(open(sys.argv[2]))
removed = open(sys.argv[3]).read().split()
status = {}
for st, n, d, _ in rows:
    status.setdefault(n, []).append((st, d[:60]))
print("statuses:", dict(Counter(st for st, *_ in rows)))
expected = set()
for fn in removed:
    idx = sorted({int(ast.literal_eval(s.slice)) for s in ast.walk(funcs[fn]) if isinstance(s, ast.Subscript)
                  and getattr(s.value, "id", None) == "ALL_CHECKS" and isinstance(s.slice, ast.Constant)}
                 | set(LOOPS.get(fn, [])))
    expected |= {allc[i] for i in idx}
    got = [status.get(allc[i], [("ABSENT", "")])[0][0] for i in idx]
    ok = all(status.get(allc[i]) == [("FAIL", "not reported: nothing in the run checked it")] for i in idx)
    print(f"{fn}: indices {idx} -> {got}  {'all FAIL not-reported' if ok else 'NOT all FAIL not-reported'}")
unrep = {n for st, n, d, _ in rows if st == "FAIL" and d.startswith("not reported:")}
print("names the removed functions report (static):", len(expected))
print("FAIL 'not reported' rows:", len(unrep))
print("not-reported == expected:", unrep == expected)
print("expected but not FAIL not-reported:", sorted(expected - unrep))
print("FAIL not-reported but not expected:", sorted(unrep - expected))
print("expected names absent from the run entirely:", sorted(n for n in expected if n not in status))
print("other FAIL rows:", [(n, d[:120]) for st, n, d, _ in rows if st == "FAIL" and not d.startswith("not reported:")])
print("ALL_CHECKS names never reported in any row:", sorted(set(allc) - set(status)))
