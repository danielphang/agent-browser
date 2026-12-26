"""Summarize one t_abx.py run against the ALL_CHECKS list of the tree it ran from.

usage: python3 -I analyze_run.py <t_abx.py> <results.json>"""
import ast
import json
import sys
from collections import Counter

tree = ast.parse(open(sys.argv[1]).read())
allc = next(ast.literal_eval(n.value) for n in tree.body
            if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
rows = json.load(open(sys.argv[2]))
names = {n for _, n, *_ in rows}
print("statuses:", dict(Counter(st for st, *_ in rows)))
print("ALL_CHECKS:", len(allc), "reported verbatim:", sum(n in names for n in allc))
print("ALL_CHECKS names not reported verbatim:", [(i, n[:70]) for i, n in enumerate(allc) if n not in names])
print("FAIL 'not reported' rows:", [n for st, n, d, _ in rows if st == "FAIL" and d.startswith("not reported:")])
print("FAIL rows:", [(n, d[:160]) for st, n, d, _ in rows if st == "FAIL"])
print("NOT-EXERCISED rows:", [n for st, n, *_ in rows if st == "NOT-EXERCISED"])
gating_outside = Counter(n for st, n, *_ in rows if st != "INFO" and n not in allc)
print("gating rows whose name is not in ALL_CHECKS:", dict(gating_outside))
print("ALL_CHECKS[70] rows:", [(st, d[:40]) for st, n, d, _ in rows if n == allc[70]])
