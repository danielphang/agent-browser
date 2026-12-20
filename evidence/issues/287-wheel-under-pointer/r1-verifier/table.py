"""Summarise repro.jsonl: per (size, scenario), main vs branch: far acts ok of runs, the status lines, far-act seconds."""
import json, sys
from collections import defaultdict
rows = defaultdict(list)
for line in open(sys.argv[1]):
    r = json.loads(line)
    rows[(r["size"], r["scenario"], r["label"])].append(r)
keys = sorted({(s, sc) for s, sc, _ in rows}, key=lambda k: (k[0], list(dict.fromkeys(x[1] for x in rows)).index(k[1])))
print("size      scenario    | main: ok/runs  states                         secs        | branch: ok/runs  states                         secs")
for size, sc in keys:
    out = [f"{size:9} {sc:11}"]
    for lab in ("main", "branch"):
        rs = rows.get((size, sc, lab), [])
        ok = sum(r["exits"] == [0, 0, 0, 0] for r in rs)
        st = sorted({" ".join(p for p in r["state"].split() if not p.startswith("page=")) for r in rs})
        secs = [r["far_seconds"] for r in rs]
        out.append(f"{lab}: {ok}/{len(rs)}  {'; '.join(st)[:60]:60} {min(secs) if secs else '-'}-{max(secs) if secs else '-'}")
    print(" | ".join(out))
