"""Summarize adhoc-branch/results.json vs adhoc-main/results.json (verify_348.py output). Usage: summarize.py <r2-verifier dir>"""
import json, sys
from pathlib import Path
d = Path(sys.argv[1])
res = {s: json.loads((d / f"adhoc-{s}" / "results.json").read_text()) for s in ("branch", "main")}
print("== issue proof on spinner.html, 3 fresh loads ==")
for s, r in res.items():
    for l in r["loads"]:
        g, u, p = l["wait_gone"], l["wait_url"], l["probe_counts"]
        print(s, l["tag"], "exits", l["exits"], "| gone start/end ms after removal", g["start_ms_after_removal"],
              g["end_ms_after_removal"], "| url start/end ms after push", u["start_ms_after_push"], u["end_ms_after_push"],
              "end after click", u["end_ms_after_click"], "push after click", u["push_ms_after_click"],
              "| probe unchanged", p["before_gone"] == p["after_gone"] and p["before_url"] == p["after_url"], p)
for k in ("timeouts_usage", "wait_text_spinner", "frames_html", "roleframes_gone_absent", "pdf", "full_navigation"):
    print(f"== {k} ==")
    for s, r in res.items():
        print(s.ljust(6), json.dumps(r["extra"].get(k), ensure_ascii=False))
