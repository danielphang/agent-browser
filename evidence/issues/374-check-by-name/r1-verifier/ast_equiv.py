"""r1 verifier: AST equivalence of main's and the branch's t_abx.py.

Main's tree gets each ALL_CHECKS[<constant>] replaced by the name it reads. Then each top-level statement (function,
assignment, ...) is compared by ast.dump without line numbers. Prints every statement that still differs, with both
sources, so the hand-edited sites can be read side by side.
usage: python3 ast_equiv.py <main t_abx.py> <branch t_abx.py>"""
import ast, sys

def load(path):
    src = open(path).read()
    return src, ast.parse(src)

msrc, mtree = load(sys.argv[1])
bsrc, btree = load(sys.argv[2])
names = next(n.value for n in mtree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
NAMES = [e.value for e in names.elts]
bnames = next(n.value for n in btree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
print("ALL_CHECKS equal on main and branch:", NAMES == [e.value for e in bnames.elts], len(NAMES))

class Sub(ast.NodeTransformer):
    n = 0
    def visit_Subscript(self, node):
        self.generic_visit(node)
        if getattr(node.value, "id", None) == "ALL_CHECKS" and isinstance(node.slice, ast.Constant):
            Sub.n += 1
            return ast.copy_location(ast.Constant(NAMES[node.slice.value]), node)
        return node

mtree = Sub().visit(mtree)
print("main constant-index reads replaced:", Sub.n)
left = [n.lineno for n in ast.walk(mtree) if isinstance(n, ast.Subscript) and getattr(n.value, "id", None) == "ALL_CHECKS"]
print("main computed-index reads left:", len(left), left)

def key(stmt):
    return getattr(stmt, "name", None) or ast.dump(stmt)[:80]

def strip_doc(stmt):
    # docstrings compared separately: report them, but do not count as logic differences
    s = ast.parse(ast.unparse(stmt)).body[0]
    if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and s.body and isinstance(s.body[0], ast.Expr) \
            and isinstance(s.body[0].value, ast.Constant) and isinstance(s.body[0].value.value, str):
        s.body = s.body[1:]
    return ast.dump(s)

mb = [(key(s), s) for s in mtree.body]
bb = [(key(s), s) for s in btree.body]
print("top-level statements main/branch:", len(mb), len(bb), "same keys in same order:", [k for k, _ in mb] == [k for k, _ in bb])
same = diff_doc = 0
diffs = []
for (mk, ms), (bk, bs) in zip(mb, bb):
    if ast.dump(ms) == ast.dump(bs):
        same += 1
    elif strip_doc(ms) == strip_doc(bs):
        diff_doc += 1
        diffs.append(("docstring only", mk, ms, bs))
    else:
        diffs.append(("logic", mk, ms, bs))
print(f"identical: {same}; docstring-only differences: {diff_doc}; other differences: {sum(1 for d in diffs if d[0]=='logic')}")
for kind, k, ms, bs in diffs:
    print(f"\n===== {kind}: {k} (main line {ms.lineno}, branch line {bs.lineno})")
    print("----- main (ALL_CHECKS[const] already replaced by name)")
    print(ast.unparse(ms))
    print("----- branch")
    print(ast.unparse(bs))

import difflib
print("\n\n########## unified diffs of the unparsed differing statements")
for kind, k, ms, bs in diffs:
    print(f"\n===== {kind}: {k}")
    print("\n".join(difflib.unified_diff(ast.unparse(ms).splitlines(), ast.unparse(bs).splitlines(), "main", "branch", n=2, lineterm="")))
