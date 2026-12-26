"""rf1 coder: which unit tests notice a check name written at two call sites, or at none, on main and on the branch.

The r1 verifier's six cases (r1-verifier/guard_mutations.py), plus the same edits made where a loop row or a helper call
carries the name. Each case copies t_abx.py and both name tests into a scratch tree laid out as the repo (abx/tests,
stealth-check), applies one edit, and runs pytest there.
usage: python3 guard_mutations.py <main t_abx.py> <branch t_abx.py> <branch abx/tests dir> <abx project> <scratch>"""
import ast
import shutil
import subprocess
import sys
from pathlib import Path

main_src, branch_src = Path(sys.argv[1]).read_text(), Path(sys.argv[2]).read_text()
tests, project, scratch = Path(sys.argv[3]), str(Path(sys.argv[4]).resolve()), Path(sys.argv[5])


def dup_statement(src, needle):
    """Insert a copy of the whole statement whose first line holds `needle` right after it: a second call site."""
    lines = src.splitlines(keepends=True)
    [st] = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Expr) and needle in lines[n.lineno - 1]]
    return "".join(lines[:st.end_lineno] + lines[st.lineno - 1:st.end_lineno] + lines[st.end_lineno:])


def replace_once(src, old, new):
    assert src.count(old) == 1, old
    return src.replace(old, new)


CASES = [
    ("main as committed", main_src),
    ("main + a second call site for ALL_CHECKS[4]", dup_statement(main_src, 'check(ALL_CHECKS[4], s.code == 0 and "Hidden deal"')),
    ("branch as committed", branch_src),
    ("branch + a second call site for 'snapshot: display:none honeypot not listed'",
     dup_statement(branch_src, 'check("snapshot: display:none honeypot not listed"')),
    ("branch, check(\"back\", ...) renamed check(\"bakc\", ...) (a typo in the call)",
     replace_once(branch_src, '    check("back", r.code == 0', '    check("bakc", r.code == 0')),
    ("branch, check(\"text\", ...) renamed check(\"back\", ...) (a copied call that keeps another name)",
     replace_once(branch_src, '    check("text", t.code == 0', '    check("back", t.code == 0')),
    ("branch + a second covered('modal.html', ...) call (a helper call that carries three names, copied)",
     dup_statement(branch_src, '    covered("modal.html", "Book tee times"')),
    ("branch, the third `refused` row carries the first row's name (a copied loop row that keeps another name)",
     replace_once(branch_src, '("type: into a read-only field refused, no click, no key, value unchanged (#164)",',
                  '("type: on a button refused before any click (`cannot type into <ref> (button)`), no click, no key "\n'
                  '                "(#164)",')),
    ("branch, a typo in a loop row's name ('cut emoji in the page text' -> 'cut emoji in the page txt')",
     replace_once(branch_src, '(("cut emoji in the page text: open', '(("cut emoji in the page txt: open')),
    ("branch, 'back' renamed in ALL_CHECKS alone (the list entry, not its call)",
     replace_once(branch_src, '\n    "back", "settle:', '\n    "go back", "settle:')),
]
for k, (label, src) in enumerate(CASES):
    d = scratch / f"case{k}"
    shutil.rmtree(d, ignore_errors=True)
    (d / "stealth-check").mkdir(parents=True)
    (d / "abx" / "tests").mkdir(parents=True)
    (d / "stealth-check" / "t_abx.py").write_text(src)
    for t in ("test_it_check_names.py", "test_it_check_ids.py"):
        shutil.copy(tests / t, d / "abx" / "tests" / t)
    p = subprocess.run(["uv", "run", "--project", project, "pytest", "-q", "-p", "no:cacheprovider", "--rootdir", ".",
                        "abx/tests"], capture_output=True, text=True, cwd=d)
    print(f"{label}: pytest exit {p.returncode}")
    out = p.stdout.splitlines()
    for ln in [ln for ln in out if ln.startswith("FAILED") or ln.startswith("E ") and ln[1:].strip()
               and "Use -v" not in ln] + out[-1:]:
        print("   ", ln)
