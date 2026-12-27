"""Table of ../c2-coder/repro_c2.py runs, main vs branch. Usage: python3 summarize_c2.py <folder with main.jsonl, branch.jsonl>"""
import json
import pathlib
import sys

d = pathlib.Path(sys.argv[1])
rows = {}
for tree in ("main", "branch"):
    for ln in (d / f"{tree}.jsonl").read_text().splitlines():
        r = json.loads(ln)
        rows.setdefault(r["scenario"], {}).setdefault(tree, []).append(r)


def cell(rs):
    secs = [r["back_secs"] for r in rs]
    return f"{sum(r['right_url'] for r in rs)}/{len(rs)}", f"{min(secs)}-{max(secs)}", sorted({tuple(r["exits"]) for r in rs})


print("| scenario | main right url=/runs | main back s | main exits | branch right url=/runs | branch back s | "
      "branch exits | same url= lines |")
print("|---|---|---|---|---|---|---|---|")
for sc, t in rows.items():
    m, b = cell(t["main"]), cell(t["branch"])
    same = [x["back_url_line"] for x in t["main"]] == [x["back_url_line"] for x in t["branch"]]
    print(f"| {sc} | {m[0]} | {m[1]} | {m[2]} | {b[0]} | {b[1]} | {b[2]} | {same} |")
