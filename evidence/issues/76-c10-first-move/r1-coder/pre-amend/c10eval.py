import json, math, sys
C10_JUMP_PX, C10_CORNER_PX, C10_EDGE_PX = 30, 10, 20
for f in sys.argv[1:]:
    best = {}
    for ln in open(f):
        try: l = json.loads(ln)
        except ValueError: continue
        if "pid" in l and (l["pid"] not in best or l["wall"] >= best[l["pid"]]["wall"]): best[l["pid"]] = l
    P = list(best.values())
    on_edge = lambda p, l: min(p[0], p[1], l["inner"][0] - p[0], l["inner"][1] - p[1]) < C10_EDGE_PX
    bursts = sorted(((b, l) for l in P for b in l["x"]["bursts"]), key=lambda bl: bl[0]["wall"])
    gaps = [(a["e"], b["s"], on_edge(a["e"], la) and on_edge(b["s"], lb)) for (a, la), (b, lb) in zip(bursts, bursts[1:])]
    jumps = [(e, s) for e, s, edge in gaps if math.dist(e, s) > C10_JUMP_PX and not edge]
    corner = [b["s"] for b, _ in bursts if math.hypot(*b["s"]) < C10_CORNER_PX]
    print(f, "bursts", len(bursts), "jumps", len(jumps), "corner", len(corner), "edge-exempt", sum(e for *_, e in gaps))
