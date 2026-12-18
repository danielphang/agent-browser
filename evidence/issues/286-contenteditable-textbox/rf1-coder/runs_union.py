"""Coder rf1 (#286): each t_abx.py check's result in every integration run at one head: how many runs passed it, and
every check that failed in any run, with the run and its line.

usage: python3 runs_union.py integration.txt integration-2.txt ..."""
import re, sys
from collections import defaultdict

results = defaultdict(dict)
for path in sys.argv[1:]:
    for i, line in enumerate(open(path), 1):
        if m := re.match(r"^(PASS|FAIL) (.*?) — ", line):
            results[m[2]][path] = (m[1], i)
runs = sys.argv[1:]
print(f"{len(results)} checks over {len(runs)} runs: {', '.join(runs)}")
for check, by_run in results.items():
    passed = sum(r == "PASS" for r, _ in by_run.values())
    if passed < len(runs):
        print(f"  {passed}/{len(runs)} PASS: {check}")
        for run, (r, i) in by_run.items():
            if r != "PASS":
                print(f"      {r} in {run} line {i}")
print(f"checks that passed in every run: {sum(all(r == 'PASS' for r, _ in v.values()) and len(v) == len(runs) for v in results.values())}")
print(f"checks that failed in every run: {sum(all(r == 'FAIL' for r, _ in v.values()) for v in results.values())}")
