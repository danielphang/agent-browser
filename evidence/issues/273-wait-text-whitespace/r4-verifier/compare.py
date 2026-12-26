"""Join the RESULTS of repro-main.txt (origin/main 4b17a7a6) and repro-head.txt (fbb7c19e) on (page, src, text) and
compare each wait's exit code with main's. Exit 1 on any wait where main does better, or a wait missing from a side.
usage: python3 compare.py"""
import json, sys
from collections import Counter
from pathlib import Path

here = Path(__file__).parent
def results(name):
    lines = (here / name).read_text().split("\nRESULTS\n", 1)[1].splitlines()
    return {(r["page"], r["src"], r["text"]): r for r in map(json.loads, (l for l in lines if l.startswith("{")))}
main, head = results("repro-main.txt"), results("repro-head.txt")
counts = Counter()
print("# exit codes per wait: main 4b17a7a6 vs head fbb7c19e (0 = found, 1 = timeout after 3 s)")
for k in list(head) + [k for k in main if k not in head]:
    m, h = main.get(k), head.get(k)
    v = ("MISSING" if m is None or h is None else "same as main" if m["exit"] == h["exit"]
         else "better than main" if h["exit"] == 0 and not k[1].endswith("negative") else "MAIN BETTER (regression)")
    counts[v] += 1
    print(f"{k[0]:<13}{k[1]:<22}{k[2]!r:<30} main={m['exit'] if m else '-'} ({m['secs'] if m else '-'}s) "
          f"head={h['exit'] if h else '-'} ({h['secs'] if h else '-'}s)  {v}")
print("counts:", dict(counts), "total:", sum(counts.values()))
neg = [(k, head[k]["exit"]) for k in head if k[1].endswith("negative") and head[k]["exit"] != 1]
print("negative cases that did not time out at head:", neg)
sys.exit(1 if counts["MAIN BETTER (regression)"] or counts["MISSING"] or neg else 0)
