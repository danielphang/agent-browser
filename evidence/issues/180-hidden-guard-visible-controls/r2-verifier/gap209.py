#!/usr/bin/env python3
"""#209 window check: for each saved t_abx.py run, the gap between the last keyup the page logged into `latefield`
(check 112's `abx type <Late icon> late`) and check 113's command start (t0), and likewise 113's last key in
latefield2 to the next `abx type` (check 114, RV1). t_abx keys_in() counts a key up to 300 ms before t0, so a gap
under 300 ms means the previous command's keyup is counted and the check fails.

    python3 gap209.py <integration folder> ...
"""
import gzip
import json
import re
import sys
from pathlib import Path


def lines(p):
    f = p / "probe-abx.jsonl"
    raw = f.read_text() if f.exists() else gzip.open(p / "probe-abx.jsonl.gz", "rt").read()
    return [json.loads(x) for x in raw.splitlines() if x.startswith("{")]


for d in map(Path, sys.argv[1:]):
    t = (d / "transcript.txt").read_text()
    cmds = re.findall(r"^\$ abx type (e\d+) (\S+)\n\[exit (\d+)\] \[([\d.]+)s\] \[t0=([\d.]+)\]", t, re.M)
    late = [(c[0], c[1], float(c[3]), float(c[4]) * 1000) for c in cmds]
    i = next(k for k in range(len(late) - 1) if late[k][1] == "late" and late[k + 1][1] == "late")
    keys = {}
    for row in lines(d):
        for k in row.get("x", {}).get("keys", []):
            keys[(k.get("t"), k.get("ty"), k.get("key"), k.get("el"))] = k["wall"]
    out = []
    for field, nxt in (("latefield", late[i + 1]), ("latefield2", late[i + 2])):
        last = max(w for (tt, ty, key, el), w in keys.items() if el == field)
        out.append(f"{field} last key -> next type t0: {nxt[3] - last:7.1f} ms")
    print(f"{d}: {' | '.join(out)}  (112 took {late[i][2]}s, 113 took {late[i + 1][2]}s)")
