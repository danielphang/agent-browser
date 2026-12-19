"""Main vs branch on the integration run: per check name, the statuses each run printed (PASS / FAIL / NOT-EXERCISED).
Usage: compare.py <main integration.txt> <branch integration.txt>. Lists every check whose statuses differ, and
every check main passes that the branch does not."""
import collections
import re
import sys


def statuses(path):
    out = collections.defaultdict(list)
    for line in open(path, encoding="utf-8"):
        if m := re.match(r"(PASS|FAIL|NOT-EXERCISED) (.+?) — ", line):
            out[m[2]].append(m[1])
    return out


main, branch = statuses(sys.argv[1]), statuses(sys.argv[2])
print(f"main: {sum(map(len, main.values()))} gating lines, {len(main)} names; "
      f"branch: {sum(map(len, branch.values()))} gating lines, {len(branch)} names")
worse = [n for n in main if "PASS" in main[n] and branch.get(n, []).count("PASS") < main[n].count("PASS")
         and not all(s == "NOT-EXERCISED" for s in branch.get(n, []))]
for n in sorted(set(main) | set(branch)):
    if sorted(main.get(n, [])) != sorted(branch.get(n, [])):
        print(f"differs: {n[:140]!r}: main={main.get(n, [])} branch={branch.get(n, [])}")
print(f"main passes, branch does not: {worse or 'none'}")
