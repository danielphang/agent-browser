#!/usr/bin/env python3
"""Report how much merged code has no unlocked integration run behind it.

Usage: unlocked_run_debt.py [--rev REV] [--repo DIR] [--max-merges N] [--max-days N] [--json]

`stealth-check/t_abx.py` prints `INFO frontmost before launch: pid=… bundle=…` and marks its focus checks
NOT-EXERCISED when that bundle is the login window. This script reads the run outputs committed under `evidence/`
at REV (default HEAD) and finds the newest commit on main that added an unlocked run: one whose bundle is another
app and whose focus checks reported PASS or FAIL. It then counts the later commits that changed `abx/` or
`stealth-check/`.

Prints one line and exits:
  0  ok     the debt is within both limits
  1  fail   more than --max-merges code merges since the last unlocked run, or at least one such merge and
            more than --max-days days
  2  error  git could not read REV

Reads git only: no browser, no network. Standard library only.
"""
import argparse
import json
import re
import subprocess
import sys
from collections import namedtuple
from datetime import datetime

LOCKED = "com.apple.loginwindow"
CODE = ("abx/", "stealth-check/")
MAX_MERGES = 10
MAX_DAYS = 3
RUN_COMMAND = "uv run --project abx python stealth-check/t_abx.py"

FRONT = re.compile(r"^INFO frontmost before launch: pid=\S+ bundle=(\S+)")
RESULT = re.compile(r"^(PASS|FAIL|NOT-EXERCISED) (.+?) — (.*)")
# One pattern for `git grep -E`: every line read_run() looks at.
GREP = r"^(INFO frontmost before launch: pid=|PASS |FAIL |NOT-EXERCISED )"
ASK = re.compile(r"#(\d+) \(one unlocked `t_abx\.py` run on main\)")

Run = namedtuple("Run", "bundle exercised not_exercised")
Commit = namedtuple("Commit", "sha date code runs")


def is_focus_check(name):
    """The names t_abx.py's check() refuses to pass on a locked screen."""
    return name.startswith("focus:") or "frontmost" in name


def read_run(lines):
    """One t_abx.py output -> Run, or None when the text has no frontmost line (it is no integration run)."""
    bundle, exercised, not_exercised = None, 0, []
    for line in lines:
        front = FRONT.match(line)
        if front:
            bundle = bundle or front.group(1)
            continue
        result = RESULT.match(line)
        if not result:
            continue
        status, name, detail = result.groups()
        if status == "NOT-EXERCISED" or detail.startswith("NOT EXERCISED"):  # the second form predates #81
            not_exercised.append(name)
        elif is_focus_check(name):
            exercised += 1
    return Run(bundle, exercised, not_exercised) if bundle else None


def unlocked(run):
    return run.bundle not in (LOCKED, "None") and run.exercised > 0 and not run.not_exercised


def debt(commits):
    """commits: main's history, oldest first. -> dict of the numbers the line reports."""
    last = max((i for i, c in enumerate(commits) if any(unlocked(r) for r in c.runs)), default=None)
    since = commits[0] if last is None else commits[last]
    merges = sum(c.code for c in commits[(last + 1 if last is not None else 0):])
    latest = next((c for c in reversed(commits) if c.runs), None)
    widest = max(latest.runs, key=lambda r: len(r.not_exercised)) if latest else Run(None, 0, [])
    return {
        "last_unlocked": None if last is None else {"sha": since.sha[:8], "date": since.date[:10]},
        "merges": merges,
        "days": (datetime.fromisoformat(commits[-1].date) - datetime.fromisoformat(since.date)).days,
        "not_exercised": len(widest.not_exercised),
        "not_exercised_names": sorted(set(widest.not_exercised)),
    }


def over(d, max_merges=MAX_MERGES, max_days=MAX_DAYS):
    return d["merges"] > max_merges or (d["merges"] > 0 and d["days"] > max_days)


def line(d, failed, issue=None, max_merges=MAX_MERGES, max_days=MAX_DAYS):
    last = d["last_unlocked"]
    since = f"the last unlocked integration run ({last['date']}, {last['sha']})" if last else \
        "the first commit; no unlocked integration run is on record"
    text = (f"unlocked-run debt: {'FAIL' if failed else 'ok'} - {d['merges']} code merges and {d['days']} days since "
            f"{since}; {d['not_exercised']} focus checks not exercised in the latest run on record "
            f"(limits: {max_merges} merges, {max_days} days).")
    if failed:
        text += (f" To clear it: unlock the screen, run `{RUN_COMMAND}` on main and commit its output under "
                 f"evidence/" + (f" (issue #{issue} asks for this run)." if issue else "."))
    return text


def git(repo, *args):
    out = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, errors="replace")
    if out.returncode not in (0, 1):  # git grep exits 1 when nothing matches
        raise RuntimeError(out.stderr.strip() or f"git {args[0]} exited {out.returncode}")
    return out.stdout


def history(repo, rev):
    """Main's first-parent history at rev, oldest first, each commit with the runs whose output it added."""
    grep = git(repo, "grep", "-E", GREP, rev, "--", "evidence")
    lines_of = {}
    for row in grep.splitlines():
        path, _, text = row[len(rev) + 1:].partition(":")
        lines_of.setdefault(path, []).append(text)
    runs_of = {path: run for path, lines in lines_of.items() if (run := read_run(lines))}

    commits = []
    log = git(repo, "log", "--first-parent", "--reverse", "--no-renames", "--name-status", "--format=%x00%H %cI", rev)
    for block in log.split("\0")[1:]:
        head, *rows = block.splitlines()
        sha, date = head.split()
        paths = [row.split("\t") for row in rows if "\t" in row]
        commits.append(Commit(sha, date, any(p.startswith(CODE) for _, p in paths),
                              [runs_of[p] for status, p in paths if status == "A" and p in runs_of]))
    return commits


def asked_in(repo, rev):
    """The newest issue evidence/INDEX.md names as asking for an unlocked run on main, or None."""
    try:
        numbers = [int(n) for n in ASK.findall(git(repo, "show", f"{rev}:evidence/INDEX.md"))]
    except RuntimeError:
        return None
    return max(numbers, default=None)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--rev", default="HEAD")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--max-merges", type=int, default=MAX_MERGES)
    ap.add_argument("--max-days", type=int, default=MAX_DAYS)
    ap.add_argument("--json", action="store_true", help="print the numbers as JSON")
    args = ap.parse_args(argv)
    try:
        rev = git(args.repo, "rev-parse", "--verify", f"{args.rev}^{{commit}}").strip()
        d = debt(history(args.repo, rev))
        issue = asked_in(args.repo, rev)
    except (RuntimeError, OSError) as e:
        print(f"unlocked-run debt: error - {e}")
        return 2
    failed = over(d, args.max_merges, args.max_days)
    text = line(d, failed, issue, args.max_merges, args.max_days)
    print(json.dumps({**d, "failed": failed, "issue": issue, "line": text}) if args.json else text)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
