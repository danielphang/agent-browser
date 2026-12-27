"""Beyond ../c2-coder-loop6/compare_runs.py: per run of main.jsonl and branch.jsonl in a folder, whether the back's
stdout, stderr and where the tab is right after back match, and which lines only the branch prints.
Usage: python3 compare_more.py <folder>"""
import json
import pathlib
import sys

d = pathlib.Path(sys.argv[1])
main, branch = ([json.loads(ln) for ln in (d / f"{t}.jsonl").read_text().splitlines()] for t in ("main", "branch"))
for m, b in zip(main, branch, strict=True):
    assert (m["scenario"], m["run"]) == (b["scenario"], b["run"])
    only = [ln for ln in b["back_stdout"].splitlines() if ln not in m["back_stdout"].splitlines()]
    print(f"{m['scenario'][:1]} run {m['run']}: stdout {'same' if m['back_stdout'] == b['back_stdout'] else 'DIFF'}, "
          f"stderr {'same' if m['back_stderr'] == b['back_stderr'] else 'DIFF'}, tab_on_want main {m['tab_on_want']} "
          f"branch {b['tab_on_want']}, branch-only lines {only}")
print("runs where the branch prints a 'back:' line:",
      sum(any(ln.startswith("back:") for ln in b["back_stdout"].splitlines()) for b in branch), "of", len(branch))
