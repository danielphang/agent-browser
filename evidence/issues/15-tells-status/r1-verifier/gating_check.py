"""Verifier's independent check (not the coder's script): for every TELLS.md row, every "quoted" t_abx.py name is
resolved to the check() call(s) that emit it, and we report whether that call is gating (no gating=False).
TESTED rows must cite only gating checks; rows citing only INFO checks must not say TESTED. Also: every table row
has the same cell count as its header. Exit 0 = consistent."""
import ast, re, sys
from pathlib import Path
tells, tabx = map(Path, sys.argv[1:3])
tree = ast.parse(tabx.read_text())
allc = ast.literal_eval(next(n for n in ast.walk(tree) if isinstance(n, ast.Assign)
                             and getattr(n.targets[0], "id", "") == "ALL_CHECKS").value)
calls = []  # (name-or-fstring-prefix, gating, line)
for n in ast.walk(tree):
    if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "check" and n.args:
        a = n.args[0]
        gating = not any(k.arg == "gating" and isinstance(k.value, ast.Constant) and k.value.value is False for k in n.keywords)
        if isinstance(a, ast.Subscript) and getattr(a.value, "id", "") == "ALL_CHECKS":
            name = allc[ast.literal_eval(a.slice)]
        elif isinstance(a, ast.Constant):
            name = a.value
        elif isinstance(a, ast.JoinedStr):
            name = "".join(v.value for v in a.values if isinstance(v, ast.Constant)).split("{")[0]
            name = a.values[0].value if isinstance(a.values[0], ast.Constant) else ""
        else:
            continue
        calls.append((name, gating, n.lineno))
bad = 0; hdr = None
for i, line in enumerate(tells.read_text().splitlines(), 1):
    if not line.startswith("|"):
        hdr = None; continue
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    if hdr is None:
        hdr = len(cells); continue
    if set(line) <= set("|- "):
        continue
    # count cells ignoring pipes inside backticks
    raw = re.sub(r"`[^`]*`", "``", line.strip().strip("|"))
    if len(raw.split("|")) != hdr:
        print(f"BAD L{i} cells={len(raw.split('|'))} header={hdr}: {line[:80]}"); bad += 1
    names = re.findall(r'"([^"]+)"', cells[-2]) if len(cells) >= 3 else []
    if not names: continue
    status = cells[-1]
    for nm in names:
        pre = nm.rstrip("…").rstrip()
        hits = [(c, g, l) for c, g, l in calls if c.startswith(pre) or (pre.startswith(c) and c)]
        gat = [h for h in hits if h[1]]
        verdict = "OK "
        if not hits: verdict = "BAD"; why = "no check() emits it"
        elif "TESTED" in status and not gat: verdict = "BAD"; why = "TESTED row cites INFO-only check"
        elif "TESTED" not in status and gat: verdict = "WARN"; why = "non-TESTED row cites a gating check"
        else: why = ""
        bad += verdict == "BAD"
        print(f"{verdict} {cells[0]:5} {status[:28]:28} {nm!r} -> " + ", ".join(f"L{l}{'' if g else ' INFO'}" for _, g, l in hits) + (f"  [{why}]" if why else ""))
print(f"{bad} bad"); sys.exit(1 if bad else 0)
