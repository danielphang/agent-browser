"""Summarise repro runs: per (size, scenario), main vs r1 HEAD vs this fix wave: far acts ok of runs, the page's status
lines after (page= dropped), far-act seconds. Reads any number of jsonl files; r1-verifier/repro.jsonl's label `branch`
is the r1 code (030ab4d9, the same abx/ as 8aca9a50), shown as `r1`; this wave's `before` is r1 HEAD 8aca9a50, also `r1`.

usage: python3 table.py <repro.jsonl> [<repro.jsonl> ...]"""
import json, sys
from collections import defaultdict

NAME = {"main": "main", "branch": "r1", "before": "r1", "fix": "fix"}
rows, order = defaultdict(list), []
for path in sys.argv[1:]:
    for line in open(path):
        r = json.loads(line)
        rows[(r["size"], r["scenario"], NAME[r["label"]])].append(r)
        if r["scenario"] not in order:
            order.append(r["scenario"])
for size in sorted({k[0] for k in rows}):
    for sc in order:
        cells = []
        for lab in ("main", "r1", "fix"):
            rs = rows.get((size, sc, lab), [])
            if not rs:
                cells.append(f"{lab}: -")
                continue
            ok = sum(r["exits"] == [0, 0, 0, 0] for r in rs)
            st = sorted({" ".join(p for p in r["state"].split() if not p.startswith(("page=", "vh="))) for r in rs})
            secs = [r["far_seconds"] for r in rs]
            cells.append(f"{lab}: {ok}/{len(rs)} ok  {'; '.join(st)[:58]:58} {min(secs):.2f}-{max(secs):.2f}s")
        if any(not c.endswith(": -") for c in cells):
            print(f"{size:9} {sc:10} | " + " | ".join(cells))
