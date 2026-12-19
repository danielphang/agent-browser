"""Compare the proof rows of proof-branch.txt and proof-main.txt (same reproduction, branch abx vs main's abx)."""
import json, sys
def rows(p):
    out = {"journey": [], "nosave": [], "knob": []}
    for ln in open(p):
        if ln.startswith(("OK ", "MISS ")):
            r = json.loads(ln.split(" ", 1)[1].strip()); ok = ln.startswith("OK")
            kind = "knob" if "on_knob" in r else "journey" if "load" in r else "nosave"
            out[kind].append((ok, r))
    return out
b, m = rows(sys.argv[1]), rows(sys.argv[2])
for k in ("journey", "nosave", "knob"):
    for name, d in (("branch", b), ("main", m)):
        rs = d[k]; oks = sum(o for o, _ in rs)
        extra = ""
        if k == "journey":
            ws = [r["wait_s"] for _, r in rs]; gs = [r["saved_gone_s_after_save_returned"] for _, r in rs]
            cs = [r["click_save_s"] for _, r in rs]
            extra = f" wait_s {min(ws)}-{max(ws)}; click Save {min(cs)}-{max(cs)} s; Saved gone {min(gs)}-{max(gs)} s after click Save returned"
        if k == "knob":
            extra = f" on_knob {sum(r['on_knob'] for _, r in rs)}"
        print(f"{k:8} {name:6} {oks} of {len(rs)} meet the Done-when{extra}")
worse = [k for k in b if sum(o for o, _ in m[k]) > sum(o for o, _ in b[k])]
print("main does better than the branch on:", worse or "nothing")
