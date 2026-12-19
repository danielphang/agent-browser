"""#346 verifier r1: for t_abx's #164 V1/RV1 checks, how far the previous `type`'s last keyup lies before the next
command's t0 (in_window pads 300 ms before t0).  python3 key_window.py <it dir>"""
import json, re, sys
from pathlib import Path
d = Path(sys.argv[1])
tr = d.joinpath("transcript.txt").read_text()
cmds = [(m[1], float(m[2]), float(m[3])) for m in re.finditer(r"^\$ abx (.*)\n\[exit -?\d+\] \[([\d.]+)s\] \[t0=([\d.]+)\]", tr, re.M)]
probe = d / "probe-abx.jsonl"
rows = (probe.read_text() if probe.exists() else __import__("gzip").open(str(probe) + ".gz", "rt").read()).splitlines()
ups = {}
for ln in rows:
    try: l = json.loads(ln)
    except ValueError: continue
    for k in (l.get("x") or {}).get("keys", []):
        if k.get("ty") == "u" and k.get("el") in ("latefield", "latefield2"):
            ups[k["el"]] = max(ups.get(k["el"], 0), k["wall"])
seq = [i for i, c in enumerate(cmds) if c[0].endswith(" late")][:2]
for i, el in zip(seq, ("latefield", "latefield2")):
    (a, dur, t0), (b, _, nt0) = cmds[i], cmds[i + 1]
    up = ups[el] / 1000
    print(f"`abx {a}` t0={t0:.3f} exit at {t0 + dur:.3f}; its last keyup ({el}) at {up:.3f}, {1000 * (t0 + dur - up):.0f} ms "
          f"before exit; next `abx {b}` t0={nt0:.3f}, {1000 * (nt0 - t0 - dur):.0f} ms after exit; window opens "
          f"{nt0 - 0.3:.3f}: keyup {'INSIDE' if up >= nt0 - 0.3 else 'outside'} by {1000 * abs(up - (nt0 - 0.3)):.0f} ms")
