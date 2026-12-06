"""Side-by-side table of repro_r3.py runs: python3 summarize_r3.py <main.jsonl> <branch.jsonl>"""
import json
import sys
from collections import defaultdict

cols = []
for path in sys.argv[1:]:
    rows = defaultdict(list)
    tree = None
    for line in open(path):
        r = json.loads(line)
        tree = r["tree"]
        rows[r["scenario"]].append(r)
    cols.append((tree, rows))
print("| scenario | " + " | ".join(f"{t} right url=/runs | {t} tab there/runs | {t} back s | {t} GETs of start | {t} exits"
                                     for t, _ in cols) + " |")
print("|---" * (1 + 5 * len(cols)) + "|")
for n in cols[0][1]:
    cells = []
    for _, rows in cols:
        rs = rows.get(n, [])
        secs = [r["back_secs"] for r in rs]
        cells += [f"{sum(r['back_prints_want'] for r in rs)}/{len(rs)}",
                  f"{sum(r['tab_on_want'] for r in rs)}/{len(rs)}",
                  f"{min(secs)}-{max(secs)}" if secs else "-",
                  str(sorted({r['server_gets_of_start'] for r in rs})),
                  str(sorted({tuple(r['exits']) for r in rs}))]
    print(f"| {n} | " + " | ".join(cells) + " |")
for t, rows in cols:
    for n, rs in rows.items():
        for r in rs:
            if not r["back_prints_want"] or not r["tab_on_want"]:
                print(f"{t} {n[:2]} run {r['run']}: printed {r['back_url_line']!r}; tab right after back: "
                      f"{r['tab_after_back']!r}")
