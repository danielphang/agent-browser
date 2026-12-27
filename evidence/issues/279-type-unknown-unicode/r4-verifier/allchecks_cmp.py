"""Compare ALL_CHECKS on origin/main and HEAD; find the #279 check() call's name and where it sits."""
import ast, subprocess, sys
def load(rev):
    src = subprocess.run(["git", "show", f"{rev}:stealth-check/t_abx.py"], capture_output=True, text=True, check=True).stdout
    tree = ast.parse(src)
    names = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
    texts = [(n.lineno, n.args[0].value) for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "check" and n.args and isinstance(n.args[0], ast.Constant)]
    idx = sorted((n.lineno, n.slice.value) for n in ast.walk(tree) if isinstance(n, ast.Subscript) and getattr(n.value, "id", None) == "ALL_CHECKS" and isinstance(n.slice, ast.Constant))
    return names, texts, idx
m, mt, mi = load("origin/main"); b, bt, bi = load("HEAD")
print(f"origin/main ALL_CHECKS: {len(m)} names; HEAD: {len(b)} names")
print("HEAD[:len(main)] == main ALL_CHECKS:", b[:len(m)] == m)
print("HEAD extra names:", [(i, n) for i, n in enumerate(b) if i >= len(m)])
print("check() calls with a literal name that is in ALL_CHECKS, HEAD:", [(l, t, b.index(t)) for l, t in bt if t in b])
print("check() calls with a literal name, main:", [(l, t) for l, t in mt if t in m])
print("index reads identical main vs HEAD (by index value set):", sorted(v for _, v in mi) == sorted(v for _, v in bi))
print("HEAD reads ALL_CHECKS[305] by index:", any(v == len(m) for _, v in bi))
print("main indexes read:", len(mi), "HEAD indexes read:", len(bi))
