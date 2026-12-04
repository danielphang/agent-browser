"""List every interval where the test Chrome was frontmost in focus-samples.json (t, front_pid, chrome_pid)."""
import json, sys
S = json.load(open(sys.argv[1]))
cp = next(c for _, _, c in S if c)
t0 = S[0][0]
runs, cur = [], None
for t, fp, _ in S:
    if fp == cp:
        cur = cur or [t, t]; cur[1] = t
    elif cur:
        runs.append(cur); cur = None
if cur: runs.append(cur)
print(f"samples={len(S)} span={S[-1][0]-t0:.1f}s chrome_pid={cp} other_fronts={sorted({fp for _,fp,_ in S if fp!=cp})}")
for a, b in runs:
    n = sum(1 for t, fp, _ in S if a <= t <= b and fp == cp)
    print(f"chrome front: +{a-t0:7.2f}s .. +{b-t0:7.2f}s  ({b-a:.2f}s span, {n} samples)  wall {a:.2f}")
