"""For each t_abx.py --out folder given, print the #34 wait-popup timings and whether the probe server ever
received the popup's request (headers.jsonl), next to the #34 check's result (results.json)."""
import json
import re
import sys
from pathlib import Path

CMD = re.compile(r"^\$ abx (click|wait) .*\n\[exit (\d+)\] \[([\d.]+)s\] \[t0=([\d.]+)\]", re.M)

print("run | #34 | click t0 | click s | wait s | wait end - click t0 | popup requests | popup request - click t0")
for d in map(Path, sys.argv[1:]):
    tx = (d / "transcript.txt").read_text()
    seg = tx[tx.rindex("/waitpopup.html\n"):]
    cmds = {}
    for m in CMD.finditer(seg):
        cmds.setdefault(m.group(1), (float(m.group(3)), float(m.group(4))))
    (cs, ct0), (ws, wt0) = cmds["click"], cmds["wait"]
    pops = [json.loads(l)["wall"] / 1000 for l in (d / "headers.jsonl").read_text().splitlines()
            if "waitpopup.html?popup=1" in l]
    res = next(r[0] for r in json.loads((d / "results.json").read_text()) if "(#34)" in r[1] and r[1].startswith("wait:"))
    gap = ", ".join(f"{p - ct0:.2f}s" for p in pops) or "-"
    print(f"{d} | {res} | {ct0:.3f} | {cs:.2f} | {ws:.2f} | {wt0 + ws - ct0:.2f}s | {len(pops)} | {gap}")
