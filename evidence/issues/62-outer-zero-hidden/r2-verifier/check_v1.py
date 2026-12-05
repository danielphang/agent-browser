"""#62 r2-verifier: independent check of the rf1-coder A12 (b) claims. Per zero document: vis on the zero row,
t of the zero row, ms to the next non-zero row, and the screen-state.txt nearest the log (path printed, so the
locked/unlocked attribution can be read by hand)."""
import json, glob, collections, os
files = sorted(glob.glob("evidence/**/probe-abx.jsonl", recursive=True))
rec = []; vis = collections.Counter(); late_zero_visible = 0
def screen(f):
    d = os.path.dirname(f)
    while d.startswith("evidence"):
        p = os.path.join(d, "screen-state.txt")
        if os.path.exists(p): return p, open(p).read().strip().replace("\n", " ")
        d = os.path.dirname(d)
    return None, None
for f in files:
    rows = []
    for l in open(f):
        try: rows.append(json.loads(l))
        except ValueError: pass
    rows = [r for r in rows if "outer" in r and "pid" in r]
    by = collections.defaultdict(list)
    for r in rows: by[r["pid"]].append(r)
    for pid, rs in by.items():
        for i, r in enumerate(rs):
            if r["outer"] != [0, 0]: continue
            vis[r["vis"]] += 1
            if r.get("t", 0) > 20 and r["vis"] == "visible": late_zero_visible += 1
            nxt = next((x for x in rs[i+1:] if x["outer"] != [0, 0]), None)
            gap = nxt["wall"] - r["wall"] if nxt else None
            rec.append(gap)
            p, s = screen(f)
            print(f"{f} pid={pid} t={r.get('t')} vis={r['vis']} next_nonzero_ms={gap} screen={p}: {s}")
short = [g for g in rec if g is not None and g < 500]; long_ = [g for g in rec if g is not None and g >= 500]
print("zero rows:", len(rec), "vis:", dict(vis), "never recovers:", sum(g is None for g in rec))
print("recovery <500 ms: n=%d min=%d max=%d; >=500 ms: n=%d min=%d max=%d" % (len(short), min(short), max(short), len(long_), min(long_), max(long_)))
print("visible zero rows with t>20 ms:", late_zero_visible)
