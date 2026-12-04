"""r3-verifier: the gaps > GAP_MS in farbtn's path: duration and how far the pointer moved across each."""
import json, math, sys
for line in open(sys.argv[1]):
    for c in (json.loads(line).get("x") or {}).get("clicks") or []:
        if c["el"] != "farbtn": continue
        p = c["path"]
        for i in range(1, len(p)):
            dt = p[i][0] - p[i-1][0]
            if dt > 100:
                d = math.dist(p[i][1:], p[i-1][1:])
                print(f"move {i}/{len(p)}: gap {dt:.1f} ms, pointer moved {d:.1f} px across it ({d/dt*1000:.0f} px/s); "
                      f"step before {math.dist(p[i-1][1:], p[i-2][1:]):.1f} px, after {math.dist(p[i+1][1:], p[i][1:]) if i+1<len(p) else 0:.1f} px")
