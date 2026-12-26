"""Summarise timing jsonl files: per label, n, far acts ok, median/mean/min/max/sd of the far click's wall seconds.
usage: python3 timing_table.py <timing.jsonl> [...]"""
import json, statistics as st, sys
for path in sys.argv[1:]:
    rows = {}
    for line in open(path):
        r = json.loads(line)
        rows.setdefault(r["label"], []).append(r)
    print(f"== {path}")
    for lab, rs in rows.items():
        s = sorted(r["far_seconds"] for r in rs)
        ok = sum(r["exits"] == [0, 0, 0, 0] and r["far_line1"] == "ok" for r in rs)
        sd = st.stdev(s) if len(s) > 1 else 0
        print(f"{lab:5} n={len(s)} ok={ok} median={st.median(s):.2f}s mean={st.mean(s):.2f}s min={s[0]} max={s[-1]} sd={sd:.2f}  {s}")
