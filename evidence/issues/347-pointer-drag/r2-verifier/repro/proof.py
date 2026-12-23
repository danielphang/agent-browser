"""#347 r2: the Done-when (a) numbers for the three fresh drag.html list loads in branch.jsonl, read from the page's
own event log (vrepro.py's logger): pointerdown/pointerup counts, pointermoves with buttons=1, all trusted, the largest
distance of a move from the straight chord (curve), and the path speed in px/s."""
import json, math, sys
for r in map(json.loads, open(sys.argv[1])):
    if not r["scenario"].startswith("drag.html list"):
        continue
    log = [e for e in r["state"]["log"] if e["t"].startswith("pointer")]
    downs = [e for e in log if e["t"] == "pointerdown"]; ups = [e for e in log if e["t"] == "pointerup"]
    moves = [e for e in log if e["t"] == "pointermove" and e["buttons"] == 1]
    a, b = downs[0], ups[0]
    dx, dy = b["x"] - a["x"], b["y"] - a["y"]; L = math.hypot(dx, dy) or 1
    off = max(abs((m["x"] - a["x"]) * dy - (m["y"] - a["y"]) * dx) / L for m in moves)
    pts = [a, *moves, b]
    path = sum(math.hypot(q["x"] - p["x"], q["y"] - p["y"]) for p, q in zip(pts, pts[1:]))
    secs = (moves[-1]["ts"] - moves[0]["ts"]) / 1000 or 1
    print(f"{r['scenario']}: order={r['state']['order']!r} downs={len(downs)} ups={len(ups)} moves(buttons=1)={len(moves)} "
          f"all_trusted={all(e['tr'] for e in log)} max_off_chord={off:.1f}px path={path:.0f}px over {secs:.2f}s "
          f"= {path / secs:.0f}px/s")
