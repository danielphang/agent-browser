"""#167 main vs branch: per-check status in two t_abx.py runs of the same tests commit (main's code, then the fix)."""
import re, sys

def statuses(path):
    out = {}
    for ln in open(path, encoding="utf-8"):
        if m := re.match(r"^(PASS|FAIL|NOT-EXERCISED) (.+?) — ", ln):
            out[m[2]] = m[1]
    return out

main, branch = statuses(sys.argv[1]), statuses(sys.argv[2])
print(f"checks: main {len(main)}, branch {len(branch)}")
worse = [n for n in main if main[n] == "PASS" and branch.get(n) != "PASS"]
better = [n for n in branch if branch[n] == "PASS" and main.get(n) != "PASS"]
print(f"PASS on main, not PASS on the branch ({len(worse)}):")
for n in worse:
    print(f"  {main[n]} -> {branch.get(n)}  {n}")
print(f"not PASS on main, PASS on the branch ({len(better)}):")
for n in better:
    print(f"  {main.get(n)} -> PASS  {n}")
print("not PASS on both:")
for n in main:
    if main[n] != "PASS" and branch.get(n) != "PASS":
        print(f"  {main[n]} / {branch.get(n)}  {n}")
