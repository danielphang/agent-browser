"""Ruling input: the #279 check() call before fc72c226 (fc72c226^) and at HEAD. Same name? Same condition, detail and design args?"""
import ast, subprocess
NAME = "type: emoji and symbols newer than Python's Unicode tables land as trusted insertText, keydowns with no key (#279)"
def call(rev):
    src = subprocess.run(["git", "show", f"{rev}:stealth-check/t_abx.py"], capture_output=True, text=True, check=True).stdout
    tree = ast.parse(src)
    names = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "check" and n.args:
            a = n.args[0]
            name = a.value if isinstance(a, ast.Constant) else names[a.slice.value] if isinstance(a, ast.Subscript) and getattr(a.value, "id", None) == "ALL_CHECKS" else None
            if name == NAME:
                return n, names, ast.unparse(a)
for rev in ("fc72c226^", "HEAD"):
    n, names, first = call(rev)
    print(f"{rev}: line {n.lineno}, first arg `{first}`, resolves to the #279 name: True, index in ALL_CHECKS {names.index(NAME)} of {len(names)}")
a, _, _ = call("fc72c226^"); b, _, _ = call("HEAD")
print("other args identical (ast.dump of args[1:] and keywords):", [ast.dump(x) for x in a.args[1:]] == [ast.dump(x) for x in b.args[1:]] and [ast.dump(k) for k in a.keywords] == [ast.dump(k) for k in b.keywords])
