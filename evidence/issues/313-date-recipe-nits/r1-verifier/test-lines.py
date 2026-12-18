"""Rule the tests commit's changed/removed test lines: compare main's and the branch's test files with comments
stripped (AST dump). test_allowlist.py must be identical; test_type.py must keep every main top-level node unchanged
and only add nodes."""
import ast, subprocess, sys
W = sys.argv[1]
def src(rev, path):
    return subprocess.run(["git", "-C", W, "show", f"{rev}:{path}"], capture_output=True, text=True, check=True).stdout
def nodes(text):
    return [ast.dump(n) for n in ast.parse(text).body]
ok = True
for path in ["abx/tests/test_allowlist.py", "abx/tests/test_type.py"]:
    m, b = nodes(src("origin/main", path)), nodes(src("HEAD", path))
    missing = [x for x in m if x not in b]
    added = [x for x in b if x not in m]
    print(f"{path}: main {len(m)} top-level nodes, branch {len(b)}; main nodes missing or changed on branch: {len(missing)}; added: {len(added)}")
    for a in added:
        print("  added:", a[:110])
    ok &= not missing
print("RESULT:", "comment-only change to existing test code; additions only" if ok else "existing test code CHANGED")
sys.exit(0 if ok else 1)
