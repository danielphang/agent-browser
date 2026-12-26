"""r1 verifier: do the loop variables the branch introduced (name, check_name, upload_check, events_check) shadow a
variable the same function reads outside that loop? For each hand-edited loop, lists every other use of each new
target name in its enclosing function (outside the loop), on main and on the branch.
usage: python3 shadowing.py <main t_abx.py> <branch t_abx.py>"""
import ast, sys

def funcs(path):
    t = ast.parse(open(path).read())
    return {f.name: f for f in ast.walk(t) if isinstance(f, (ast.FunctionDef,))}

def targets(node):
    return {n.id for n in ast.walk(node.target) if isinstance(n, ast.Name)}

def uses_outside(fn, loop, var):
    # uses inside any loop that binds `var` itself (this one or a sibling loop with the same target) do not count
    inner = {id(n) for l in ast.walk(fn) if isinstance(l, ast.For) and var in targets(l) for n in ast.walk(l)}
    return sorted((n.lineno, type(n.ctx).__name__) for n in ast.walk(fn)
                  if isinstance(n, ast.Name) and n.id == var and id(n) not in inner)

M, B = funcs(sys.argv[1]), funcs(sys.argv[2])
SITES = ["check_leave_site_stays", "check_download", "check_cut_emoji", "check_strip", "check_wheel_point",
         "check_upload", "run_checks"]
found = 0
for f in SITES:
    mloops = [n for n in ast.walk(M[f]) if isinstance(n, ast.For)]
    bloops = [n for n in ast.walk(B[f]) if isinstance(n, ast.For)]
    assert len(mloops) == len(bloops), f
    for ml, bl in zip(sorted(mloops, key=lambda n: n.lineno), sorted(bloops, key=lambda n: n.lineno)):
        new = targets(bl) - targets(ml)
        for v in sorted(new):
            outside = uses_outside(B[f], bl, v)
            print(f"{f}: loop at branch line {bl.lineno} adds target {v!r}; other uses in the function: {outside}")
            found += bool(outside)
print(f"loops whose new target is used elsewhere in the function: {found}")
