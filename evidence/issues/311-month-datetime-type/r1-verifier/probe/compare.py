"""#311 r1 verifier: main vs branch per case from vprobe.py transcripts. right = exit 0, `ok` and the value the text
names; for a text that names no value (want None), right = exit 1 with an error line.
usage: compare.py <main.txt> <branch.txt> [...more main/branch pairs]"""
import json, sys
from collections import OrderedDict


def load(path):
    out = OrderedDict()
    for l in open(path):
        if l.startswith("{"):
            r = json.loads(l)
            out.setdefault((r["field"], r["text"], " ".join(r["flags"])), []).append(r)
    return out


worse = []
print(f"{'field':9} {'text':22} {'flags':8} {'names':18} main branch  main first line -> value || branch first line -> value")
for mp, bp in zip(sys.argv[1::2], sys.argv[2::2]):
    m, b = load(mp), load(bp)
    for k in m:
        mr, br = m[k], b.get(k, [])
        mn, bn = sum(r["right"] for r in mr), sum(r["right"] for r in br)
        show = lambda rs: "; ".join(sorted({f'{r["line1"][:70]} -> {r["value"]}' for r in rs}))
        print(f"{k[0]:9} {k[1]!r:22} {k[2]:8} {str(mr[0]['want']):18} {mn}/{len(mr)}   {bn}/{len(br)}   {show(mr)} || {show(br)}")
        if mn > bn:
            worse.append(k)
print("cases where main is right more often than the branch:", worse or "none")
