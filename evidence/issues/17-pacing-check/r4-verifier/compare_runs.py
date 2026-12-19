"""Main-vs-branch regression: for every check name both t_abx.py runs report, list any that PASS on main but not on the
branch. Usage: python3 compare_runs.py integration-main.txt integration.txt"""
import re, sys
from collections import defaultdict

def results(path):
    out = defaultdict(list)
    for ln in open(path, encoding="utf-8", errors="replace"):
        m = re.match(r"^(PASS|FAIL|NOT-EXERCISED) (.+?) — ", ln)
        if m:
            out[m.group(2)].append(m.group(1))
    return out

main, branch = results(sys.argv[1]), results(sys.argv[2])
for name, path in (("main", sys.argv[1]), ("branch", sys.argv[2])):
    s = [ln.strip() for ln in open(path, encoding="utf-8", errors="replace") if ln.startswith("SUMMARY")]
    print(f"{name}: {s[-1] if s else 'no SUMMARY'}")
shared = sorted(set(main) & set(branch))
print(f"check names: main {len(main)}, branch {len(branch)}, shared {len(shared)}")
print("only on branch:", sorted(set(branch) - set(main)))
print("only on main:", sorted(set(main) - set(branch)))
worse = [n for n in shared if "FAIL" in branch[n] and "FAIL" not in main[n]]
better = [n for n in shared if "FAIL" in main[n] and "FAIL" not in branch[n]]
print(f"shared checks main passes and branch fails: {len(worse)}")
for n in worse: print("  WORSE", n, main[n], branch[n])
print(f"shared checks branch passes and main fails: {len(better)}")
for n in better: print("  BETTER", n, main[n], branch[n])
