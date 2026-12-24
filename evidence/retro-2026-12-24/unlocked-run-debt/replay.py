#!/usr/bin/env python3
"""Replay unlocked_run_debt.py over main's history: run it as of every commit and print what it would have said.

Usage, from the repo root:
  python3 evidence/retro-2026-12-24/unlocked-run-debt/replay.py [REV] > evidence/retro-2026-12-24/unlocked-run-debt/replay-output.md

REV defaults to da7277cb, the commit this replay was first run on, so a rerun prints the same table. Each row is one
`unlocked_run_debt.py --rev <commit> --json` call with the default limits; the row's verdict is that call's exit code.
Reads git only.
"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
CHECK = REPO / "dev-skills/devel-workflow/scripts/unlocked_run_debt.py"
DEFAULT_REV = "da7277cb"

# Main as each loop was launched. evidence/INDEX.md and dev-skills/devel-loop-workflow/SKILL.md record five loops;
# neither records a launch commit, so each one here is the last commit on main before that loop's first merge.
LAUNCHES = [
    ("loop 1", "730a96a2", "first loop-1 merge is #25, the next commit"),
    ("loop 2", "1ec5375b", "the commit that added /devel-loop-workflow; loop 2 merged nothing"),
    ("loop 3", "0dbb895b", "first loop-3 merge is #69, the next commit"),
    ("loop 4", "b2feab33", "the commit that set up loop 4's workers, after loop 3's ledger"),
    ("loop 5", "41c5f953", "the lane A2 commit; first loop-5 merge is #366, the next commit"),
]
LIMITS = [(5, 2), (10, 3), (20, 7), (30, 14)]


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, check=True).stdout


def check_at(sha):
    out = subprocess.run([sys.executable, str(CHECK), "--repo", str(REPO), "--rev", sha, "--json"],
                         capture_output=True, text=True)
    return {**json.loads(out.stdout), "exit": out.returncode}


def main():
    rev = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_REV
    log = git("log", "--first-parent", "--reverse", "--format=%H\t%cI\t%s", rev).splitlines()
    commits = [dict(zip(("sha", "date", "subject"), row.split("\t", 2))) for row in log]
    with ThreadPoolExecutor(8) as pool:
        for c, r in zip(commits, pool.map(check_at, [c["sha"] for c in commits])):
            c.update(r, sha=c["sha"][:8], date=c["date"][:10])
            c["unlocked_here"] = bool(r["last_unlocked"]) and r["last_unlocked"]["sha"] == c["sha"]
    n = len(commits)
    by_sha = {c["sha"]: i for i, c in enumerate(commits)}

    print(f"# Replay of unlocked_run_debt.py over main ({n} commits, up to {commits[-1]['sha']})\n")
    print("Default limits: fail above 10 code merges since the last unlocked run, or above 3 days with at least one.\n")

    fails = [i for i, c in enumerate(commits) if c["exit"] == 1]
    print("## Summary\n")
    if not fails:
        print("The check never fails.\n")
    for k, start in enumerate(i for i in fails if i == 0 or commits[i - 1]["exit"] != 1):
        c, end = commits[start], commits[-1]
        stop = next((j for j in range(start, n) if commits[j]["exit"] != 1), n)
        print(f"- {'First fails' if k == 0 else 'Fails again'} at {c['date']} {c['sha']} (commit {start + 1} of {n}): "
              f"{c['merges']} code merges, {c['days']} days, {c['not_exercised']} focus checks not exercised.")
        if stop < n:
            print(f"  Fails for {stop - start} commit(s); goes quiet at {commits[stop]['date']} {commits[stop]['sha']}, "
                  f"which {'adds an unlocked run' if commits[stop]['unlocked_here'] else 'adds no unlocked run'}.")
        else:
            print(f"  Fails at each of the {n - start} commits from there to {end['sha']}. After {c['sha']}: "
                  f"{end['merges'] - c['merges']} more code merges ({n - 1 - start} commits of any kind), and the "
                  f"not-exercised focus checks went from {c['not_exercised']} to {end['not_exercised']} "
                  f"(+{end['not_exercised'] - c['not_exercised']}).")
    print(f"- At {commits[-1]['sha']}: `{commits[-1]['line']}`\n")

    print("## Unlocked runs on record\n")
    unlocked = [i for i, c in enumerate(commits) if c["unlocked_here"]]
    if not unlocked:
        print("None. The check counts from the first commit.\n")
    else:
        print("| commit date | commit | exit at that commit | code merges counted there | subject |")
        print("|---|---|---|---|---|")
        for i in unlocked:
            c = commits[i]
            print(f"| {c['date']} | {c['sha']} | {c['exit']} | {c['merges']} | {c['subject'][:70]} |")
        quiet = all(commits[i]["exit"] == 0 and commits[i]["merges"] == 0 for i in unlocked)
        print(f"\nThe count is 0 and the exit is 0 at every one of these commits: {'yes' if quiet else 'no'}.\n")

    print("## Loop launches\n")
    print("| loop | main at launch | date | exit | code merges | days | not exercised | how the commit was picked |")
    print("|---|---|---|---|---|---|---|---|")
    for name, sha, why in LAUNCHES:
        if sha not in by_sha:
            print(f"| {name} | {sha} | not in this history | | | | | {why} |")
            continue
        c = commits[by_sha[sha]]
        print(f"| {name} | {sha} | {c['date']} | {c['exit']} {'FAIL' if c['exit'] else 'ok'} | {c['merges']} | "
              f"{c['days']} | {c['not_exercised']} | {why} |")

    print("\n## Other limits\n")
    print("Recomputed from the same per-commit numbers.\n")
    print("| max merges | max days | first failing commit | failing commits | fails at the loop launches |")
    print("|---|---|---|---|---|")
    for mm, md in LIMITS:
        bad = [c["merges"] > mm or (c["merges"] > 0 and c["days"] > md) for c in commits]
        first = next((f"{c['date']} {c['sha']} ({i + 1} of {n})" for i, c in enumerate(commits) if bad[i]), "never")
        at = ", ".join(name for name, sha, _ in LAUNCHES if sha in by_sha and bad[by_sha[sha]]) or "none"
        print(f"| {mm} | {md} | {first} | {sum(bad)} | {at} |")

    print("\n## Every commit\n")
    print("| # | commit date | commit | unlocked run added | code merges since | days since | not exercised | exit |")
    print("|---|---|---|---|---|---|---|---|")
    for i, c in enumerate(commits):
        print(f"| {i + 1} | {c['date']} | {c['sha']} | {'yes' if c['unlocked_here'] else ''} | {c['merges']} | "
              f"{c['days']} | {c['not_exercised']} | {c['exit']} |")


if __name__ == "__main__":
    main()
