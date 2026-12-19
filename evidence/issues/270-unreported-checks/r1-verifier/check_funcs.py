"""For each check_* function t_abx.py's run_checks calls, list the check() calls in its body (transitively through
other check_* helpers it calls) and whether each names ALL_CHECKS. A function with no ALL_CHECKS-named gating
check can be dropped from run_checks without fail_unreported() noticing.

usage: python3 -I check_funcs.py <t_abx.py>"""
import ast
import sys

src = open(sys.argv[1]).read()
tree = ast.parse(src)
funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}


def calls(node):
    return [c for c in ast.walk(node) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)]


def check_rows(fn, seen=()):
    rows = []
    for c in calls(funcs[fn]):
        if c.func.id == "check" and c.args:
            gating = not any(k.arg == "gating" and isinstance(k.value, ast.Constant) and k.value.value is False
                             for k in c.keywords)
            rows.append((fn, c.lineno, "ALL_CHECKS" in ast.unparse(c.args[0]), gating, ast.unparse(c.args[0])[:70]))
        elif c.func.id in funcs and c.func.id != fn and c.func.id not in seen and c.func.id.startswith("check_"):
            rows += check_rows(c.func.id, seen + (fn,))
    return rows


called = [c.func.id for c in calls(funcs["run_checks"]) if c.func.id.startswith("check_") and c.func.id in funcs]
print(f"check_* functions called from run_checks: {len(called)}")
uncovered = []
for fn in called:
    rows = check_rows(fn)
    n_all = sum(1 for r in rows if r[2] and r[3])
    other_gating = [r for r in rows if not r[2] and r[3]]
    flag = "" if n_all else "   <-- no ALL_CHECKS-named gating check: dropping this call is NOT caught"
    print(f"{fn}: {n_all} ALL_CHECKS check() call sites, {len(other_gating)} other gating call sites{flag}")
    for r in other_gating:
        print(f"    other gating: {r[0]}:{r[1]} name={r[4]}")
    if not n_all:
        uncovered.append(fn)
print("UNCOVERED:", uncovered)
# gating check() calls in run_checks itself whose name is not an ALL_CHECKS expression
print("gating check() calls in run_checks body not named via ALL_CHECKS:")
for c in calls(funcs["run_checks"]):
    if c.func.id == "check" and c.args and "ALL_CHECKS" not in ast.unparse(c.args[0]):
        gating = not any(k.arg == "gating" and isinstance(k.value, ast.Constant) and k.value.value is False
                         for k in c.keywords)
        if gating:
            print(f"    run_checks:{c.lineno} name={ast.unparse(c.args[0])[:90]}")
