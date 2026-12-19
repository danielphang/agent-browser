"""Side-by-side table of repro_c2.py runs: python3 summarize_c2.py <main.jsonl> <branch.jsonl>"""
import json, sys
from collections import defaultdict
trees = []
for p in sys.argv[1:]:
    rows, tree = defaultdict(list), None
    for line in open(p):
        r = json.loads(line); tree = r["tree"]; rows[r["scenario"]].append(r)
    trees.append((tree, rows))
print("| scenario | tree | right url=/runs | back s | exits |")
print("|---|---|---|---|---|")
for n in trees[0][1]:
    for t, rows in trees:
        rs = rows[n]; s = [r["back_secs"] for r in rs]
        print(f"| {n} | {t} | {sum(r['right_url'] for r in rs)}/{len(rs)} | {min(s)}-{max(s)} | {sorted({tuple(r['exits']) for r in rs})} |")
for t, rows in trees:
    for n, rs in rows.items():
        for r in rs:
            if not r["right_url"]:
                print(f"{t} {n[:2]} run {r['run']}: printed {r['back_url_line']!r}, want {r['want']!r}")
