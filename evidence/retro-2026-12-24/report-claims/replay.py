#!/usr/bin/env python3
"""Replay `report.py --check` against this repo's history.

Usage (from the repo root): python3 evidence/retro-2026-12-24/report-claims/replay.py

Step 1 runs the check on every evidence/issues/ folder at origin/main and writes main-flags.txt.
Step 2 takes each finding in findings.json (file order), finds the pull-request commit that added
the finding's round folder, and runs the check on the issue's evidence folder at that commit's
parent: the state the round's agent read. It writes results.md.

Inputs beside this script: findings.json (the review's stale-report findings), prs.json (each
issue branch's pull request and head commit), labels.tsv (what each finding is about and a note,
written by hand after reading the claim) and main-read.tsv (a hand reading of each folder step 1
flags). Changes no branch or ref: it runs one `git fetch` (network) and reads commits. Standard library only.
"""
import io
import json
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHECK = ROOT / "dev-skills/devel-workflow/scripts/report.py"
MECHANICAL = {"rounds", "count", "missing"}


def kind_of(line):
    """Name the kind of problem one line of the check's output reports."""
    return "missing" if line == "no REPORT.md" else "rounds" if "never names round folder" in line else "count"


def git(*args, text=True):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=text)


def unpack(commit, path, into):
    """Extract `path` at `commit` under `into`; False when the commit has no such path."""
    archive = git("archive", commit, path, text=False)
    if archive.returncode:
        return False
    tarfile.open(fileobj=io.BytesIO(archive.stdout)).extractall(into, filter="data")
    return True


def check(folder):
    return subprocess.run([sys.executable, str(CHECK), "--check", str(folder)], capture_output=True, text=True).stdout.splitlines()


def state_before(finding, prs):
    """Return (pr, commit) for the newest state without the finding's round folder, or (None, why)."""
    number = finding["issue"].split("-")[0]
    mine = [p for p in prs if re.match(rf"issue/{number}(-|$)", p["branch"])]
    if not mine:
        return None, "no pull request from an issue/ branch for this issue"
    verdict = f"evidence/issues/{finding['issue']}/{finding['folder']}/verdict.json"
    for pr in mine:
        added = git("log", "--diff-filter=A", "--format=%H", pr["head"], "--", verdict).stdout.split()
        if added:
            return pr["pr"], git("rev-parse", added[-1] + "^").stdout.strip()
    return None, f"no commit in pull request {', '.join(str(p['pr']) for p in mine)} adds {finding['folder']}/verdict.json"


def main():
    prs = json.loads((HERE / "prs.json").read_text())
    findings = json.loads((HERE / "findings.json").read_text())
    labels = {int(n): (about, note) for n, about, note in
              (line.split("\t") for line in (HERE / "labels.tsv").read_text().splitlines()[1:])}
    fetch = git("fetch", "-q", "origin", "main", *[f"pull/{p['pr']}/head" for p in prs])
    if fetch.returncode:
        sys.exit(fetch.stderr)
    main_sha = git("rev-parse", "origin/main").stdout.strip()

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        unpack("origin/main", "evidence/issues", tmp / "main")
        folders = sorted(p for p in (tmp / "main/evidence/issues").iterdir() if p.is_dir())
        flagged = {f.name: lines for f in folders if (lines := check(f))}
        out = [f"report.py --check on every evidence/issues/ folder at origin/main {main_sha[:8]}",
               f"flagged {len(flagged)} of {len(folders)} folders", ""]
        read = dict(line.split("\t") for line in (HERE / "main-read.tsv").read_text().splitlines()[1:])
        for name, lines in flagged.items():
            out += lines + [f"  read by hand: {read.get(name, 'not read')}", ""]
        (HERE / "main-flags.txt").write_text("\n".join(out) + "\n")
        print("\n".join(out[:2]))

        rows = []
        for f in findings:
            about, note = labels[f["n"]]
            pr, commit = state_before(f, prs)
            if pr is None:
                rows.append((f, about, "-", "-", "not reconstructed", commit))
                continue
            into = tmp / commit
            if not into.exists() and not unpack(commit, f"evidence/issues/{f['issue']}", into):
                rows.append((f, about, pr, commit[:8], "not reconstructed", "the commit has no evidence folder for the issue"))
                continue
            lines = [line.split(": ", 1)[1] for line in check(into / "evidence/issues" / f["issue"])]
            hit = set(about.split(",")) & set(map(kind_of, lines))
            if not MECHANICAL & set(about.split(",")):
                outcome = "flagged, unrelated" if lines else "silent"
            else:
                outcome = "caught: " + ", ".join(sorted(hit)) if hit else "missed"
            rows.append((f, about, pr, commit[:8], outcome, "; ".join(lines + [note] * bool(note))))

    def tally(name, wanted, kind=None):
        """One summary row: findings whose label passes `wanted`, split by outcome."""
        mine = [outcome for _, about, _, _, outcome, _ in rows if wanted(set(about.split(",")))]
        caught = sum(o.startswith("caught") and (kind is None or kind in o) for o in mine)
        missed = sum(o.startswith(("caught", "missed")) for o in mine) - caught
        rest = [mine.count(o) for o in ("flagged, unrelated", "silent", "not reconstructed")]
        return f"| {name} | {len(mine)} | {caught} | {missed} | " + " | ".join(map(str, rest)) + " |"

    md = ["# Replay of `report.py --check` on past stale-report findings", "",
          f"Written by `replay.py`. It ran `{CHECK.relative_to(ROOT)} --check` from the working tree.", "",
          "Each row of the second table is one finding from `findings.json`, in file order. The check ran on the issue's",
          "evidence folder at the parent of the pull-request commit that added the finding's round folder.", "",
          "\"about\" comes from `labels.tsv`: `rounds` (REPORT.md predates a round), `count` (REPORT.md states a stale test",
          "count), `missing` (no REPORT.md), `other` (REPORT.md text that needs a reader) and `pr-only` (the PR body or",
          "another file). A finding is caught when the check prints a line of the kind the finding is about. A finding",
          "about both `rounds` and `count` is in both of those rows.", "",
          "| about | findings | caught | missed | flagged, unrelated | silent | not reconstructed |", "|---|---|---|---|---|---|---|"]
    md += [tally(kind, lambda about, kind=kind: kind in about, kind) for kind in ("rounds", "count", "missing")]
    md += [tally("rounds, count or missing", lambda about: about & MECHANICAL),
           tally("other or pr-only", lambda about: not about & MECHANICAL),
           tally("all", lambda about: True)]
    groups = range(6)
    table = len(md)
    md += ["", "| n | issue | round folder | finding | about | pull request | commit | outcome | check output and note |",
           "|---|---|---|---|---|---|---|---|---|"]
    for f, about, pr, commit, outcome, said in rows:
        md.append(f"| {f['n']} | {f['issue']} | {f['folder']} | {f['id']} | {about} | {pr} | {commit} | {outcome} | {said.replace('|', '/')} |")
    (HERE / "results.md").write_text("\n".join(md) + "\n")
    print("\n".join(md[table - len(groups) - 2:table]))


if __name__ == "__main__":
    main()
