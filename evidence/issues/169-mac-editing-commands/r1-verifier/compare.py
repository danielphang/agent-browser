"""Pair regress-main.jsonl and regress-branch.jsonl by (scenario, key); print same/changed with what the page saw."""
import json, pathlib, re, sys
d = pathlib.Path(__file__).parent
rows = {t: {(r["scenario"], r.get("key")): r for r in map(json.loads, (d / f"regress-{t}.jsonl").read_text().splitlines())}
        for t in ("main", "branch")}

def seen(r):
    if "steps" in r:
        return [[re.sub(r":\d{4}/", ":PORT/", s[0]), s[1]] for s in r["steps"]]  # main ran on web port 8779, branch on 8780
    if r["scenario"] == "type --clear":
        return {"type": r["type"], "out": r["type_out"], "in": r["after"]["in"]}
    a, b = r["after"] or {}, r["before"] or {}
    return {"exit": r["press"], "out": r["press_out"], "y": f"{b.get('y')}->{a.get('y')}", "ta": a.get("ta"),
            "in": a.get("in"), "ce": a.get("ce"), "keypress": a.get("kp"), "chord": a.get("chord")}

same = changed = 0
for k in rows["main"]:
    m, b = seen(rows["main"][k]), seen(rows["branch"].get(k, {"scenario": "missing", "press": None, "press_out": None,
                                                                   "after": None, "before": None}))
    if m == b:
        same += 1
        print(f"same     {k[0]:28} {k[1]}  {json.dumps(m)[:160]}")
    else:
        changed += 1
        print(f"CHANGED  {k[0]:28} {k[1]}\n   main:   {json.dumps(m)}\n   branch: {json.dumps(b)}")
print(f"\n{same} same, {changed} changed, {len(rows['main'])} main rows, {len(rows['branch'])} branch rows")
