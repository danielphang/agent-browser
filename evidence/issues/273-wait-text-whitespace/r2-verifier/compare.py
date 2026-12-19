"""Join repro-main.txt and repro-head.txt RESULTS on (page, src, text) and classify each wait. usage: python3 compare.py"""
import json, sys
from collections import Counter
from pathlib import Path

here = Path(__file__).parent
def results(name):
    lines = (here / name).read_text().split("\nRESULTS\n", 1)[1].splitlines()
    return [json.loads(l) for l in lines if l.startswith("{")]
main, head = results("repro-main.txt"), results("repro-head.txt")
key = lambda r: (r["page"], r["src"], r["text"])
mi = {key(r): r for r in main}
counts = Counter()
print("# main ce6ca774 vs branch head 4a2c9dbf (code 319efa6a): exit codes, head time")
for h in head:
    m = mi.pop(key(h), None)
    if m is None:
        verdict = "ONLY ON HEAD (snapshot/text printed it on head only)"
    elif m["exit"] == h["exit"]:
        verdict = "same as main"
    elif h["exit"] == 0:
        verdict = "head better than main"
    else:
        verdict = "MAIN BETTER (regression)"
    counts[verdict] += 1
    print(f"{h['page']:<13}{h['src']:<21}{h['text']!r:<34} main={m['exit'] if m else '-'} head={h['exit']} ({h['secs']}s)  {verdict}")
for m in mi.values():
    counts["ONLY ON MAIN"] += 1
    print(f"{m['page']:<13}{m['src']:<21}{m['text']!r:<34} main={m['exit']} head=-  ONLY ON MAIN")
print("counts:", dict(counts))
sys.exit(1 if counts["MAIN BETTER (regression)"] or counts["ONLY ON MAIN"] else 0)
