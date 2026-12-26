"""r1 verifier: the 30 names the hand-edited loops and helper calls carry, against main's computed indexes.

For each site, main's indexes are read off main's code (the loop tuples / covered(..., i) / [i + k] offsets) and
written below; the branch's names are the ALL_CHECKS names written in that statement, in source order.
usage: python3 loop_sites.py <main t_abx.py> <branch t_abx.py>"""
import ast, sys

def tree(p):
    return ast.parse(open(p).read())

m, b = tree(sys.argv[1]), tree(sys.argv[2])
NAMES = [e.value for e in next(n.value for n in m.body if isinstance(n, ast.Assign)
                               and getattr(n.targets[0], "id", None) == "ALL_CHECKS").elts]
LISTED = set(NAMES)
funcs = {n.name: n for n in ast.walk(b) if isinstance(n, ast.FunctionDef)}

def stmt_names(node):
    # The names are direct members of each row the loop walks (or of covered()'s last argument). Nested lists such as
    # an argv ['back'] are skipped: "back" is also a check name.
    rows = (node.iter if isinstance(node, ast.For) else node.value).elts if not isinstance(node, ast.Expr) \
        else [node.value.args[-1]]
    return [c.value for r in rows for c in r.elts if isinstance(c, ast.Constant) and c.value in LISTED]


def site(func, pred):
    return next(n for n in ast.walk(funcs[func]) if pred(n))

def for_over(var):
    return lambda n: isinstance(n, ast.For) and var in ast.unparse(n.target)

def assign(var):
    return lambda n: isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == var

def covered(page):
    return lambda n: isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and getattr(n.value.func, "id", None) == "covered" \
        and n.value.args[0].value == page

# (function, how to find the statement in the branch, main's indexes in the order main reports them)
SITES = [
    ("check_leave_site_stays", for_over("name"), [192, 193]),           # for i, cmd in ((192, ...), (193, ...))
    ("check_download", for_over("name"), [214, 215]),                   # ALL_CHECKS[214 + i], i in 0, 1
    ("check_cut_emoji", for_over("name"), [104, 105]),                  # for i, tag in ((104, ...), (105, ...))
    ("check_strip", for_over("name"), [137, 138, 139]),                 # for i, n, sign in ((137..), (138..), (139..))
    ("check_wheel_point", for_over("check_name"), [203, 204]),          # for i, name in ((203, ...), (204, ...))
    ("check_upload", for_over("upload_check"), [162, 163, 164, 165]),   # [162 + 2i], [163 + 2i], i in 0, 1
    ("check_upload", for_over("check_name"), [174, 175]),               # [174 + i], i in 0, 1
    ("run_checks", assign("refused"), [106, 107, 108]),                 # [106 + i], i in 0..2
    ("run_checks", lambda n: isinstance(n, ast.For) and "Span button" in ast.unparse(n.iter), [110, 111]),
    ("run_checks", lambda n: isinstance(n, ast.For) and "Late icon" in ast.unparse(n.iter), [112, 113]),
    ("run_checks", covered("modal.html"), [92, 93, 94]),                # covered(..., 92): [i], [i+1], [i+2]
    ("run_checks", covered("ariamodal.html"), [95, 96, 97]),            # covered(..., 95)
]
total = bad = 0
for func, pred, idx in SITES:
    got = stmt_names(site(func, pred))
    want = [NAMES[i] for i in idx]
    total += len(want)
    ok = got == want
    bad += not ok
    print(f"{'OK ' if ok else 'BAD'} {func} main indexes {idx}")
    for i, g, w in zip(idx, got, want):
        print(f"      [{i}] {w!r}" + ("" if g == w else f"\n      branch: {g!r}"))
    if len(got) != len(want):
        print("      count differs:", len(got), len(want))
print(f"sites: {len(SITES)}; names checked: {total}; sites differing: {bad}")
sys.exit(1 if bad else 0)
