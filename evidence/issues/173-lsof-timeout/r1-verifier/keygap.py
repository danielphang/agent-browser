"""For each t_abx.py run dir given, print the gap between a #164 V1/RV1 type command's t0 and the last key event the
page logged before it (the previous command's last keyup). Issue #209: the check fails when that gap is under the
300 ms lead pad of in_window(). Usage: python3 keygap.py <abx-it run dir>..."""
import json
import re
import sys
from pathlib import Path

TARGETS = {"late": "Late icon / Late tab icon (#164 V1)", "b": "Fruit picker (#164 RV1)"}

for run in map(Path, sys.argv[1:]):
    cmds = [(m.group(1), float(m.group(2))) for m in
            re.finditer(r"^\$ abx (.*)\n\[exit -?\d+\] \[[\d.]+s\] \[t0=([\d.]+)\]", (run / "transcript.txt").read_text(),
                        re.M)]
    best = {}
    for ln in (run / "probe.jsonl").read_text().splitlines():
        try:
            l = json.loads(ln)
        except ValueError:
            continue
        if "pid" in l and (l["pid"] not in best or l["wall"] >= best[l["pid"]]["wall"]):
            best[l["pid"]] = l
    walls = sorted(k["wall"] for l in best.values() for k in l.get("x", {}).get("keys", []) if "wall" in k)
    gaps = []
    for argv, t0 in cmds:
        parts = argv.split()
        if len(parts) == 3 and parts[0] == "type" and parts[2] in TARGETS:
            before = [w for w in walls if w < t0 * 1000]
            gaps.append(f"{argv}: {t0 * 1000 - before[-1]:.0f} ms" if before else f"{argv}: no earlier key")
    print(f"{run.name}: " + "; ".join(gaps))
