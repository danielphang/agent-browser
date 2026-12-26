"""rf1 coder: count each ALL_CHECKS name at the call sites the two name tests walk (check()'s first argument, or an
element of a tuple), next to every string constant outside the list, for the names that are also abx command words.

Usage: python call_sites.py <t_abx.py>
"""
import ast
import sys
from collections import Counter

tree = ast.parse(open(sys.argv[1], encoding="utf-8").read())
lst = next(n.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
names = [e.value for e in lst.elts]
direct = [n.args[0] for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "check" and n.args]
rows = [e for n in ast.walk(tree) if isinstance(n, ast.Tuple) for e in n.elts]
sites = Counter(s.value for s in direct + rows if isinstance(s, ast.Constant) and s.value in names)
anywhere = Counter(n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and n.value in names
                   and not lst.lineno <= n.lineno <= lst.end_lineno)
print(f"ALL_CHECKS: {len(names)} names, {len(set(names))} distinct")
print(f"call sites per name: {dict(sorted(Counter(sites[n] for n in names).items()))}  (count -> number of names)")
print(f"as check()'s first argument: {sum(1 for s in direct if isinstance(s, ast.Constant) and s.value in names)}; "
      f"in a tuple: {sum(1 for s in rows if isinstance(s, ast.Constant) and s.value in names)}")
print(f"names written as a string constant outside the list more often than at call sites: "
      f"{[(n, anywhere[n], sites[n]) for n in names if anywhere[n] != sites[n]]}  (name, constants, call sites)")
