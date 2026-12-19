"""Every document/<html> mouseleave and mouseout to no element the probe logged on any page during a t_abx run
(the last row per page load holds the full log). Usage: python3 leaves_all.py integration/probe-abx.jsonl"""
import json
import sys

last = {}
for ln in open(sys.argv[1]):
    if not ln.strip().startswith("{"):
        continue
    r = json.loads(ln)
    if "x" in r and "leaves" in (r["x"] or {}):
        last[(r.get("tag"), r.get("pid"), r.get("url", r.get("href")))] = r
print(f"page loads with a leaves log: {len(last)}")
tot = 0
for k, r in last.items():
    lv = r["x"]["leaves"]
    tot += len(lv)
    if lv:
        print(f"  {k}: {len(lv)} {[(e['ty'], e['x'], e['y']) for e in lv[:6]]}")
print(f"total leave events across the run: {tot}")
