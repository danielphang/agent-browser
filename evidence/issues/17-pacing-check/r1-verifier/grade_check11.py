"""Grade ACCEPTANCE check 11 as reworded in #17: no two consecutive acts on one domain start (ts + waited_s) closer
than pace.FLOOR_S. Acts = the paced commands (open/click/type/press/scroll/back); `wait` is listed too as a variant."""
import json, sys
from abx import pace
PACED = {"open", "click", "type", "press", "scroll", "back"}
def grade(path, acts):
    rows = [json.loads(l) for l in open(path)]
    last, bad, gaps = {}, [], []
    for r in rows:
        if r["command"] not in acts or not r["domain"]:
            continue
        s = r["ts"] + r["waited_s"]
        if r["domain"] in last:
            g = s - last[r["domain"]][0]
            gaps.append(round(g, 3))
            if g < pace.FLOOR_S:
                bad.append((last[r["domain"]][1], r["command"], r["domain"], round(g, 3)))
        last[r["domain"]] = (s, r["command"])
    waited = [r["waited_s"] for r in rows if r["command"] in acts]
    print(f"{path} acts={sorted(acts)} n_gaps={len(gaps)} min_gap={min(gaps) if gaps else None} "
          f"waited_s>0 count={sum(w > 0 for w in waited)}/{len(waited)} violations={bad} -> {'FAIL' if bad else 'PASS'}")
for p in sys.argv[1:]:
    grade(p, PACED)
    grade(p, PACED | {"wait"})
