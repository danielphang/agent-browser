"""Compare two t_abx.py runs check by check: main's code (red tree) vs the branch. Usage: compare.py main.txt branch.txt"""
import re
import sys


def results(path):
    out = {}
    for line in open(path):
        m = re.match(r"^(PASS|FAIL|NOT-EXERCISED) (.+?) — ", line)
        if m:
            out[m.group(2)] = m.group(1)
    return out


main, branch = results(sys.argv[1]), results(sys.argv[2])
print(f"main:   {sys.argv[1]}  ({len(main)} gating checks)")
print(f"branch: {sys.argv[2]}  ({len(branch)} gating checks)")
worse = [n for n in main if main[n] == "PASS" and branch.get(n) != "PASS"]
better = [n for n in main if main[n] != "PASS" and branch.get(n) == "PASS"]
same_bad = [n for n in main if main[n] != "PASS" and branch.get(n) == main[n]]
missing = sorted(set(main) ^ set(branch))
print(f"\nPASS on main, not PASS on branch ({len(worse)}):")
print("\n".join(f"  {main[n]} -> {branch.get(n)}  {n}" for n in worse) or "  none")
print(f"\nnot PASS on main, PASS on branch ({len(better)}):")
print("\n".join(f"  {main[n]} -> PASS  {n}" for n in better) or "  none")
print(f"\nsame non-PASS result on both ({len(same_bad)}):")
print("\n".join(f"  {main[n]}  {n}" for n in same_bad) or "  none")
print(f"\nin one run only ({len(missing)}):")
print("\n".join(f"  {n}" for n in missing) or "  none")
