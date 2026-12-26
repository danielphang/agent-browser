"""For each function in t_abx.py, map every literal ALL_CHECKS[n] it uses to that check's text.
Compare the merged file against the branch before the merge and against origin/main: each function
must see the same texts in the same order, and the merged ALL_CHECKS must be main's list plus the branch's added entries."""
import ast, re, subprocess, sys
def load(src):
    t = ast.parse(src)
    checks = None
    for node in t.body:
        if isinstance(node, ast.Assign) and any(getattr(x, "id", None) == "ALL_CHECKS" for x in node.targets):
            checks = ast.literal_eval(node.value)
    uses = {}
    for node in t.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            seg = ast.get_source_segment(src, node)
            idx = [int(i) for i in re.findall(r"ALL_CHECKS\[(\d+)\]", seg)]
            if idx:
                uses[node.name] = [checks[i] for i in idx]
    return checks, uses
show = lambda rev: subprocess.run(["git", "show", f"{rev}:stealth-check/t_abx.py"], capture_output=True, text=True, check=True).stdout
branch_c, branch_u = load(show(sys.argv[1]))
main_c, main_u = load(show(sys.argv[2]))
merged_c, merged_u = load(open("stealth-check/t_abx.py").read())
ok = True
print(f"len ALL_CHECKS: branch {len(branch_c)}, main {len(main_c)}, merged {len(merged_c)}")
added_branch = [c for c in branch_c if c not in main_c]
added_main = [c for c in main_c if c not in branch_c]
print(f"entries only on branch: {len(added_branch)}, only on main: {len(added_main)}")
want = main_c + added_branch
print("merged list == main's list + branch's added entries:", merged_c == want); ok &= merged_c == want
for name in sorted(set(branch_u) | set(main_u) | set(merged_u)):
    ref = branch_u.get(name) if name in branch_u and (name not in main_u or branch_u[name] != main_u[name]) else main_u.get(name)
    same = merged_u.get(name) == ref
    if not same or name in ("check_clipped", "check_press") or name not in main_u or name not in branch_u:
        print(f"{name}: {len(merged_u.get(name) or [])} literal refs, same texts as {'branch' if ref is branch_u.get(name) else 'main'}: {same}")
    ok &= same
print("ALL OK" if ok else "MISMATCH"); sys.exit(0 if ok else 1)
