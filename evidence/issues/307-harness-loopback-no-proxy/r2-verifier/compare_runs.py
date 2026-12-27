"""#307 r1 verifier: compare two t_abx.py transcripts check by check. Usage: python3 compare_runs.py <main.txt> <branch.txt>.
A check is the text between the status word and " — "; INFO rows are left out. Prints each check whose status differs,
the checks only one run reported, and each run's SUMMARY line."""
import re
import sys
from collections import Counter


def statuses(path):
    rows = Counter()
    summary = ""
    for line in open(path, encoding="utf-8", errors="replace"):
        if line.startswith("SUMMARY:"):
            summary = line.strip()
        m = re.match(r"(PASS|FAIL|NOT-EXERCISED) (.*?)(?: — |$)", line.rstrip("\n"))
        if m:
            rows[(m.group(2), m.group(1))] += 1
    by_name = {}
    for (name, st), n in rows.items():
        by_name.setdefault(name, Counter())[st] += n
    return by_name, summary


main, msum = statuses(sys.argv[1])
branch, bsum = statuses(sys.argv[2])
print(f"main:   {msum}\nbranch: {bsum}\n")
both = sorted(set(main) & set(branch))
diff = [n for n in both if main[n] != branch[n]]
print(f"checks in both runs: {len(both)}; with a different status: {len(diff)}")
for n in diff:
    print(f"  main={dict(main[n])} branch={dict(branch[n])}  {n[:150]}")
for label, only in (("main", sorted(set(main) - set(branch))), ("branch", sorted(set(branch) - set(main)))):
    print(f"checks only in the {label} run: {len(only)}")
    for n in only:
        print(f"  {dict((main if label == 'main' else branch)[n])}  {n[:150]}")
worse = [n for n in diff if branch[n]["FAIL"] > main[n]["FAIL"]]
print(f"\nchecks where the branch fails more often than main: {len(worse)}")
for n in worse:
    print(f"  {n[:150]}")
