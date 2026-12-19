"""Unblind judge JSONs and compute rubric-weighted totals. Usage: python3 score.py ROUND_DIR KEY_DIR judge-a.json judge-b.json"""
import json, sys, statistics as st
B, K, files = sys.argv[1], sys.argv[2], sys.argv[3:]
W = {"D1": 15, "D2": 15, "D3": 15, "D4": 15, "D5": 10, "D6": 10, "D7": 20}
key = json.load(open(f"{K}/key.json"))
rows = {}  # arm -> list of (judge, pid, total, gate, dims)
for f in files:
    j = json.load(open(f))
    for pid, labs in j["passages"].items():
        for lab, s in labs.items():
            if lab not in key[pid]: continue
            arm = key[pid][lab]; gate = s["gate"].lower().startswith("pass")
            tot = sum(s[d] * w for d, w in W.items()) / 5 if gate else 0
            rows.setdefault(arm, []).append({"judge": f.split("/")[-1], "pid": pid, "total": round(tot, 1), "gate": gate,
                                             **{d: s[d] for d in W}, "reason": s.get("gate_reason", ""), "best": j["passages"][pid].get("best") == lab if isinstance(j["passages"][pid], dict) else False})
res = {}
for arm, r in rows.items():
    res[arm] = {"mean_total": round(st.mean(x["total"] for x in r), 1),
                "gate_fails": sum(not x["gate"] for x in r), "n": len(r),
                **{d: round(st.mean(x[d] for x in r), 2) for d in W},
                "per_judge": {jf: round(st.mean(x["total"] for x in r if x["judge"] == jf), 1) for jf in {x["judge"] for x in r}},
                "fail_reasons": [f'{x["judge"]}:{x["pid"]}: {x["reason"]}' for x in r if not x["gate"]]}
for arm, v in sorted(res.items(), key=lambda kv: -kv[1]["mean_total"]):
    print(f'{arm:15} mean {v["mean_total"]:5}  gate fails {v["gate_fails"]}/{v["n"]}  per judge {v["per_judge"]}  ' + " ".join(f'{d}={v[d]}' for d in W))
json.dump({"arms": res, "rows": rows}, open(f"{K}/scores.json", "w"), indent=1)
