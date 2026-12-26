"""r2 verifier, #374: do the rf1 name tests catch the r1 findings (V374-1, V374-2), and does main catch the same edits?

Each case copies a side's name tests and its stealth-check/t_abx.py into a scratch tree, applies one text edit to
t_abx.py, and runs pytest on the copied tests (they read ../../stealth-check/t_abx.py from their own folder).
usage: python3 guard_mutations.py <repo> <scratch dir>   (run with `uv run --project abx`)"""
import re, shutil, subprocess, sys
from pathlib import Path

repo, scratch = Path(sys.argv[1]), Path(sys.argv[2])
git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, check=True).stdout
SIDES = {
    "branch": ("HEAD", ["test_it_check_ids.py", "test_it_check_names.py"]),
    "main": ("origin/main", ["test_it_check_ids.py"]),  # main has no test_it_check_names.py
}


def once(old, new):
    def edit(src):
        assert src.count(old) == 1, (old, src.count(old))
        return src.replace(old, new)
    return edit


def add_after(anchor, extra):
    return lambda src: once(anchor, anchor + extra)(src)


B_HONEYPOT = '    check("snapshot: display:none honeypot not listed",\n'
CASES = [
    ("branch", "unchanged", lambda s: s, "pass"),
    # V374-1: a second call site for an existing name
    ("branch", "V374-1: a second check() call for 'snapshot: display:none honeypot not listed'",
     add_after("def fail_unreported():\n", '    check("snapshot: display:none honeypot not listed", True)\n'), "fail"),
    # V374-2: names that are also abx command words
    ("branch", 'V374-2: check("back", ...) misspelled check("bakc", ...)', once('check("back",', 'check("bakc",'), "fail"),
    ("branch", 'V374-2: check("text", ...) renamed check("back", ...) (copied call keeps another name)',
     once('check("text",', 'check("back",'), "fail"),
    ("branch", 'V374-2: check("screenshot", ...) misspelled check("screenshto", ...)',
     once('check("screenshot",', 'check("screenshto",'), "fail"),
    # fix-wave diff probes (C374-4 limit): any tuple element counts as a call site
    ("branch", "probe: an unrelated tuple holding the command word 'back' (false alarm expected, loud)",
     add_after("def fail_unreported():\n", '    _cmd = ("back", "--x")\n'), "fail"),
    ("branch", "probe: check('text') call removed, 'text' left only in an unrelated tuple (silent gap expected)",
     lambda s: add_after("def fail_unreported():\n", '    _cmd = ("text", "--x")\n')(
         re.sub(r'    check\("text", [^\n]*\n', "", s, count=1)), "pass"),
    ("branch", "probe: ALL_CHECKS written as a tuple instead of a list",
     lambda s: once(s[s.index("ALL_CHECKS = ["):s.index("]\n", s.index("ALL_CHECKS = ["))+2],
                    "ALL_CHECKS = (" + s[s.index("ALL_CHECKS = [")+14:s.index("]\n", s.index("ALL_CHECKS = ["))] + ")\n")(s),
     "fail"),
    ("main", "unchanged", lambda s: s, "pass"),
    ("main", "V374-1 on main: a second check() call for ALL_CHECKS[4] ('snapshot: display:none honeypot not listed')",
     add_after("def fail_unreported():\n", "    check(ALL_CHECKS[4], True)\n"), "fail"),
    ("main", "V374-2 analogue on main: the 'text' call reads ALL_CHECKS[28] -> the 'back' name's index",
     lambda s: once("check(ALL_CHECKS[28], t.code == 0", "check(ALL_CHECKS[{}], t.code == 0".format(
         _index(s, "back")))(s), "fail"),
]


def _index(src, name):
    import ast
    t = ast.parse(src)
    n = next(n for n in t.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
    return [e.value for e in n.value.elts].index(name)


ok_all = True
for i, (side, label, edit, want) in enumerate(CASES):
    rev, tests = SIDES[side]
    root = scratch / f"case{i}"
    shutil.rmtree(root, ignore_errors=True)
    (root / "abx" / "tests").mkdir(parents=True)
    (root / "stealth-check").mkdir()
    for t in tests:
        (root / "abx" / "tests" / t).write_text(git("show", f"{rev}:abx/tests/{t}"))
    (root / "stealth-check" / "t_abx.py").write_text(edit(git("show", f"{rev}:stealth-check/t_abx.py")))
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--rootdir", str(root),
                        *[str(root / "abx" / "tests" / t) for t in tests]], capture_output=True, text=True)
    got = "pass" if r.returncode == 0 else "fail"
    ok_all &= got == want
    print(f"{side} {git('rev-parse', '--short', rev).strip()}, {label}: pytest exit {r.returncode} "
          f"(expected {want}) {'OK' if got == want else 'UNEXPECTED'}")
    for line in r.stdout.splitlines():
        if line.startswith("FAILED"):
            print("    " + line.replace(str(root), "<case>"))
print(f"all cases as expected: {ok_all}")
