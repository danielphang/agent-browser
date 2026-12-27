"""Summarize repro_rf1.py runs side by side: python3 summarize.py <a.jsonl> [<b.jsonl> ...]"""
import json
import sys
from collections import defaultdict

cols = []
for path in sys.argv[1:]:
    rows = defaultdict(list)
    for line in open(path):
        r = json.loads(line)
        rows[r["scenario"]].append(r)
    cols.append((json.loads(open(path).readline())["tree"], rows))
names = list(cols[0][1])
print("| scenario | " + " | ".join(f"{t} right url=/runs | {t} back s | {t} GETs of start" for t, _ in cols) + " |")
print("|---" * (1 + 3 * len(cols)) + "|")
for n in names:
    cells = []
    for _, rows in cols:
        rs = rows.get(n, [])
        secs = [r["back_secs"] for r in rs]
        cells += [f"{sum(r['back_prints_want'] and r['exits'][-1] == 0 for r in rs)}/{len(rs)}",
                  f"{min(secs)}-{max(secs)}" if secs else "-", str(sorted({r['server_gets_of_start'] for r in rs}))]
    print(f"| {n} | " + " | ".join(cells) + " |")
