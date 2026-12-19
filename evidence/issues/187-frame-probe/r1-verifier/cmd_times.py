"""Per-command wall time, branch vs main's abx, from two t_abx transcripts of the same harness (one run each, so the
spread is run-to-run noise plus the change). Usage: python3 -I cmd_times.py <branch transcript> <main transcript>"""
import re, statistics, sys
def times(p):
    out, cmd = {}, None
    for ln in open(p, errors="replace"):
        m = re.match(r"\$ abx (\S+)", ln)
        if m: cmd = m.group(1); continue
        m = re.match(r"\[exit (-?\d+)\] \[([\d.]+)s\]", ln)
        if m and cmd: out.setdefault(cmd, []).append(float(m.group(2))); cmd = None
    return out
b, m = times(sys.argv[1]), times(sys.argv[2])
print(f"{'command':10} {'n(b/m)':>8} {'median b':>9} {'median m':>9} {'sum b':>8} {'sum m':>8}")
for k in sorted(set(b) | set(m), key=lambda k: -sum(b.get(k, []))):
    xb, xm = b.get(k, []), m.get(k, [])
    print(f"{k:10} {len(xb):>3}/{len(xm):<4} {statistics.median(xb) if xb else 0:9.2f} {statistics.median(xm) if xm else 0:9.2f} {sum(xb):8.1f} {sum(xm):8.1f}")
print(f"total      {sum(map(len, b.values()))}/{sum(map(len, m.values()))}  {'':19} {sum(map(sum, b.values())):8.1f} {sum(map(sum, m.values())):8.1f}")
