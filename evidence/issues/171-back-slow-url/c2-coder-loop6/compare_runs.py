"""Run-for-run comparison of main.jsonl and branch.jsonl in a folder (repro_r3.py or repro_c2.py rows): scenario, run,
whether the url= lines and exits match, both times and the branch's extra seconds.
Usage: python3 compare_runs.py <folder>"""
import json
import pathlib
import sys

d = pathlib.Path(sys.argv[1])
main, branch = ([json.loads(ln) for ln in (d / f"{t}.jsonl").read_text().splitlines()] for t in ("main", "branch"))
url = "back_url_line"
for m, b in zip(main, branch, strict=True):
    assert (m["scenario"], m["run"]) == (b["scenario"], b["run"])
    print(f"{m['scenario'][:60]:60} run {m['run']}: url= {'same' if m[url] == b[url] else 'DIFF'}, exits "
          f"{'same' if m['exits'] == b['exits'] else 'DIFF'} {m['exits']}, main {m['back_secs']} s, "
          f"branch {b['back_secs']} s, extra {b['back_secs'] - m['back_secs']:+.2f} s")
