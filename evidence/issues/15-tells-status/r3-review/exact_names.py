"""r3 reviewer's own check (exact match, no prefix matching): every double-quoted name in the Test cell of a TELLS.md
row whose Status contains TESTED must (1) equal an ALL_CHECKS entry or a literal check() name, (2) be emitted by a
check() call without gating=False, (3) appear as a 'PASS <name>' line in the cited integration run."""
import ast, re, sys
from pathlib import Path
tells, tabx, run = map(Path, sys.argv[1:4])
tree = ast.parse(tabx.read_text())
allc = ast.literal_eval(next(n for n in ast.walk(tree) if isinstance(n, ast.Assign)
                             and getattr(n.targets[0], "id", "") == "ALL_CHECKS").value)
emit = {}  # name -> list of (line, gating)
for n in ast.walk(tree):
    if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "check" and n.args:
        a = n.args[0]; g = not any(k.arg == "gating" and getattr(k.value, "value", True) is False for k in n.keywords)
        if isinstance(a, ast.Subscript) and getattr(a.value, "id", "") == "ALL_CHECKS":
            try: names = [allc[ast.literal_eval(a.slice)]]
            except Exception: continue
        elif isinstance(a, ast.Constant): names = [a.value]
        elif isinstance(a, ast.Name):  # loop variable over ALL_CHECKS slices
            names = []
        else: continue
        for nm in names: emit.setdefault(nm, []).append((n.lineno, g))
runlines = run.read_text().splitlines()
bad = 0; n_names = 0
for i, line in enumerate(tells.read_text().splitlines(), 1):
    if not re.match(r"\| [A-D]\d+ ", line): continue
    cells = [c.strip() for c in re.sub(r"`[^`]*`", "``", line).strip().strip("|").split("|")]
    status, test = cells[-1], cells[-2]
    if "TESTED" not in status: continue
    for nm in re.findall(r'"([^"]+)"', test):
        n_names += 1
        sites = emit.get(nm, [])
        passl = [l for l in runlines if l.startswith("PASS " + nm + " ") or l == "PASS " + nm]
        ok = nm in allc and any(g for _, g in sites) and passl
        bad += not ok
        print(f"{'OK ' if ok else 'BAD'} L{i} {cells[0]:4} in_ALL_CHECKS={nm in allc} sites={sites} pass_lines={len(passl)} {nm!r}")
print(f"names={n_names} bad={bad}"); sys.exit(1 if bad else 0)
