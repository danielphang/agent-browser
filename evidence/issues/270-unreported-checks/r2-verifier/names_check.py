"""Check one t_abx.py run against its tree's ALL_CHECKS, and compare with a main run.

usage: python3 -I names_check.py <t_abx.py of the tree> <results.json of the run> [<main results.json> <main t_abx.py>]"""
import ast
import json
import sys
from collections import Counter


def all_checks(path):
    tree = ast.parse(open(path).read())
    return next(ast.literal_eval(n.value) for n in tree.body
                if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")


allc = all_checks(sys.argv[1])
rows = json.load(open(sys.argv[2]))
names = {n for _, n, *_ in rows}
print("ALL_CHECKS:", len(allc), "| statuses:", dict(Counter(st for st, *_ in rows)))
print("ALL_CHECKS names reported verbatim:", sum(n in names for n in allc), "of", len(allc))
print("names never reported:", [n for n in allc if n not in names])
print("'not reported' rows:", [n for st, n, d, _ in rows if d.startswith("not reported:")])
print("FAIL rows:", [(n, d[:160]) for st, n, d, _ in rows if st == "FAIL"])
print("NOT-EXERCISED rows:", sorted(n for st, n, *_ in rows if st == "NOT-EXERCISED"))
print("main's #235 / #350 names (ALL_CHECKS[222..229]) and their status:",
      [(i, [st for st, n, *_ in rows if n == allc[i]]) for i in range(222, min(230, len(allc)))])
if len(sys.argv) > 3:
    mrows = json.load(open(sys.argv[3]))
    mallc = all_checks(sys.argv[4])
    mnames = {n for _, n, *_ in mrows}
    print("main run statuses:", dict(Counter(st for st, *_ in mrows)))
    print("main run reports", sum(n in mnames for n in mallc), "of", len(mallc), "verbatim; missing:",
          [n for n in mallc if n not in mnames])
    print("NOT-EXERCISED same set as main:", sorted(n for st, n, *_ in rows if st == "NOT-EXERCISED")
          == sorted(n for st, n, *_ in mrows if st == "NOT-EXERCISED"))
