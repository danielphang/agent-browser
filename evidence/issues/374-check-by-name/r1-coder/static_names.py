"""#374 static name count for a t_abx.py: how often each ALL_CHECKS name is written outside the list, and the names
the hand-edited loops and helper calls carry, in source order, against main's indexes for those sites.

Usage: python static_names.py <t_abx.py>
"""
import ast
import sys
from collections import Counter

tree = ast.parse(open(sys.argv[1], encoding="utf-8").read())
lst = next(n.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
names = [e.value for e in lst.elts]
outside = sorted((n for n in ast.walk(tree) if isinstance(n, ast.Constant) and n.value in names
                  and not lst.lineno <= n.lineno <= lst.end_lineno), key=lambda n: (n.lineno, n.col_offset))
first_args = Counter(c.args[0].value for c in ast.walk(tree) if isinstance(c, ast.Call)
                     and getattr(c.func, "id", None) == "check" and c.args and isinstance(c.args[0], ast.Constant))

# names that are also abx command words ("back", "text", "screenshot") appear as other strings too: count check() calls
shared = {n for n in names if n in {"back", "text", "screenshot"}}
written = Counter(n.value for n in outside if n.value not in shared) + Counter({n: first_args[n] for n in shared})
print(f"ALL_CHECKS: {len(names)} names, {len(set(names))} distinct")
print(f"written once outside the list: {sum(1 for n in names if written[n] == 1)}")
print(f"written 0 times: {[n for n in names if written[n] == 0]}")
print(f"written 2+ times: {[(n, written[n]) for n in names if written[n] > 1]}")

hand = [192, 193, 214, 215, 104, 105, 137, 138, 139, 203, 204, 162, 163, 164, 165, 174, 175, 106, 107, 108, 110, 111,
        112, 113, 92, 93, 94, 95, 96, 97]
direct = {id(c.args[0]) for c in ast.walk(tree) if isinstance(c, ast.Call) and getattr(c.func, "id", None) == "check"
          and c.args}
carried = [n.value for n in outside if id(n) not in direct and n.value not in shared]
print(f"names carried by loops and helper calls (not a check() call's own first argument): {len(carried)}")
print(f"in source order they equal main's hand-site indexes {hand}: {carried == [names[i] for i in hand]}")
