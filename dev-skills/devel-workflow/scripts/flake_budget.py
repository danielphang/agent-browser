#!/usr/bin/env python3
"""Fail when a known flake has been excused in too many merged changes.

Usage: flake_budget.py [--rev origin/main] [--budget 3] [--registry flakes.tsv]

Reads the evidence committed at --rev, through git, with no network:
  evidence/issues/<issue>/REPORT.md        a line that says "fail" and "flak" and cites a flake issue (#N)
  evidence/issues/<issue>/<round>/flakes.txt   any line that cites a flake issue (#N)
One evidence/issues/<issue>/ folder is one merged change. Its date is the UTC date of the first-parent commit
that added the file. The flake issues are the rows of flakes.tsv beside this skill (read from the working tree):
  <issue number> TAB <fixing PR, or - while open> TAB <check>
A flake with a fixing PR is skipped. An open flake excused in --budget or more merged changes is over budget.

Prints one line per open flake and one OVER BUDGET line per flake over budget, and exits:
  0   every open flake is under budget
  1   a flake is over budget
  2   bad arguments, registry or git error

Standard library only.
"""
import argparse
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

BUDGET = 3
REGISTRY = Path(__file__).resolve().parents[1] / "flakes.tsv"
REPORTS = ":(glob)evidence/issues/*/REPORT.md"
FLAKE_FILES = ":(glob)evidence/issues/*/*/flakes.txt"


def parse_registry(text):
    """{issue number: (fixing PR or None, check)} from the registry's lines."""
    flakes = {}
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        cells = [c.strip() for c in line.split("\t")]
        if len(cells) != 3 or not cells[0].isdigit() or not (cells[1] == "-" or cells[1].isdigit()) or not cells[2]:
            raise ValueError(f"flakes.tsv line {n}: want '<issue>TAB<fixing PR or ->TAB<check>', got {line!r}")
        flakes[int(cells[0])] = (None if cells[1] == "-" else int(cells[1]), cells[2])
    return flakes


def excuses_in(lines, issues):
    """{issue: {path, ...}} from (path, text) lines of REPORT.md and flakes.txt files.

    A flakes.txt line excuses every flake issue it cites. A REPORT.md line does so only when it also says
    "fail" and "flak", so a line that only names the issue is left out.
    """
    found = {}
    for path, text in lines:
        if path.endswith("/REPORT.md") and not (re.search("fail", text, re.I) and re.search("flak", text, re.I)):
            continue
        for number in re.findall(r"#(\d+)\b", text):
            if int(number) in issues:
                found.setdefault(int(number), set()).add(path)
    return found


def tally(excuses, added):
    """{issue: {change folder: date}} from excuses_in()'s paths and each path's added date; earliest date wins."""
    out = {}
    for issue, paths in excuses.items():
        for path in paths:
            change = path.split("/")[2]
            day = added.get(path, "")
            changes = out.setdefault(issue, {})
            if change not in changes or day < changes[change]:
                changes[change] = day
    return out


def report(flakes, changes_by_issue, budget, as_of):
    """(lines to print, over-budget issue numbers). Fixed flakes are named in one line and never counted."""
    lines, over = [], []
    for issue in sorted(flakes):
        fixed_by, check = flakes[issue]
        if fixed_by is not None:
            continue
        days = sorted(changes_by_issue.get(issue, {}).values())
        if not days:
            lines.append(f"ok           #{issue}  excused in 0 merged changes  {check}")
            continue
        age = (date.fromisoformat(as_of) - date.fromisoformat(days[0])).days
        fact = f"excused in {len(days)} merged changes, first {days[0]}, latest {days[-1]}, {age} days old"
        if len(days) >= budget:
            over.append(issue)
            lines.append(f"OVER BUDGET  {check} (#{issue}): {fact}; fix before the next merge that would excuse it")
        else:
            lines.append(f"ok           #{issue}  {fact}  {check}")
    fixed = [f"#{i} (PR #{flakes[i][0]})" for i in sorted(flakes) if flakes[i][0] is not None]
    if fixed:
        lines.append("fixed, not counted: " + ", ".join(fixed))
    return lines, over


def git(*args, ok=(0,)):
    done = subprocess.run(["git", *args], capture_output=True, text=True, errors="replace",
                          env={**os.environ, "TZ": "UTC"})
    if done.returncode not in ok:
        raise RuntimeError(f"git {' '.join(args)}: {done.stderr.strip()}")
    return done.stdout


def read_rev(rev):
    """((path, text) lines that cite an issue, {path: date added on the first-parent line}, the rev's date)."""
    sha = git("rev-parse", "--verify", f"{rev}^{{commit}}").strip()
    grep = git("grep", "-I", "--full-name", "-n", "-e", "#[0-9]", sha, "--", REPORTS, FLAKE_FILES, ok=(0, 1))
    lines = []
    for row in grep.splitlines():
        path, _, text = row[len(sha) + 1:].split(":", 2)
        lines.append((path, text))
    added, day = {}, ""
    log = git("log", "--first-parent", "--diff-filter=A", "--date=format-local:%Y-%m-%d", "--format=@%cd",
              "--name-only", sha, "--", REPORTS, FLAKE_FILES)
    for row in log.splitlines():
        if row.startswith("@"):
            day = row[1:]
        elif row:
            added[row] = day  # newest first, so the oldest add is the one kept
    as_of = git("log", "-1", "--date=format-local:%Y-%m-%d", "--format=%cd", sha).strip()
    return lines, added, as_of


def check(rev, flakes, budget):
    """Run the whole check at one rev: (lines to print, over-budget issues, {issue: {change: date}})."""
    lines, added, as_of = read_rev(rev)
    changes = tally(excuses_in(lines, flakes), added)
    printed, over = report(flakes, changes, budget, as_of)
    return printed, over, changes


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rev", default="origin/main", help="commit whose evidence is read (default origin/main)")
    ap.add_argument("--budget", type=int, default=BUDGET, help=f"merged changes that may excuse one flake (default {BUDGET})")
    ap.add_argument("--registry", type=Path, default=REGISTRY, help="flake issues file (default flakes.tsv beside the skill)")
    args = ap.parse_args(argv)
    try:
        flakes = parse_registry(args.registry.read_text())
        printed, over, _ = check(args.rev, flakes, args.budget)
    except (OSError, ValueError, RuntimeError) as e:
        print(f"flake_budget: {e}", file=sys.stderr)
        return 2
    print(f"flake budget at {args.rev}: an open flake may be excused in fewer than {args.budget} merged changes")
    print("\n".join(printed))
    return 1 if over else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
