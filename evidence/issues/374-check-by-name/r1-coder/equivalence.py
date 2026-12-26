"""#374 equivalence check: main's t_abx.py with every ALL_CHECKS[<int>] replaced by the name it reads, against the
branch's t_abx.py, both unparsed from the AST (so line breaks and alignment drop out). What remains in the diff is
every change that is not a plain name substitution: the hand-edited loops, the launch-failure loop, two docstrings.

Usage: python equivalence.py <main t_abx.py> <branch t_abx.py>
"""
import ast
import difflib
import sys


class Substitute(ast.NodeTransformer):
    def __init__(self, names):
        self.names = names

    def visit_Subscript(self, node):
        if getattr(node.value, "id", None) == "ALL_CHECKS" and isinstance(node.slice, ast.Constant):
            return ast.copy_location(ast.Constant(self.names[node.slice.value]), node)
        return self.generic_visit(node)


def names_of(tree):
    return [e.value for e in next(n.value for n in tree.body if isinstance(n, ast.Assign)
                                  and getattr(n.targets[0], "id", None) == "ALL_CHECKS").elts]


main, branch = (ast.parse(open(p, encoding="utf-8").read()) for p in sys.argv[1:3])
assert names_of(main) == names_of(branch), "ALL_CHECKS differs"
print(f"ALL_CHECKS: identical on both sides ({len(names_of(main))} names)")
a = ast.unparse(Substitute(names_of(main)).visit(main)).splitlines()
b = ast.unparse(branch).splitlines()
diff = list(difflib.unified_diff(a, b, "main (ALL_CHECKS[k] -> name)", "branch", n=1, lineterm=""))
print("\n".join(diff) if diff else "no difference")
print(f"changed lines: -{sum(1 for l in diff if l[:1] == '-' and l[:3] != '---')} "
      f"+{sum(1 for l in diff if l[:1] == '+' and l[:3] != '+++')}")
