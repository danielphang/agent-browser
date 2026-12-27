"""For each recorded settle run: when did t_abx.py's moved() read the probe log live (the end of the snapshot after
`type --settle`), and which probe lines of that load, by wall time, fall after that read but inside moved()'s window
(<= type's t1 + 300 ms)? The replay reads the whole log, so it sees those lines; a live run does not."""
import json, re, sys
from pathlib import Path
ENTRY = re.compile(r"^\$ abx (.*?)\n\[exit (-?\d+)\] \[([\d.]+)s\] \[t0=([\d.]+)\]\n", re.M)
for run in map(Path, sys.argv[1:]):
    cmds = [(m.group(1), float(m.group(3)), float(m.group(4))) for m in ENTRY.finditer((run / "transcript.txt").read_text())]
    log = []
    for ln in (run / "probe-abx.jsonl").read_text().splitlines():
        try: log.append(json.loads(ln))
        except ValueError: pass
    for i, (c, secs, t0) in enumerate(cmds):
        if not (c.startswith("type ") and c.endswith("--settle")):
            continue
        m = re.search(r"typesettle\.html\?tag=(settle\d)$", cmds[i - 2][0]) if i >= 2 else None
        if not m:  # a `type --settle` that check_type_settle did not make
            continue
        tag = m.group(1)
        t1 = t0 + secs
        snap = cmds[i + 1]
        read = (snap[2] + snap[1]) * 1000
        load = sorted((l for l in log if l.get("tag") == tag and "pid" in l), key=lambda l: l["wall"])
        keys = [k["wall"] for l in load for k in l["x"]["keys"] if t0 * 1000 <= k["wall"] <= t1 * 1000 + 300]
        last = max(keys) if keys else None
        after = [l for l in load if last is not None and last <= l["wall"] <= t1 * 1000 + 300]
        seen = [l for l in after if l["wall"] <= read]
        late = [round(l["wall"] - t1 * 1000) for l in after if l["wall"] > read]
        print(f"{run.parent.parent.name}/{run.parent.name} {tag}: read at t1+{read - t1*1000:.0f} ms; lines after last key in window: "
              f"{[round(l['wall'] - t1*1000) for l in after]} (ms vs t1); posted after the live read: {late}")
