"""Same CLI reproductions, r1 run (branch 168ef68, main b095b8b) vs this r2 run (branch b136403, same main): per tree,
which (scenario, key) rows saw something different. r1's 4 timed-out rows are taken from r1's rerun-*.jsonl."""
import json, pathlib, re, sys
d = pathlib.Path(__file__).parent
sys.path.insert(0, str(d))
def load(p):
    return {(r["scenario"], r.get("key")): r for r in map(json.loads, p.read_text().splitlines())}
def seen(r):
    if "steps" in r:
        return [[re.sub(r":\d{4}/", ":PORT/", s[0]), s[1]] for s in r["steps"]]
    if r["scenario"] == "type --clear":
        return {"type": r["type"], "out": r["type_out"], "in": r["after"]["in"]}
    a, b = r["after"] or {}, r["before"] or {}
    return {"exit": r["press"], "out": r["press_out"], "y": f"{b.get('y')}->{a.get('y')}", "ta": a.get("ta"),
            "in": a.get("in"), "ce": a.get("ce"), "keypress": a.get("kp"), "chord": a.get("chord")}
for t in ("main", "branch"):
    r1 = load(d.parent / "r1-verifier" / f"regress-{t}.jsonl")
    r1.update(load(d.parent / "r1-verifier" / f"rerun-{t}.jsonl"))
    r2 = load(d / f"regress-{t}.jsonl")
    diff = [k for k in r2 if seen(r2[k]) != seen(r1.get(k, r2[k] | {"press": "missing"}))]
    print(f"{t}: {len(r2)} rows, {len(r2) - len(diff)} identical to r1, {len(diff)} differ")
    for k in diff:
        print(f"   {k}\n      r1: {json.dumps(seen(r1[k]))}\n      r2: {json.dumps(seen(r2[k]))}")
