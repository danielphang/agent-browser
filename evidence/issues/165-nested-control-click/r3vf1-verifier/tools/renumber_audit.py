"""Independent audit of the af39d475 merge's t_abx.py renumbering (#165 R3-S1).

Usage: python3 renumber_audit.py <repo>   (reads git objects; runs nothing from t_abx.py)
"""
import ast, re, subprocess, sys

repo = sys.argv[1]
def src(rev): return subprocess.run(["git", "-C", repo, "show", f"{rev}:stealth-check/t_abx.py"],
                                    capture_output=True, text=True, check=True).stdout
def names(text):
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "ALL_CHECKS" for t in node.targets):
            return [ast.literal_eval(e) for e in node.value.elts]
def uses(text):  # index -> normalized check() call source (index replaced by its name)
    out, tree = {}, ast.parse(text)
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "check" and n.args \
                and isinstance(n.args[0], ast.Subscript) and getattr(n.args[0].value, "id", None) == "ALL_CHECKS" \
                and isinstance(n.args[0].slice, ast.Constant):  # computed indices (loops) are main's, compared below
            i = n.args[0].slice.value
            assert i not in out, f"index {i} used twice"
            out[i] = ast.unparse(n).replace(f"ALL_CHECKS[{i}]", "ALL_CHECKS[_]")
    return out

pre, main, head = (src(r) for r in ("4000b6a4", "origin/main", "HEAD"))
Np, Nm, Nh = names(pre), names(main), names(head)
Up, Um, Uh = uses(pre), uses(main), uses(head)
print(f"len ALL_CHECKS: pre-merge branch {len(Np)}, origin/main {len(Nm)}, HEAD {len(Nh)}")
ok = True
def need(cond, msg):
    global ok
    ok &= bool(cond); print(("OK   " if cond else "FAIL ") + msg)
need(Nh[:len(Nm)] == Nm, "HEAD's ALL_CHECKS starts with main's list unchanged")
b165 = [i for i, s in enumerate(Np) if "#165" in s]
need(b165 == list(range(250, 267)), f"pre-merge #165 names sit at {b165[0]}..{b165[-1]} ({len(b165)})")
need(Np[:250] == Nm[:250], "pre-merge branch and main agree on names 0..249")
need(Nh[254:] == Np[250:], "HEAD names 254.. equal pre-merge names 250.. (the 17 #165 names, unchanged text)")
need(len(Nh) == len(Nm) + 17, "HEAD = main + 17 names")
need(all(Uh.get(i + 4) == Up[i] for i in range(250, 267) if i in Up),
     "each pre-merge check(ALL_CHECKS[i], ...) call equals HEAD's check(ALL_CHECKS[i+4], ...) call apart from the index")
need(sorted(i for i in Up if i >= 250) == list(range(250, 267)), "pre-merge used 250..266 once each")
need(sorted(i for i in Uh if i >= 254) == list(range(254, 271)), "HEAD uses 254..270 once each")
need(all(Uh.get(i) == Um[i] for i in Um), "every check() call main has is in HEAD unchanged at its index")
need(all(Uh[i] == Up[i] for i in Up if i < 250), "every pre-merge check() below 250 is unchanged in HEAD")
dyn = lambda t: sorted(ast.unparse(n) for n in ast.walk(ast.parse(t)) if isinstance(n, ast.Subscript)
                       and getattr(n.value, "id", None) == "ALL_CHECKS" and not isinstance(n.slice, ast.Constant))
need(dyn(head) == dyn(main) == dyn(pre), f"computed ALL_CHECKS[...] subscripts identical in main, pre-merge and HEAD ({len(dyn(head))})")
need(set(Uh) == set(Um) | {i + 4 for i in Up if i >= 250}, "HEAD's check indices = main's + the shifted #165 ones, nothing else")
for i in range(254, 271): print(f"  {i}: {Nh[i][:90]}")
print("RESULT", "PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
