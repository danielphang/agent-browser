#!/usr/bin/env python3
"""Build the mechanical part of an issue's REPORT.md from its verdict.json files.

Usage: report.py <evidence/issues/N-slug>           (prints Markdown; redirect it into REPORT.md)
       report.py --check <evidence/issues/N-slug>   (compares REPORT.md with the folder)

Prints one section per verdict (round/role order): its gate (via gate.py), a
`| check | result | evidence file |` table and its open findings. The gatekeeper adds
the prose (what changed, decisions, deferred items) above it. Standard library only.

--check prints one line per problem and exits 1 when REPORT.md is missing, when it never names a
round folder (a folder holding a verdict.json), or when it states a unit count ("N passed") or an
integration count ("N PASS") and leaves out the highest count of that kind in the folder's raw
*.txt files. Each suite only gains tests during an issue, so the highest count is the latest full run.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

GATE = Path(__file__).with_name("gate.py")


def section(verdict_path, root):
    v = json.loads(verdict_path.read_text())
    gate = subprocess.run([sys.executable, str(GATE), str(verdict_path)], capture_output=True, text=True).stdout.strip()
    folder = verdict_path.parent.relative_to(root)
    lines = [f"### {folder} — {v.get('role', '?')} round {v.get('round', '?')}", "", f"gate: `{gate}`", "",
             "| check | result | evidence file |", "|---|---|---|"]
    lines += [f"| {c['name']} | {c['result']} | `{folder}/{c['evidence']}` |" if c["result"] != "not-exercised"
              else f"| {c['name']} | not-exercised | {c['evidence']} |" for c in v.get("checks", [])]
    open_findings = [f for f in v.get("findings", []) if f.get("severity") != "nit"]
    if open_findings:
        lines += ["", "Findings:"] + [f"- **{f['id']}** ({f['severity']}) {f['claim']} — {f.get('evidence', '')}"
                                      for f in open_findings]
    return "\n".join(lines)


COUNTS = [("unit", "passed", re.compile(r"(\d+) passed\b[^\n]* in [\d.]+ ?s")),
          ("integration", "PASS", re.compile(r"SUMMARY: (\d+) PASS, \d+ FAIL"))]


def check(root):
    """Return one line per place where REPORT.md is behind the evidence folder."""
    if not (root / "REPORT.md").exists():
        return [f"{root.name}: no REPORT.md"]
    text = (root / "REPORT.md").read_text(errors="replace")
    problems = [f"{root.name}: REPORT.md never names round folder {v.parent.name}/"
                for v in sorted(root.glob("*/verdict.json"))
                if not re.search(rf"(?<![\w-]){re.escape(v.parent.name)}(?![\w-])", text)]
    raw = [(p, p.read_text(errors="replace")) for p in sorted(root.rglob("*.txt"))]
    for kind, word, summary in COUNTS:
        stated = re.findall(rf"\b(\d[\d,]*) {word}\b", text)
        runs = [(int(n), p) for p, out in raw for n in summary.findall(out)]
        if not stated or not runs:
            continue
        top, path = max(runs, key=lambda r: r[0])
        if not re.search(rf"(?<![\d,.])({top}|{top:,})(?![\d,])", text):
            problems.append(f"{root.name}: REPORT.md states {', '.join(dict.fromkeys(stated))} {word} but never {top}, "
                            f"the highest {kind} count in the folder ({path.relative_to(root)})")
    return problems


def main(argv):
    if len(argv) == 3 and argv[1] == "--check":
        problems = check(Path(argv[2]))
        print("\n".join(problems), end="\n" if problems else "")
        return 1 if problems else 0
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    root = Path(argv[1])
    verdicts = sorted(root.glob("*/verdict.json"), key=lambda p: p.stat().st_mtime)
    if not verdicts:
        print(f"no verdict.json under {root}", file=sys.stderr)
        return 1
    print("\n\n".join(section(p, root) for p in verdicts))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
