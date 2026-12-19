"""List every check() call naming ALL_CHECKS that sits under an `if` (or an if-expression branch) inside its
function, with the condition, so a reader can see which ALL_CHECKS names a run may legitimately skip, and which
fail_unreported() would now turn into FAIL.

usage: python3 -I conditional_checks.py <t_abx.py>"""
import ast
import sys

tree = ast.parse(open(sys.argv[1]).read())


def walk(node, fn, conds):
    for child in ast.iter_child_nodes(node):
        if isinstance(child, ast.FunctionDef):
            walk(child, child.name, [])
            continue
        if isinstance(child, ast.Call) and isinstance(child.func, ast.Name) and child.func.id == "check" \
                and child.args and "ALL_CHECKS" in ast.unparse(child.args[0]) and conds:
            print(f"{fn}:{child.lineno} {ast.unparse(child.args[0])[:40]}  under: " + " / ".join(conds))
        if isinstance(child, ast.If):
            for s in child.body:
                walk_stmt(s, fn, conds + [f"if {ast.unparse(child.test)[:80]}"])
            for s in child.orelse:
                walk_stmt(s, fn, conds + [f"else-of {ast.unparse(child.test)[:80]}"])
            continue
        walk(child, fn, conds)


def walk_stmt(s, fn, conds):
    wrapper = ast.Module(body=[s], type_ignores=[])
    walk(wrapper, fn, conds)


walk(tree, "<module>", [])
