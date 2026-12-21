"""Main against branch for t_abx.py. Every check name in main's ALL_CHECKS (origin/main) must be in the branch's list;
then the branch's status for each, from the full run (it/results.json, at 5c427f2d: the same abx/ tree as the head,
same-tree.txt) and the subset run at the head (integration-subset.txt: main's slider checks, added after 5c427f2d, and
#327's). A check does worse on the branch than on main only if the branch reports it FAIL. Run from the worktree root:
python3 regression.py <r1-coder folder>."""
import ast, json, re, subprocess, sys
from collections import Counter

def names(src):
    for n in ast.parse(src).body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS":
            return [ast.literal_eval(e) for e in n.value.elts]

ev = sys.argv[1]
main_sha = subprocess.run(["git", "rev-parse", "--short", "origin/main"], capture_output=True, text=True).stdout.strip()
main = names(subprocess.run(["git", "show", "origin/main:stealth-check/t_abx.py"], capture_output=True, text=True).stdout)
branch = names(open("stealth-check/t_abx.py").read())
status = {}
for st, name, *_ in json.load(open(f"{ev}/it/results.json")):
    if st != "INFO":
        status.setdefault(name, []).append(("full", st))
for line in open(f"{ev}/integration-subset.txt"):
    m = re.match(r"(PASS|FAIL|NOT-EXERCISED) (.*?) — ", line)
    if m:
        status.setdefault(next(n for n in branch if line.startswith(f"{m[1]} {n} — ")), []).append(("subset", m[1]))
print(f"origin/main {main_sha}: {len(main)} checks; branch: {len(branch)}; main's missing from the branch: "
      f"{[n for n in main if n not in branch]}")
print(f"added on the branch: {[n[:60] for n in branch if n not in main]}")
worst = {n: ("FAIL" if any(s == "FAIL" for _, s in v) else "NOT-EXERCISED" if any(s == "NOT-EXERCISED" for _, s in v)
             else "PASS") for n, v in status.items()}
print(f"branch status of main's checks: {dict(Counter(worst.get(n, 'unreported') for n in main))}")
print(f"branch status of its added checks: {[(worst.get(n, 'unreported'), status.get(n)) for n in branch if n not in main]}")
print("main's checks not PASS on the branch (NOT-EXERCISED: the screen was locked):")
for n in main:
    if worst.get(n) != "PASS":
        print(f"  {worst.get(n, 'unreported')} {status.get(n)}: {n[:140]}")
