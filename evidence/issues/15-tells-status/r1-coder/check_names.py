"""For every TELLS.md table row whose Status cell contains TESTED, every "quoted" name in its Test cell must be
(a prefix of) a t_abx.py ALL_CHECKS entry and a PASS line in the given integration run. Exit 0 = all found."""
import ast, re, sys
from pathlib import Path
tells, tabx, run = map(Path, sys.argv[1:4])
src = tabx.read_text()
node = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Assign)
            and getattr(n.targets[0], "id", "") == "ALL_CHECKS")
checks = ast.literal_eval(node.value)
passed = [l[5:].split(" — ")[0] for l in run.read_text().splitlines() if l.startswith("PASS ")]
bad = n = 0
for line in tells.read_text().splitlines():
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    if len(cells) < 5 or "TESTED" not in cells[-1]:
        continue
    for name in re.findall(r'"([^"]+)"', cells[-2]):
        pre = name.rstrip("…").rstrip()
        in_all = [c for c in checks if c.startswith(pre)]
        in_run = [p for p in passed if p.startswith(pre)]
        ok = bool(in_all) and bool(in_run)
        n += 1; bad += not ok
        print(f"{'OK ' if ok else 'BAD'} {cells[0]:4} {name!r}  ALL_CHECKS={len(in_all)} PASS-in-run={len(in_run)}")
print(f"{n} names, {bad} not found"); sys.exit(1 if bad or not n else 0)
