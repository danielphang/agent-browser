"""#167 rf1: why S2/S4 latencies differ between trees. For each wait, the Runtime.evaluate calls sent from 0.5 s before
the page inserted its text, as (seconds relative to the insertion, round trip ms). Usage: python3 phase.py <bench dir>"""
import json, re, sys
from pathlib import Path

B = Path(sys.argv[1])
res, tr = json.loads((B / "results.json").read_text()), (B / "transcript.txt").read_text()
calls = [json.loads(l) for l in (B / "cdp.jsonl").read_text().splitlines()]
blocks = [x for x in tr.split("$ ") if x]
for r in res:
    if not r["scenario"].startswith(("S2", "S4")):
        continue
    t1 = float(re.search(r"t1=([\d.]+)", blocks[int(r["cmd"].split(":")[0]) - 1]).group(1))
    ins = t1 - r["returned_after_s"]
    ev = [(round(c["wall0"] - ins, 3), c["ms"]) for c in calls if c["cmd"] == r["cmd"] and c["kind"] == "send"
          and c["method"] == "Runtime.evaluate" and c["wall0"] >= ins - 0.5]
    print(f"{r['scenario'][:2]} {r['tree']:6} trial {r['trial']} returned {r['returned_after_s']:.3f} s after insert; evals: {ev}")
