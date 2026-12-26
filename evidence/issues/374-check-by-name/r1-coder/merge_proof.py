"""#374 merge proof: two branches cut from one commit each append a name to ALL_CHECKS and add one check() call for
it, then both merge, the way a feature branch and main do.

Usage: python merge_proof.py <t_abx.py> <tests dir> <name|index>
  name:  each new call passes its name as text (the branch's convention)
  index: each new call reads ALL_CHECKS[len(ALL_CHECKS)] (main's convention: the index its name had when written)

Builds a throwaway git repo holding the given t_abx.py and the unit tests that read it, commits branch X (a name and
a check() call before `check_focus(launch_end)`) and branch Y (a name and a call before `fail_unreported()`), merges
both, resolves a conflict inside ALL_CHECKS by keeping both sides' lines (git merge-file --union), then reports: the
conflict, every line of either branch the merge removed or changed, which name each new call reads, and the unit
tests on the merged file.
"""
import ast
import subprocess
import sys
import tempfile
from pathlib import Path

harness, tests, mode = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3]
T = "stealth-check/t_abx.py"
src = harness.read_text(encoding="utf-8")
n_names = len(next(n.value for n in ast.parse(src).body if isinstance(n, ast.Assign)
                   and getattr(n.targets[0], "id", None) == "ALL_CHECKS").elts)


def sh(*a, cwd, check=True):
    r = subprocess.run(a, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        sys.exit(f"{' '.join(a)} -> {r.returncode}\n{r.stdout}{r.stderr}")
    return r


def add_check(text, tag, anchor):
    name = f"merge proof: {tag}"
    head, tail = text.split("\n]\n", 1)
    text = f'{head}\n    "{name}",\n]\n{tail}'
    arg = f'"{name}"' if mode == "name" else f"ALL_CHECKS[{n_names}]"
    assert text.count(anchor) == 1
    return text.replace(anchor, f'    check({arg}, True, "", "#374 merge proof")\n{anchor}')


with tempfile.TemporaryDirectory() as d:
    (Path(d) / "stealth-check").mkdir()
    (Path(d) / "abx" / "tests").mkdir(parents=True)
    (Path(d) / T).write_text(src, encoding="utf-8")
    for t in ("test_it_check_names.py", "test_it_check_ids.py"):
        (Path(d) / "abx" / "tests" / t).write_text((tests / t).read_text())
    sh("git", "init", "-q", "-b", "base", cwd=d)
    sh("git", "add", "-A", cwd=d)
    sh("git", "-c", "user.name=proof", "-c", "user.email=proof@localhost", "commit", "-qm", "base", cwd=d)
    for br, tag, anchor in (("x", "X", "    check_focus(launch_end)\n"), ("y", "Y", "    fail_unreported()\n")):
        sh("git", "checkout", "-qb", br, "base", cwd=d)
        (Path(d) / T).write_text(add_check(src, tag, anchor), encoding="utf-8")
        sh("git", "-c", "user.name=proof", "-c", "user.email=proof@localhost", "commit", "-qam", tag, cwd=d)
        added = [ln[1:] for ln in sh("git", "diff", "-U0", "base", br, "--", T, cwd=d).stdout.splitlines()
                 if ln.startswith("+") and not ln.startswith("+++")]
        print(f"branch {br} adds: {added}")
    sh("git", "checkout", "-qb", "merged", "x", cwd=d)
    m = sh("git", "-c", "user.name=proof", "-c", "user.email=proof@localhost", "merge", "-q", "--no-edit", "y",
           cwd=d, check=False)
    if m.returncode:
        conflict = sh("git", "diff", cwd=d).stdout.splitlines()
        hunk = [ln for ln in conflict if ln.startswith("@@@")]
        start = next(i for i, ln in enumerate(conflict) if "<<<<<<<" in ln)
        end = next(i for i, ln in enumerate(conflict) if ">>>>>>>" in ln)
        print(f"merge of y into x: CONFLICT {hunk}\n  " + "\n  ".join(conflict[start - 1:end + 2]))
        for stage, f in ((1, "base"), (2, "ours"), (3, "theirs")):
            (Path(d) / f).write_text(sh("git", "show", f":{stage}:{T}", cwd=d).stdout, encoding="utf-8")
        sh("git", "merge-file", "--union", "ours", "base", "theirs", cwd=d)
        (Path(d) / T).write_text((Path(d) / "ours").read_text(encoding="utf-8"), encoding="utf-8")
        sh("git", "add", T, cwd=d)
        sh("git", "-c", "user.name=proof", "-c", "user.email=proof@localhost", "commit", "-qm", "merge y", cwd=d)
        print("resolved with git merge-file --union (both sides' lines kept)")
    else:
        print("merge of y into x: clean")
    for br in ("x", "y"):
        gone = [ln for ln in sh("git", "diff", "-U0", br, "merged", "--", T, cwd=d).stdout.splitlines()
                if ln.startswith("-") and not ln.startswith("---")]
        print(f"lines of branch {br} that the merge removed or changed: {gone}")
    tree = ast.parse((Path(d) / T).read_text(encoding="utf-8"))
    names = [e.value for e in next(n.value for n in tree.body if isinstance(n, ast.Assign)
                                   and getattr(n.targets[0], "id", None) == "ALL_CHECKS").elts]
    print(f"merged ALL_CHECKS ends with {names[-2:]} (indexes {len(names) - 2}, {len(names) - 1})")
    reads = {}
    for c in sorted((c for c in ast.walk(tree) if isinstance(c, ast.Call) and getattr(c.func, "id", None) == "check"
                     and "#374 merge proof" in ast.dump(c)), key=lambda c: c.lineno):
        a = c.args[0]
        read = a.value if isinstance(a, ast.Constant) else names[a.slice.value]
        reads[read] = reads.get(read, 0) + 1
        print(f"merged line {c.lineno}: check({ast.unparse(a)}, ...) reports {read!r}")
    print(f"reports per new name: {[(n, reads.get(n, 0)) for n in names[-2:]]}")
    p = sh("uv", "run", "--project", str(tests.parents[1] / "abx"), "pytest", "-q", "-p", "no:cacheprovider",
           "abx/tests", cwd=d, check=False)
    print(f"unit tests on the merged file (test_it_check_names.py, test_it_check_ids.py): exit {p.returncode}")
    print("  " + "\n  ".join(ln for ln in p.stdout.splitlines() if ln.startswith(("FAILED", "E   ", "=")) or "passed" in ln))
