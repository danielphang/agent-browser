"""Side-by-side of document-request headers from the integration run's headers.jsonl (TELLS B8)."""
import json, sys
recs = [json.loads(l) for l in open(sys.argv[1])]
docs = {"open (first, launch)": "/index.html?tag=it", "open (from page2, history)": "/index.html?tag=stale",
        "open (from index)": "/slow.html?tag=slow", "click target=_blank link": "/page2.html?tag=p2",
        "click same-tab link": "/index.html?tag=p2link"}
rows = {k: next((r["headers"] for r in recs if r["path"] == p), None) for k, p in docs.items()}
base = rows["open (first, launch)"]
for k, h in rows.items():
    print(f"== {k}: GET {docs[k]}")
    for n, v in h or []:
        print(f"   {n}: {v}")
    if h is not base and h:
        bd, hd = dict(base), dict(h)
        diff = {n: (bd.get(n), hd.get(n)) for n in set(bd) | set(hd) if bd.get(n) != hd.get(n)}
        print(f"   DIFF vs first open: {diff}")
        print(f"   same name order apart from Referer: "
              f"{[n for n, _ in base] == [n for n, _ in h if n != 'Referer']}")
