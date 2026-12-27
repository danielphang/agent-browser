import ast, subprocess, sys
def names(rev):
    src = subprocess.run(["git","show",f"{rev}:stealth-check/t_abx.py"],capture_output=True,text=True).stdout
    for n in ast.parse(src).body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0],'id',None)=="ALL_CHECKS":
            return [ast.literal_eval(e) for e in n.value.elts]
a, b = names(sys.argv[1]), names(sys.argv[2])
print(len(a), len(b))
for i in range(max(len(a),len(b))):
    x = a[i] if i < len(a) else None; y = b[i] if i < len(b) else None
    if x != y: print(i, "|", (x or "")[:70], "=>", (y or "")[:70])
