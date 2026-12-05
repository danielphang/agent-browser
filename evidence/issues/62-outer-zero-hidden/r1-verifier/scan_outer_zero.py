"""#62 verifier: scan every saved t_abx.py probe log (evidence/**/probe-abx.jsonl) for documents (pid) that ever report
outer=[0,0]. Per document: rows, zero rows, vis on zero rows, whether it later recovers, ms from first post to the first
non-zero post, and whether t_abx.py's A4 check (latest row per page, latest_per_page) would have seen the zero."""
import json, glob, collections, sys
files = sorted(glob.glob("evidence/**/probe-abx.jsonl", recursive=True))
runs_with = 0; docs_total = 0; docs_zero = []
for f in files:
    rows = []
    for l in open(f):
        try: rows.append(json.loads(l))
        except ValueError: pass
    rows = [r for r in rows if "outer" in r and "pid" in r]
    by = collections.defaultdict(list)
    for r in rows: by[r["pid"]].append(r)
    docs_total += len(by)
    latest_page = {}
    for r in rows: latest_page[r.get("page")] = r
    hit = False
    for pid, rs in by.items():
        z = [r for r in rs if r["outer"] == [0, 0]]
        if not z: continue
        hit = True
        nz = [r for r in rs if r["outer"] != [0, 0] and r["wall"] > z[0]["wall"]]
        seen_by_a4 = any(latest_page.get(r.get("page")) is r for r in z)
        docs_zero.append((f, pid, rs[0].get("page"), rs[0].get("tag"), len(rs), len(z), sorted({r["vis"] for r in z}),
                          "recovers after %d ms" % (nz[0]["wall"] - z[0]["wall"]) if nz else "never recovers",
                          "zero row is the first post" if rs[0]["outer"] == [0, 0] else "zero row not first",
                          "A4 check sees it" if seen_by_a4 else "A4 check (latest row per page) misses it"))
    runs_with += hit
print(f"probe logs scanned: {len(files)}; documents: {docs_total}; logs with an outer=[0,0] document: {runs_with}; "
      f"documents with outer=[0,0]: {len(docs_zero)}")
for d in docs_zero: print(" | ".join(map(str, d)))
