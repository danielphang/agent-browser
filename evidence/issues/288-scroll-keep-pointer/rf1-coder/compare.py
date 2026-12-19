"""Compare t_abx.py gating checks (non-INFO) of two results.json files by name (repeated names by occurrence), so a
run with checks added in between still lines up: main's code (older t_abx.py) against the branch."""
import json
import sys
from collections import Counter


def keyed(path):
    seen, out = Counter(), {}
    for status, name, *_ in json.load(open(path)):
        if status != "INFO":
            seen[name] += 1
            out[(name, seen[name])] = status
    return out


main, branch = keyed(sys.argv[1]), keyed(sys.argv[2])
print(f"# main={sys.argv[1]} branch={sys.argv[2]}")
print(f"# gating checks: main {len(main)}, branch {len(branch)}")
print(f"# main: {dict(Counter(main.values()))}  branch: {dict(Counter(branch.values()))}")
both = [k for k in branch if k in main]
groups = {
    "PASS on main, not PASS on branch": [k for k in both if main[k] == "PASS" and branch[k] != "PASS"],
    "not PASS on main, PASS on branch": [k for k in both if main[k] != "PASS" and branch[k] == "PASS"],
    "FAIL on both": [k for k in both if main[k] == branch[k] == "FAIL"],
    "NOT-EXERCISED on both": [k for k in both if main[k] == branch[k] == "NOT-EXERCISED"],
    "only on branch (checks added since)": [k for k in branch if k not in main],
    "only on main": [k for k in main if k not in branch],
}
for title, rows in groups.items():
    print(f"\n{title} ({len(rows)}):")
    for k in rows:
        print(f"  {main.get(k, '-')} -> {branch.get(k, '-')}: {k[0]}")
