"""Resolve the trial merge's ALL_CHECKS conflict the way every earlier #72 merge did (main's names, then the C13 name
last), leave the auto-merged C13 call as git wrote it, and report which name each constant-index check() call reads."""
import ast, re, sys
src = open(sys.argv[1]).read()
src = re.sub(r"<<<<<<< HEAD\n(.*?)=======\n(.*?)>>>>>>> origin/main\n", lambda m: m[2] + m[1], src, flags=re.S)
tree = ast.parse(src)
names = next(n.value for n in ast.walk(tree) if isinstance(n, ast.Assign)
             and getattr(n.targets[0], "id", "") == "ALL_CHECKS")
names = [ast.literal_eval(e) for e in names.elts]
print(f"ALL_CHECKS after resolution: {len(names)} names; C13 name at index {[i for i, s in enumerate(names) if '(C13)' in s]}")
uses = {}
for n in ast.walk(tree):
    if (isinstance(n, ast.Call) and getattr(n.func, "id", "") == "check" and n.args
            and isinstance(n.args[0], ast.Subscript) and getattr(n.args[0].value, "id", "") == "ALL_CHECKS"
            and isinstance(n.args[0].slice, ast.Constant)):
        uses.setdefault(n.args[0].slice.value, []).append(n.lineno)
for i in (217, 218, 219, 220, 221, 222):
    print(f"[{i}] read by check() at lines {uses.get(i, [])}: {names[i][:70] if i < len(names) else 'OUT OF RANGE'}")
print("indexes read by more than one check():", {i: l for i, l in uses.items() if len(l) > 1})
print("names never read by a constant index:", [i for i in range(len(names)) if i not in uses])
