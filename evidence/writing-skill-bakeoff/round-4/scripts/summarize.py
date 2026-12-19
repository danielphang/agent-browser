"""Per-arm table from score.py's output: mean per judge, mean of both, held-out passages, gate fails, D7, best picks.
Usage: summarize.py SCORES_JSON [HELD_OUT_IDS comma-separated]"""
import json, sys, statistics as st
d = json.load(open(sys.argv[1])); held = set(sys.argv[2].split(",")) if len(sys.argv) > 2 and sys.argv[2] else set()
out = {}
for arm, rows in d["rows"].items():
    js = sorted({r["judge"] for r in rows})
    def m(f): return round(st.mean(r["total"] for r in rows if f(r)), 1)
    o = {"both": m(lambda r: True), **{j.replace("judge-", "").replace(".json", ""): m(lambda r, j=j: r["judge"] == j) for j in js}}
    if held:
        o["held_both"] = m(lambda r: r["pid"] in held)
        for j in js: o["held_" + j.replace("judge-", "").replace(".json", "")] = m(lambda r, j=j: r["pid"] in held and r["judge"] == j)
    o["gate_fails"] = f'{sum(not r["gate"] for r in rows)}/{len(rows)}'
    o["D7"] = round(st.mean(r["D7"] for r in rows), 2); o["best"] = sum(r["best"] for r in rows)
    o["fails"] = [f'{r["judge"]}:{r["pid"]}: {r["reason"]}' for r in rows if not r["gate"]]
    out[arm] = o
for arm, o in sorted(out.items(), key=lambda kv: -kv[1]["both"]):
    print(arm, {k: v for k, v in o.items() if k != "fails"})
    for f in o["fails"]: print("   FAIL", f)
json.dump(out, open(sys.argv[1].replace("scores.json", "summary.json"), "w"), indent=1)
