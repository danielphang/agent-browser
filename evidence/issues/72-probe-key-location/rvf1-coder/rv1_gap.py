# usage: python3 -I rv1_gap.py <t_abx.py --out folder>...
# For the #164 V1 (latefield2) and RV1 checks (#209): the gap from the previous `type`'s last keyup (page wall clock)
# to the t0 of the checked `abx type`. keys_in() pads the key window by 300 ms before t0, so a gap under 300 ms
# catches that keyup and the check FAILs although the command did the right thing.
import gzip, json, re, sys
from pathlib import Path

CMD = re.compile(r"^\$ abx type (\S+) (late|b)\n\[exit (-?\d+)\] \[([\d.]+)s\] \[t0=([\d.]+)\]", re.M)
CHECKS = [("latefield", "focuses its field 100 ms after the click: every key lands in that field (#164 V1)"),
          ("latefield2", "(#164 RV1)")]

for d in map(Path, sys.argv[1:]):
    log = d / "probe-abx.jsonl"
    rows = [json.loads(line) for line in (open(log) if log.exists() else gzip.open(log.with_suffix(".jsonl.gz"), "rt"))]
    cmds = CMD.findall((d / "transcript.txt").read_text())
    b = max(n for n, c in enumerate(cmds) if c[1] == "b")
    results = json.load(open(d / "results.json"))
    for (prev_el, name), (prev, cur) in zip(CHECKS, [(cmds[b - 2], cmds[b - 1]), (cmds[b - 1], cmds[b])]):
        up = max(k["wall"] for r in rows for k in r.get("x", {}).get("keys", [])
                 if k.get("el") == prev_el and k.get("ty") == "u")
        prev_t1 = (float(prev[4]) + float(prev[3])) * 1000
        st = [r[0] for r in results if r[1].endswith(name)]
        print(f"{'RV1' if 'RV1' in name else 'V1 '} {','.join(st):4} gap={float(cur[4]) * 1000 - up:6.1f} ms  "
              f"previous type returned {prev_t1 - up:6.1f} ms after its last keyup ({prev_el}), "
              f"next command {float(cur[4]) * 1000 - prev_t1:5.1f} ms later  {d}")
