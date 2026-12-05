"""#62 rf1-coder: independent check of V1's timing and screen-state claims over every saved t_abx.py probe log.
Per zero document: t (performance.now ms) of its zero rows, whether a later row is non-zero, and the screen-state.txt
found in the log's folder or its parents (locked = com.apple.loginwindow)."""
import json, glob, collections, os
files = sorted(glob.glob("evidence/**/probe-abx.jsonl", recursive=True))
early = collections.Counter(); zt = []; states = collections.Counter(); zero_any_late = 0
def screen(f):
    d = os.path.dirname(f)
    while d.startswith("evidence"):
        p = os.path.join(d, "screen-state.txt")
        if os.path.exists(p):
            t = open(p).read()
            return "locked" if "loginwindow" in t else ("unlocked (other bundleid)" if "bundleid" in t.lower() else "unreadable")
        d = os.path.dirname(d)
    return "no screen-state.txt"
for f in files:
    rows = []
    for l in open(f):
        try: rows.append(json.loads(l))
        except ValueError: pass
    rows = [r for r in rows if "outer" in r and "pid" in r]
    by = collections.defaultdict(list)
    for r in rows:
        by[r["pid"]].append(r)
        if r.get("t", 1e9) < 20: early["zero" if r["outer"] == [0, 0] else "nonzero"] += 1
    hit = False
    for pid, rs in by.items():
        z = [r for r in rs if r["outer"] == [0, 0]]
        if not z: continue
        hit = True
        zt += [r["t"] for r in z]
        zero_any_late += any(r["t"] > 20 for r in z)
    if hit: states[screen(f)] += 1
print("logs:", len(files))
print("rows with t<20 ms: zero=%d nonzero=%d" % (early["zero"], early["nonzero"]))
print("zero rows: n=%d, t min=%d max=%d; documents with a zero row after t>20 ms: %d" % (len(zt), min(zt), max(zt), zero_any_late))
print("screen state of logs with a zero document:", dict(states))
