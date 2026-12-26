"""r1 verifier: the issue's Done-when with a real `git merge`.

Base commit = the given t_abx.py. Branch X appends "merge proof: X" to ALL_CHECKS and adds one check() call after the
`back` check; branch Y appends "merge proof: Y" and adds one check() call after the display:none honeypot check, about
260 lines away. `name` mode writes the call as on this PR (the name as text); `index` mode as on main (the index the
name has on that branch). Y is merged into X with git; a conflict confined to ALL_CHECKS is resolved by keeping both
sides' lines. Then: which check() lines git changed, which name each new call reports, and the two name tests on the
merged tree.
usage: python3 merge_git.py <t_abx.py> <branch abx/tests dir> <abx project> <scratch dir> name|index"""
import ast, re, shutil, subprocess, sys
from pathlib import Path

src, tests, project, scratch, mode = Path(sys.argv[1]).read_text(), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]), sys.argv[5]

def git(*a, check=True):
    p = subprocess.run(["git", "-C", str(scratch), *a], capture_output=True, text=True)
    if check and p.returncode:
        raise SystemExit(f"git {a} -> {p.returncode}\n{p.stdout}{p.stderr}")
    return p

def names_of(text):
    t = ast.parse(text)
    node = next(n.value for n in t.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
    return t, node, [e.value for e in node.elts]

def reported_name(call, names):
    a = call.args[0]
    if isinstance(a, ast.Constant):
        return a.value
    if isinstance(a, ast.Subscript) and getattr(a.value, "id", None) == "ALL_CHECKS" and isinstance(a.slice, ast.Constant):
        return names[a.slice.value] if a.slice.value < len(names) else f"<IndexError [{a.slice.value}]>"
    return None

def add(text, label, after_name):
    """Append `merge proof: <label>` to ALL_CHECKS and add a check() call after the statement that reports after_name."""
    tree, node, names = names_of(text)
    lines = text.splitlines(keepends=True)
    new = f"merge proof: {label}"
    arg = f'"{new}"' if mode == "name" else f"ALL_CHECKS[{len(names)}]"
    st = next(s for s in ast.walk(tree) if isinstance(s, ast.Expr) and isinstance(s.value, ast.Call)
              and getattr(s.value.func, "id", None) == "check" and s.value.args and reported_name(s.value, names) == after_name)
    indent = re.match(r"\s*", lines[st.lineno - 1]).group(0)
    call = f'{indent}check({arg}, True, "", "#374 merge proof")\n'
    end = node.end_lineno - 1                      # the line holding the closing ]
    assert lines[end].strip() == "]", lines[end]
    out = lines[:end] + [f'    "{new}",\n'] + lines[end:st.end_lineno] + [call] + lines[st.end_lineno:]
    print(f"branch {label.lower()} adds: {[f'    \"{new}\",', call.rstrip()]}")
    return "".join(out), call.strip()

shutil.rmtree(scratch, ignore_errors=True)
(scratch / "stealth-check").mkdir(parents=True)
(scratch / "abx" / "tests").mkdir(parents=True)
for t in ("test_it_check_names.py", "test_it_check_ids.py"):
    shutil.copy(tests / t, scratch / "abx" / "tests" / t)
f = scratch / "stealth-check" / "t_abx.py"
f.write_text(src)
git("init", "-q", "-b", "base"); git("add", "-A")
git("-c", "user.name=v", "-c", "user.email=v@x", "commit", "-qm", "base")
xs, xcall = add(src, "X", "back")
git("checkout", "-qb", "x"); f.write_text(xs); git("-c", "user.name=v", "-c", "user.email=v@x", "commit", "-qam", "x")
git("checkout", "-q", "base")
ys, ycall = add(src, "Y", "snapshot: display:none honeypot not listed")
git("checkout", "-qb", "y"); f.write_text(ys); git("-c", "user.name=v", "-c", "user.email=v@x", "commit", "-qam", "y")
git("checkout", "-q", "x")
m = git("-c", "user.name=v", "-c", "user.email=v@x", "merge", "--no-edit", "y", check=False)
print(f"$ git merge y (into x): exit {m.returncode}")
print("  " + "\n  ".join((m.stdout + m.stderr).strip().splitlines()))
merged = f.read_text()
blocks = re.findall(r"<<<<<<< .*?\n(.*?)=======\n(.*?)>>>>>>> .*?\n", merged, re.S)
print(f"conflict blocks: {len(blocks)}")
for ours, theirs in blocks:
    print(f"  ours={ours.splitlines()} theirs={theirs.splitlines()}")
if blocks:
    _, alln, _ = names_of(src)
    lines = merged.splitlines(keepends=True)
    in_list = all(any(l.strip() == '"merge proof: X",' or l.strip() == '"merge proof: Y",' for l in o.splitlines(keepends=True)) for o, _ in blocks)
    print(f"every conflict is the two appended ALL_CHECKS names: {in_list}")
    merged = re.sub(r"<<<<<<< .*?\n(.*?)=======\n(.*?)>>>>>>> .*?\n", r"\1\2", merged, flags=re.S)
    f.write_text(merged)
    git("-c", "user.name=v", "-c", "user.email=v@x", "commit", "-qam", "merge y, both sides kept")
print("check() lines that differ between x and the merge (only y's new call expected):",
      [l for l in git("diff", "x~0^1", "HEAD", "--", "stealth-check/t_abx.py").stdout.splitlines()
       if l[:1] in "+-" and "check(" in l and not l.startswith(("+++", "---"))])
print("check() lines that differ between y and the merge (only x's new call expected):",
      [l for l in git("diff", "y", "HEAD", "--", "stealth-check/t_abx.py").stdout.splitlines()
       if l[:1] in "+-" and "check(" in l and not l.startswith(("+++", "---"))])
print(f"x's call unchanged in the merge: {xcall in merged}; y's call unchanged: {ycall in merged}")
tree, _, names = names_of(merged)
print(f"merged ALL_CHECKS ends with {names[-2:]} (indexes {len(names) - 2}, {len(names) - 1})")
calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "check" and n.args]
for c in sorted(calls, key=lambda c: c.lineno):
    if "#374 merge proof" in ast.unparse(c):
        print(f"merged line {c.lineno}: {ast.unparse(c.args[0])} reports {reported_name(c, names)!r}")
from collections import Counter
cnt = Counter(reported_name(c, names) for c in calls)
print("check() call sites per new name:", [(n, cnt[n]) for n in names[-2:]])
p = subprocess.run(["uv", "run", "--project", project, "pytest", "-q", "-p", "no:cacheprovider", "--rootdir", str(scratch),
                    str(scratch / "abx" / "tests")], capture_output=True, text=True)
print(f"name tests on the merged tree: pytest exit {p.returncode}")
for ln in [l for l in p.stdout.splitlines() if l.startswith("FAILED")] + p.stdout.strip().splitlines()[-1:]:
    print("   ", ln.replace(str(scratch), "<scratch>"))
