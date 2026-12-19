"""#307 r2 verifier: measure the limiter of the #209 stray-keyup checks. For each run, the gap between the last keyup
of one `abx type ... late` command (the latest keyup on the field it typed into) and the t0 of the next `abx type` (the harness's key window opens 300 ms before t0,
so a gap under 300 ms puts that keyup in the next check's window), split into abx's tail after its last key (end of
the command minus its last keyup) and the harness's time between commands (next t0 minus that end).
Usage: python3 gap.py <run output .txt>...   Reads each output's `run dir:` transcript.txt and probe.jsonl."""
import json
import re
import sys
from pathlib import Path

print(f"{'output':34} {'pair':9} {'tail_ms':>8} {'between_ms':>10} {'gap_ms':>7} {'in 300ms window':>15}  check result")
for out in sys.argv[1:]:
    text = open(out, errors="replace").read()
    m = re.search(r"^run dir: (\S+)", text, re.M)
    if not m:
        continue
    run = Path(m.group(1))
    cmds = re.findall(r"^\$ abx (type \S+ (?:late|b))\n\[exit -?\d+\] \[([\d.]+)s\] \[t0=([\d.]+)\]", (run / "transcript.txt").read_text(), re.M)
    cmds = [(c, float(s), float(t0)) for c, s, t0 in cmds][-3:]
    keys = set()
    for line in (run / "probe.jsonl").read_text().splitlines():
        with_x = json.loads(line) if line.startswith("{") else {}
        for k in (with_x.get("x") or {}).get("keys", []):
            keys.add((k.get("wall"), k.get("ty"), k.get("key"), k.get("el")))
    res = {"V1": re.search(r"^(PASS|FAIL) type: a focusable icon that focuses its field", text, re.M),
           "RV1": re.search(r"^(PASS|FAIL) type: a <button role=combobox>", text, re.M)}
    for (c1, s1, t1), (c2, s2, t2), tag, field in zip(cmds, cmds[1:], ("V1", "RV1"), ("latefield", "latefield2")):
        # the previous command typed "late" into `field`; its last keyup is the latest keyup on that element
        ups = [k[0] for k in keys if k[0] and k[1] == "u" and k[3] == field and k[0] >= t1 * 1000]
        last = max(ups)
        end = (t1 + s1) * 1000
        gap = t2 * 1000 - last
        r = res[tag].group(1) if res[tag] else "?"
        print(f"{Path(out).name:34} {tag:9} {end - last:8.0f} {t2 * 1000 - end:10.0f} {gap:7.0f} {str(gap < 300):>15}  {r}")
