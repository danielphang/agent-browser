"""Unblind the round-5 judge files. Usage: score.py JUDGE_DIR KEY_DIR OUT_JSON
Reads JUDGE_DIR/judge-<model>-<packet>.json. Per version: gate fails, mean D3 and mean D7 over the judgments that
exist (4 tasks x 2 judges for most versions; 4 tasks x 2 judges x every packet for the two anchors)."""
import json, sys, os, re, statistics as st
J, K, OUT = sys.argv[1:4]; key = json.load(open(f"{K}/key.json")); rows = []
for f in sorted(os.listdir(J)):
    m = re.match(r"judge-(\w+)-(\d+)\.json$", f)
    if not m: continue
    j = json.load(open(f"{J}/{f}")); pk = f"packet-{m.group(2)}"
    for pid, labs in j["tasks"].items():
        assert set(labs) >= set(key[pk][pid]), (f, pid, sorted(labs), sorted(key[pk][pid]))
        for lab, ver in key[pk][pid].items():
            s = labs[lab]
            rows.append({"judge": m.group(1), "packet": pk, "task": pid, "label": lab, "version": ver, "gate": s["gate"].lower().startswith("pass"),
                         "gate_reason": s.get("gate_reason", ""), "D3": s["D3"], "D7": s["D7"], "note": s.get("note", "")})
res = {}
for ver in sorted({r["version"] for r in rows}):
    r = [x for x in rows if x["version"] == ver]; judges = sorted({x["judge"] for x in r})
    res[ver] = {"n": len(r), "gate_fails": sum(not x["gate"] for x in r), "D3": round(st.mean(x["D3"] for x in r), 2), "D7": round(st.mean(x["D7"] for x in r), 2),
                "per_judge": {jn: {"n": sum(x["judge"] == jn for x in r), "gate_fails": sum(not x["gate"] for x in r if x["judge"] == jn),
                                   "D3": round(st.mean(x["D3"] for x in r if x["judge"] == jn), 2), "D7": round(st.mean(x["D7"] for x in r if x["judge"] == jn), 2)} for jn in judges},
                "per_packet": {pk: {"gate_fails": sum(not x["gate"] for x in r if x["packet"] == pk), "D3": round(st.mean(x["D3"] for x in r if x["packet"] == pk), 2),
                                    "D7": round(st.mean(x["D7"] for x in r if x["packet"] == pk), 2)} for pk in sorted({x["packet"] for x in r})},
                "fails": [f'{x["judge"]} {x["packet"]} {x["task"]}: {x["gate_reason"]}' for x in r if not x["gate"]]}
json.dump({"versions": res, "rows": rows}, open(OUT, "w"), indent=1)
for ver, v in res.items():
    print(f'{ver:22} gate fails {v["gate_fails"]}/{v["n"]}  D3 {v["D3"]:.2f}  D7 {v["D7"]:.2f}  ' + "  ".join(f'{jn}: {d["gate_fails"]}/{d["n"]} {d["D3"]:.2f} {d["D7"]:.2f}' for jn, d in v["per_judge"].items()))
