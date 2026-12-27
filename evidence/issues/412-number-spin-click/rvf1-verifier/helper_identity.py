"""rvf1 verifier: is shadow_boxes at HEAD the old thumb_boxes / text_areas (at 1093bc28) with only names changed?
Compares function ASTs with docstrings removed, after renaming identifiers and replacing the id literal by part_id."""
import ast, subprocess, sys

def func(src, name):
    f = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == name)
    if isinstance(f.body[0], ast.Expr) and isinstance(f.body[0].value, ast.Constant):
        f.body = f.body[1:]
    return f

class Rename(ast.NodeTransformer):
    def __init__(self, names, literal):
        self.names, self.literal = names, literal
    def visit_Name(self, n):
        n.id = self.names.get(n.id, n.id); return n
    def visit_FunctionDef(self, n):
        n.name = self.names.get(n.name, n.name); self.generic_visit(n); return n
    def visit_Constant(self, n):
        return ast.copy_location(ast.Name(id="part_id", ctx=ast.Load()), n) if n.value == self.literal else n

old = subprocess.run(["git", "show", "1093bc28:stealth-check/t_abx.py"], capture_output=True, text=True, check=True).stdout
new = open("stealth-check/t_abx.py").read()
target = func(new, "shadow_boxes")
ok = True
for name, inner, var, literal in [("thumb_boxes", "thumbs", "thumb", "thumb"), ("text_areas", "areas", "area", "editing-view-port")]:
    f = Rename({name: "shadow_boxes", inner: "parts", var: "part"}, literal).visit(func(old, name))
    f.args.args.append(ast.arg(arg="part_id"))
    same = ast.dump(f) == ast.dump(target)
    ok &= same
    print(f"{name} at 1093bc28 renamed ({name}->shadow_boxes, {inner}->parts, {var}->part, '{literal}'->part_id) == shadow_boxes at HEAD: {same}")
    if not same:
        print(ast.unparse(f)); print("---"); print(ast.unparse(target))
print("SUMMARY:", "both identical" if ok else "DIFFERENT"); sys.exit(0 if ok else 1)
