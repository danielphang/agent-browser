"""Join the RESULTS of repro-main.txt, repro-pre.txt (b04b7bb4: trims the wanted string) and repro-head.txt on
(page, src, text) and compare each wait's exit code with main's. usage: python3 compare.py"""
import json, sys
from collections import Counter
from pathlib import Path

here = Path(__file__).parent
def results(name):
    lines = (here / name).read_text().split("\nRESULTS\n", 1)[1].splitlines()
    return {(r["page"], r["src"], r["text"]): r for r in map(json.loads, (l for l in lines if l.startswith("{")))}
main, pre, head = results("repro-main.txt"), results("repro-pre.txt"), results("repro-head.txt")
def verdict(m, x):
    if m is None or x is None:
        return "MISSING"
    if m["exit"] == x["exit"]:
        return "same as main"
    return "better than main" if x["exit"] == 0 else "MAIN BETTER (regression)"
counts = Counter()
print("# exit codes per wait: main 4b17a7a6, pre b04b7bb4 (trim), head cda09b30 (pad); verdict = head vs main")
for k in sorted(set(main) | set(pre) | set(head), key=lambda k: list(head).index(k) if k in head else 999):
    m, p, h = main.get(k), pre.get(k), head.get(k)
    v = verdict(m, h)
    counts[v] += 1
    pv = verdict(m, p)
    print(f"{k[0]:<13}{k[1]:<15}{k[2]!r:<30} main={m['exit'] if m else '-'} pre={p['exit'] if p else '-'} "
          f"head={h['exit'] if h else '-'} ({h['secs'] if h else '-'}s)  {v}" + (f"   [pre: {pv}]" if pv != v else ""))
print("counts (head vs main):", dict(counts))
sys.exit(1 if counts["MAIN BETTER (regression)"] or counts["MISSING"] else 0)
