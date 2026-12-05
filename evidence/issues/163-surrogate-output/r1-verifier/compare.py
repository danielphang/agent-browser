"""Main vs branch: per-check status from t_abx.py output files. Usage: python3 compare.py main.txt branch.txt [branch2.txt]"""
import re
import sys

def statuses(path):
    out = {}
    for ln in open(path, encoding="utf-8", errors="backslashreplace"):
        m = re.match(r"(PASS|FAIL|NOT-EXERCISED|INFO) (.+?) — ", ln)
        if m:
            out[m.group(2)] = m.group(1)
    return out

main, *branches = [statuses(p) for p in sys.argv[1:]]
names = sys.argv[2:]
for name, br in zip(names, branches):
    worse = [k for k, v in main.items() if v == "PASS" and br.get(k) != "PASS"]
    better = [k for k, v in br.items() if v == "PASS" and main.get(k) != "PASS"]
    print(f"{name}: {len(br)} checks; main: {len(main)} checks; missing on branch: {sorted(set(main) - set(br))}")
    print(f"  PASS on main, not PASS on branch ({len(worse)}): {worse}")
    print(f"  PASS on branch, not PASS on main ({len(better)}): {better}")
