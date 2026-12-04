"""r2-verifier: per-click stats, with the approach cut (branch 5c35f2a) and on the whole path (as d48e5e7 judged it)."""
import json, sys, math
sys.path.insert(0, "stealth-check")
import movestats
def whole(pts):
    saved = movestats.approach
    movestats.approach = lambda p: p
    try: return movestats.path_stats(pts)
    finally: movestats.approach = saved
for f in sys.argv[1:]:
    print("==", f)
    seen = set()
    for line in open(f):
        l = json.loads(line)
        for c in (l.get("x") or {}).get("clicks") or []:
            k = (l.get("pid"), c["el"], c.get("t"))
            if k in seen: continue
            seen.add(k)
            p = c.get("path") or []
            if not p: continue
            gaps = [round(b[0]-a[0],1) for a, b in zip(p, p[1:])]
            a = movestats.path_stats(p); w = whole(p)
            print(l.get("tag"), l.get("page"), c["el"], "n_all", len(p), "max_gap", max(gaps) if gaps else None,
                  "| approach n", a["n"], "chord %.0f bow %.4f cv %.2f" % (a["chord"], a["bow"], a["step_cv"]), movestats.path_problems(a),
                  "| whole chord %.0f bow %.4f" % (w["chord"], w["bow"]), movestats.path_problems(w))
