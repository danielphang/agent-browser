"""For each ALL_CHECKS label from 258 on, print how many result lines of integration.txt report it, their status
and the design tag at the line's end (the tag comes from the check() call, so a call with the wrong index shows a
foreign tag). Also count every label's result lines and the `not reported` FAILs."""
import ast
import re
import sys
from pathlib import Path

root, it = Path(sys.argv[1]), Path(sys.argv[2])
tree = ast.parse((root / "stealth-check/t_abx.py").read_text())
labels = next([ast.literal_eval(e) for e in n.value.elts] for n in tree.body
              if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "ALL_CHECKS")
lines = [l for l in it.read_text().splitlines() if re.match(r"(PASS|FAIL|NOT-EXERCISED|INFO) ", l)]
counts = {}
for i, name in enumerate(labels):
    hits = [l for l in lines if l.split(" ", 1)[1].startswith(name + " — ")]
    counts[i] = len(hits)
    if i >= 258:
        for h in hits:
            tag = re.search(r"  \[([^\]]*)\]$", h)
            print(f"{i}: {h.split(' ', 1)[0]} tag=[{tag and tag[1]}] label={name[:60]!r}")
        if not hits:
            print(f"{i}: NO RESULT LINE label={name[:60]!r}")
print(f"labels: {len(labels)}; reported exactly once: {sum(1 for c in counts.values() if c == 1)}; "
      f"more than once: {[i for i, c in counts.items() if c > 1]}; never: {[i for i, c in counts.items() if c == 0]}")
print(f"'not reported' FAIL lines: {sum('not reported: nothing in the run checked it' in l for l in lines)}")
