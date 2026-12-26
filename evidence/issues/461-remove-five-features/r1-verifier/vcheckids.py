"""Independent of r1-coder/relist.py: does every `ALL_CHECKS[<n>]` call site read the same check text before and after
the fix commit? Parses both versions of stealth-check/t_abx.py with ast, resolves each constant index to its text,
and pairs call sites by (enclosing function, order within it). Prints each pair whose text differs, each call site
that only one side has, and the names only one list has.
Usage: vcheckids.py <t_abx.py before> <t_abx.py after>"""
import ast
import sys
from collections import defaultdict


def sites(path):
    tree = ast.parse(open(path).read())
    names = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                 and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
    out = defaultdict(list)
    for fn in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
        for node in ast.walk(fn):
            if isinstance(node, ast.Subscript) and getattr(node.value, "id", None) == "ALL_CHECKS":
                idx = node.slice
                if isinstance(idx, ast.Constant):
                    out[fn.name].append((node.lineno, idx.value, names[idx.value]))
                else:
                    out[fn.name].append((node.lineno, None, ast.unparse(idx)))
    for k in out:
        out[k].sort()
    return names, out


(bn, before), (an, after) = sites(sys.argv[1]), sites(sys.argv[2])
same = changed = 0
for fn in sorted(set(before) | set(after)):
    b, a = before.get(fn, []), after.get(fn, [])
    if len(b) != len(a):
        print(f"{fn}: {len(b)} call sites before, {len(a)} after")
        for line, i, text in b:
            print(f"   before L{line} [{i}] {text[:110]}")
        for line, i, text in a:
            print(f"   after  L{line} [{i}] {text[:110]}")
        continue
    for (bl, bi, bt), (al, ai, at) in zip(b, a):
        if bt == at:
            same += 1
        else:
            changed += 1
            print(f"{fn}: L{bl} [{bi}] -> L{al} [{ai}]\n   before: {bt}\n   after:  {at}")
print(f"\nnames only before ({len(set(bn) - set(an))}):")
for n in bn:
    if n not in an:
        print("  -", n[:160])
print(f"names only after ({len(set(an) - set(bn))}):")
for n in an:
    if n not in bn:
        print("  +", n[:160])
print(f"\nSUMMARY: {len(bn)} names before, {len(an)} after; paired call sites reading the same text {same}, "
      f"a different text {changed}")
