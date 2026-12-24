#!/usr/bin/env python3
"""Replay dev-skills/devel-workflow/scripts/flake_budget.py over main's history.

Usage: replay.py [--rev origin/main] [--budget 3] [--prs prs.json]

Walks the first-parent commits of --rev from oldest to newest and runs the check at each one. A flake counts as
fixed from the commit of the fixing PR named in flakes.tsv, found by the "(#N)" that ends the commit subject.
Prints, per flake issue, the commit at which the check would first have exited 1, the merges that excused the
flake after that commit, and the fix. --prs takes `gh pr list --state all --json number,body,mergedAt` output
and adds a comparison with the PR bodies that cite each flake.

Reads git only. Starts no browser and uses no network.
"""
import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "dev-skills" / "devel-workflow" / "scripts" / "flake_budget.py"
spec = importlib.util.spec_from_file_location("flake_budget", SCRIPT)
fb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fb)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--rev", default="origin/main")
    ap.add_argument("--budget", type=int, default=fb.BUDGET)
    ap.add_argument("--prs", type=Path)
    args = ap.parse_args(argv)
    flakes = fb.parse_registry(fb.REGISTRY.read_text())

    commits = []  # oldest first: (sha, date, subject, PR number or None)
    log = fb.git("log", "--first-parent", "--reverse", "--date=format-local:%Y-%m-%d", "--format=%H%x09%cd%x09%s", args.rev)
    for row in log.splitlines():
        sha, day, subject = row.split("\t", 2)
        pr = re.search(r"\(#(\d+)\)$", subject)
        commits.append((sha, day, subject, int(pr.group(1)) if pr else None))
    index_of_pr = {pr: i for i, (_, _, _, pr) in enumerate(commits) if pr}
    fix_at = {issue: index_of_pr[fixed_by] for issue, (fixed_by, _) in flakes.items() if fixed_by is not None}

    events = {issue: [] for issue in flakes}  # issue -> [(commit index, change folder)] in merge order
    first_fail = {}                           # issue -> commit index of the first exit 1 that names it
    red_commits = 0
    date_mismatches = 0
    for i, (sha, day, _, _) in enumerate(commits):
        as_of = {issue: (fixed_by if issue in fix_at and fix_at[issue] <= i else None, check)
                 for issue, (fixed_by, check) in flakes.items()}
        _, over, changes = fb.check(sha, as_of, args.budget)
        red_commits += bool(over)
        for issue in over:
            first_fail.setdefault(issue, i)
        for issue, by_change in changes.items():
            seen = {change for _, change in events[issue]}
            for change in sorted(set(by_change) - seen, key=lambda c: int(c.split("-")[0])):
                events[issue].append((i, change))
                date_mismatches += by_change[change] != day

    def name(i):
        sha, day, _, pr = commits[i]
        return f"{day} {sha[:8]} (PR #{pr})"

    print(f"Flake budget replay over {len(commits)} first-parent commits of {args.rev} "
          f"({commits[0][1]} to {commits[-1][1]}, head {commits[-1][0][:8]}), budget {args.budget}")
    print(f"Check exits 1 at {red_commits} of {len(commits)} commits. "
          f"Excuse dates that differ between the check and the replay: {date_mismatches}.")
    print()
    print("| flake issue | check | merges that excused it while open | first excuse | check first fails at | "
          "excuses after that commit | fixed | excuses merged after the fix |")
    print("|---|---|---|---|---|---|---|---|")
    prevented, quiet, excusing, stopped_merges = 0, [], set(), set()
    for issue in sorted(flakes):
        fixed_by, check = flakes[issue]
        fix = fix_at.get(issue)
        while_open = [(i, c) for i, c in events[issue] if fix is None or i < fix]
        late = [(i, c) for i, c in events[issue] if fix is not None and i >= fix]
        excusing |= {i for i, _ in while_open}
        fail = first_fail.get(issue)
        further = [(i, c) for i, c in while_open if fail is not None and i > fail]
        prevented += len(further)
        stopped_merges |= {i for i, _ in further}
        if fail is None:
            quiet.append(issue)
        print(f"| #{issue} | {check} | {len(while_open)} | {commits[while_open[0][0]][1] if while_open else '-'} | "
              f"{name(fail) if fail is not None else 'never'} | {len(further) if fail is not None else '-'} | "
              f"{name(fix) if fix is not None else 'still open'} | {len(late)} |")
    print()
    print(f"Excuses the budget would have stopped (merged after the check first failed, flake still open): {prevented}")
    print(f"Merged changes that excused at least one flake while it was open: {len(excusing)}; "
          f"{len(stopped_merges)} of them merged after the check first failed for a flake they excused")
    print(f"Flakes that never reached the budget: {len(quiet)} of {len(flakes)} "
          f"({', '.join('#%d' % i for i in quiet) or 'none'})")

    print()
    print("Other budgets, same history (excuses stopped / flakes that never reach the budget):")
    for budget in (1, 2, 3, 5, 8):
        stopped = silent = 0
        for issue in flakes:
            fix = fix_at.get(issue)
            # The check fails at the commit that brings the count to the budget, so every later excuse is stopped.
            order = [i for i, _ in events[issue] if fix is None or i < fix]
            if len(order) >= budget:
                stopped += sum(1 for i in order if i > order[budget - 1])
            else:
                silent += 1
        print(f"  budget {budget}: {stopped} / {silent}")

    print()
    print("Merges that excused each flake while it was open, in merge order (* = after the check first failed):")
    for issue in sorted(flakes):
        fix, fail = fix_at.get(issue), first_fail.get(issue)
        row = [f"{'*' if fail is not None and i > fail else ''}#{commits[i][3]} {commits[i][1][5:]} {c.split('-')[0]}"
               for i, c in events[issue] if fix is None or i < fix]
        print(f"  #{issue}: " + ("; ".join(row) or "none") + "   [PR, month-day, evidence/issues folder number]")

    if args.prs:
        merged = [p for p in json.loads(args.prs.read_text()) if p.get("mergedAt")]
        print()
        print(f"Against PR bodies ({args.prs.name}, {len(merged)} merged PRs). A body cites a flake when it has "
              "the word flake or flaky and the issue number.")
        print("| flake issue | PR bodies that cite it | evidence folders that excuse it (any date) | PRs in both | "
              "only in the PR body | only in the evidence |")
        print("|---|---|---|---|---|---|")
        cited_any = set()
        for issue in sorted(flakes):
            bodies = {p["number"] for p in merged
                      if re.search("flak", p["body"], re.I) and re.search(rf"#{issue}\b", p["body"])}
            cited_any |= bodies
            mine = {commits[i][3] for i, _ in events[issue]}
            print(f"| #{issue} | {len(bodies)} | {len(mine)} | {len(bodies & mine)} | "
                  f"{' '.join('#%d' % n for n in sorted(bodies - mine)) or '-'} | {len(mine - bodies)} |")
        print(f"Merged PRs whose body cites at least one of these flakes: {len(cited_any)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
