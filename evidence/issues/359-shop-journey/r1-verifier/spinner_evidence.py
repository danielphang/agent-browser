"""r1 verifier: from a t_abx.py --out folder, print what the `type 150` into Maximum price did on each shop/index.html
load: the type's click (5th click of the load; dx/dy = offset from the field's centre as a fraction of its size), the
input events with no inputType before the first typed key (a spin-button step fires one), every change value, and
the key events of the type command."""
import gzip, json, sys
best = {}
for ln in gzip.open(sys.argv[1], "rt"):
    try:
        r = json.loads(ln)
    except ValueError:
        continue
    if r.get("page") == "/shop/index.html" and "pid" in r and (r["pid"] not in best or r["wall"] >= best[r["pid"]]["wall"]):
        best[r["pid"]] = r
for r in sorted(best.values(), key=lambda r: r["wall"]):
    x = r["x"]
    c = x["clicks"][4]
    print(f"load {r.get('tag')}: type's click el={c['el']} dx={c['dx']} dy={c['dy']} wall={c['wall']}")
    for e in x["inputEv"]:
        if e["wall"] >= c["wall"] - 50 and e["el"] == "facets":
            print(f"   {e['ty']:<11} inputType={e.get('it')!s:<11} data={e.get('data')!r:<5} wall={e['wall']}")
    for k in x["keys"]:
        if k["wall"] >= c["wall"] - 50 and k["el"] == "facets":
            print(f"   key {k['ty']} {k['key']:<10} wall={k['wall']}")
    print("   change values:", [(ch["el"], ch["value"], ch["wall"]) for ch in x["changes"] if ch["ty"] == "change"])
