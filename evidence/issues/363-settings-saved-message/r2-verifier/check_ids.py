"""Map every ALL_CHECKS[n] use in t_abx.py to its index and the check text, for the ids around the merge."""
import ast, re, sys
src = open(sys.argv[1]).read()
tree = ast.parse(src)
checks = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "ALL_CHECKS")
print(f"len(ALL_CHECKS) = {len(checks)}")
for n in range(231, len(checks)):
    uses = [i + 1 for i, ln in enumerate(src.splitlines()) if f"ALL_CHECKS[{n}]" in ln]
    print(f"[{n}] used at lines {uses}: {checks[n][:110]!r}")
