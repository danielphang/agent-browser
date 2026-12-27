# usage: idx_audit.py <t_abx.py>
# Independent of the coder's script: walks every call check(ALL_CHECKS[<const>], ...) in the file,
# prints ALL_CHECKS length, the last 4 names, which call sites use [217..219], and any index used twice or out of range.
import ast, sys
from collections import defaultdict
tree = ast.parse(open(sys.argv[1]).read())
names = next([ast.literal_eval(e) for e in n.value.elts] for n in tree.body
             if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
uses = defaultdict(list)
for n in ast.walk(tree):
    if (isinstance(n, ast.Call) and getattr(n.func, "id", None) == "check" and n.args
            and isinstance(n.args[0], ast.Subscript) and getattr(n.args[0].value, "id", None) == "ALL_CHECKS"
            and isinstance(n.args[0].slice, ast.Constant)):
        uses[n.args[0].slice.value].append(n.lineno)
print("len(ALL_CHECKS) =", len(names))
for i in range(len(names) - 4, len(names)):
    print(f"[{i}] {names[i][:90]!r} used at lines {uses.get(i)}")
print("indices used more than once:", {i: l for i, l in uses.items() if len(l) > 1})
print("indices out of range:", [i for i in uses if i >= len(names)])
print("constant-index check() calls:", sum(map(len, uses.values())), "distinct:", len(uses))
