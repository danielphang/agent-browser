"""Compare gating check results of two t_abx runs (results.json): usage compare.py <branch dir> <main dir>"""
import json
import sys
from collections import Counter

RANK = {"FAIL": 0, "NOT-EXERCISED": 1, "PASS": 2}


def load(d):
    return {name: status for status, name, *_ in json.load(open(f"{d}/results.json")) if status in RANK}


branch, main = load(sys.argv[1]), load(sys.argv[2])
print(f"branch ({sys.argv[1]}): {sorted(Counter(branch.values()).items())}")
print(f"main abx ({sys.argv[2]}): {sorted(Counter(main.values()).items())}")
diff = sorted(n for n in branch.keys() | main.keys() if branch.get(n) != main.get(n))
print(f"checks with a different result: {len(diff)}")
for n in diff:
    print(f"  main={main.get(n)} branch={branch.get(n)}: {n[:150]}")
better = [n for n in diff if RANK.get(main.get(n), -1) > RANK.get(branch.get(n), -1)]
print(f"checks where main does better than the branch: {len(better)}")
for n in better:
    print(f"  {n[:150]}")
