"""Every caps-check line saved under evidence/ at origin/main (this issue's folder excluded): the cap2 wait (the open
gap cap1 drew, less process start-up) and whether the cap set cap3's wait. Usage: python3 recorded_caps.py <root>."""
import re
import statistics
import sys
from pathlib import Path

LINE = re.compile(r"^(PASS|FAIL) caps: third open .*?log=\[\('cap1', [0-9.]+, [^)]*\), \('cap2', ([0-9.]+), [^)]*\), "
                  r"\('cap3', ([0-9.]+), ('2/[0-9]+s'|None)\)\]")
rows = []
for f in sorted(Path(sys.argv[1], "evidence").rglob("*.txt")):
    if "140-caps-check-gap" in f.parts:
        continue
    for ln in f.read_text(errors="replace").splitlines():
        if m := LINE.match(ln):
            rows.append((f, m.group(1), float(m.group(2)), float(m.group(3)), m.group(4)))
waits = sorted(r[2] for r in rows)
print(f"caps lines: {len(rows)} in {len({r[0] for r in rows})} files (copies of one run in several files count again)")
print(f"cap2 wait s: median {statistics.median(waits):.2f}, p99 {waits[int(0.99 * len(waits))]:.2f}, max {waits[-1]:.2f}")
print("top 8 cap2 waits:", waits[-8:])
print("lines where the cap did not set cap3's wait:")
for f, st, w2, w3, cap in rows:
    if cap == "None":
        print(f"  {st} cap2={w2} cap3={w3} cap={cap}  {f}")
