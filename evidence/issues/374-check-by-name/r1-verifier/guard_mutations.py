"""r1 verifier: which unit tests notice a second check() call that reports an existing name, on main and on the branch.

Each case copies t_abx.py and both name tests (test_it_check_names.py from the branch, test_it_check_ids.py) into a
scratch tree laid out as the repo (abx/tests, stealth-check), applies one edit, and runs pytest there.
usage: python3 guard_mutations.py <main t_abx.py> <branch t_abx.py> <branch abx/tests dir> <abx project> <scratch>"""
import shutil, subprocess, sys
from pathlib import Path

main_src, branch_src = Path(sys.argv[1]).read_text(), Path(sys.argv[2]).read_text()
tests, project, scratch = Path(sys.argv[3]), sys.argv[4], Path(sys.argv[5])

def dup_line(src, needle):
    """Insert a copy of the whole statement whose first line holds `needle` right after it: a second call site."""
    import ast
    lines = src.splitlines(keepends=True)
    [st] = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Expr) and needle in lines[n.lineno - 1]]
    return "".join(lines[:st.end_lineno] + lines[st.lineno - 1:st.end_lineno] + lines[st.end_lineno:])

def rename_call(src, old, new):
    assert src.count(old) == 1, old
    return src.replace(old, new)

CASES = [
    ("main as committed", main_src),
    ("main + a second call site for ALL_CHECKS[4]", dup_line(main_src, 'check(ALL_CHECKS[4], s.code == 0 and "Hidden deal"')),
    ("branch as committed", branch_src),
    ("branch + a second call site for 'snapshot: display:none honeypot not listed'",
     dup_line(branch_src, 'check("snapshot: display:none honeypot not listed"')),
    ("branch, check(\"back\", ...) renamed check(\"bakc\", ...) (a typo in the call)",
     rename_call(branch_src, '    check("back", r.code == 0', '    check("bakc", r.code == 0')),
    ("branch, check(\"text\", ...) renamed check(\"back\", ...) (a copied call that keeps another name)",
     rename_call(branch_src, '    check("text", t.code == 0', '    check("back", t.code == 0')),
]
rc = 0
for label, src in CASES:
    d = scratch / f"case{CASES.index((label, src))}"
    shutil.rmtree(d, ignore_errors=True)
    (d / "stealth-check").mkdir(parents=True)
    (d / "abx" / "tests").mkdir(parents=True)
    (d / "stealth-check" / "t_abx.py").write_text(src)
    for t in ("test_it_check_names.py", "test_it_check_ids.py"):
        shutil.copy(tests / t, d / "abx" / "tests" / t)
    p = subprocess.run(["uv", "run", "--project", project, "pytest", "-q", "-p", "no:cacheprovider", "--rootdir", str(d),
                        str(d / "abx" / "tests")], capture_output=True, text=True)
    failed = [ln for ln in p.stdout.splitlines() if ln.startswith("FAILED")]
    print(f"{label}: pytest exit {p.returncode}")
    for ln in failed + p.stdout.strip().splitlines()[-1:]:
        print("   ", ln)
