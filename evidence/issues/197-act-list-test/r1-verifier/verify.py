"""#197 verifier r1: run abx/tests/test_skill_act_list.py (taken from the tests commit, not the working tree) against
copies of the repo, one per case, each with at most one edit. Independent of r1-coder/mutate.sh: different cases,
different edit points, and the test file comes from git, so an uncommitted edit cannot leak in.

Usage: python3 verify.py <repo> <empty-work-dir> [case ...]
Each case prints the rev, the unified diff of its edit, where abx.cli was imported from, the pytest output and exit.
"""
import difflib
import re
import subprocess
import sys
from pathlib import Path

TEST = "abx/tests/test_skill_act_list.py"
TESTS_COMMIT = "b8ea805d"
SKILL = "skills/browser/SKILL.md"
CLI = "abx/abx/cli.py"
WAIT_LINE = '    s = sub.add_parser("wait", help="wait until the page text contains a string")\n'


def sub_once(pattern, repl, text):
    out, n = re.subn(pattern, repl, text, count=1, flags=re.M)
    assert n == 1, f"edit did not apply: {pattern!r}"
    return out


# case -> (rev, file to edit or None, edit fn, expected pytest outcome)
CASES = {
    "branch-head": ("HEAD", None, None, "pass"),
    "main": ("origin/main", None, None, "pass"),
    "b4c1679-drift": ("b4c1679", None, None, "fail"),
    "drop-last-name": ("HEAD", SKILL, lambda t: sub_once(r"(Every act command \(`[^`]*) back`", r"\1`", t), "fail"),
    "doc-names-non-act": ("HEAD", SKILL, lambda t: sub_once(r"(Every act command \(`[^`]*)back`", r"\1back wait`", t), "fail"),
    "new-act-after-wait": ("HEAD", CLI, lambda t: t.replace(
        WAIT_LINE, '    sub.add_parser("reload", help="reload", parents=[act])\n' + WAIT_LINE, 1) if WAIT_LINE in t
        else sys.exit("wait line not found"), "fail"),
    "new-act-documented": ("HEAD", (CLI, SKILL), None, "pass"),
    "alias-on-act": ("HEAD", (CLI, SKILL), None, "probe"),
    "non-act-gains-dialog": ("HEAD", CLI, lambda t: sub_once(
        r'^(    sub\.add_parser\("text", help="visible text of the page"\))',
        r'\1.add_argument("--dialog")\n    sub.add_parser("text-x", help="x")', t), "probe"),
    "second-list-sentence": ("HEAD", SKILL, lambda t: t + "\nEvery act command (`open click`) is stale here.\n", "probe"),
}


def edit_multi(case, files):
    cli, skill = (f.read_text() for f in files)
    if case == "new-act-documented":
        cli = cli.replace(WAIT_LINE, '    sub.add_parser("reload", help="reload", parents=[act])\n' + WAIT_LINE, 1)
        skill = sub_once(r"(Every act command \(`[^`]*)back`", r"\1back reload`", skill)
    else:  # alias-on-act: an act command with an alias, documented by its main name only
        cli = sub_once(r'sub\.add_parser\("back", help="go back one page", parents=\[act\]\)',
                       'sub.add_parser("back", aliases=["prev"], help="go back one page", parents=[act])', cli)
    for f, t in zip(files, (cli, skill)):
        f.write_text(t)


def run(repo, work, case):
    rev, target, fn, expect = CASES[case]
    d = Path(work) / case
    d.mkdir(parents=True)
    sha = subprocess.run(["git", "-C", repo, "rev-parse", "--short", rev], capture_output=True, text=True).stdout.strip()
    print(f"== case {case}: git archive {rev} ({sha}) abx skills + {TEST} from {TESTS_COMMIT}; expected: {expect}")
    tar = subprocess.run(["git", "-C", repo, "archive", rev, "abx", "skills"], capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(d)], input=tar, check=True)
    (d / TEST).write_bytes(subprocess.run(["git", "-C", repo, "show", f"{TESTS_COMMIT}:{TEST}"],
                                          capture_output=True, check=True).stdout)
    targets = target if isinstance(target, tuple) else (target,) if target else ()
    before = {t: (d / t).read_text() for t in targets}
    if isinstance(target, tuple):
        edit_multi(case, [d / t for t in target])
    elif target:
        (d / target).write_text(fn((d / target).read_text()))
    for t in targets:
        sys.stdout.writelines(difflib.unified_diff(before[t].splitlines(True), (d / t).read_text().splitlines(True),
                                                   f"{rev}:{t}", f"edited:{t}", n=1))
    sys.stdout.flush()
    p = subprocess.run(["uv", "run", "-q", "--project", str(d / "abx"), "python", "-c",
                        "import abx.cli; print('abx.cli from:', abx.cli.__file__)"], capture_output=True, text=True,
                       cwd=d / "abx")
    print(p.stdout + p.stderr, end="")
    p = subprocess.run(["uv", "run", "-q", "--project", str(d / "abx"), "pytest", "-q", "-p", "no:cacheprovider",
                        "tests/test_skill_act_list.py"], capture_output=True, text=True, cwd=d / "abx")
    print(p.stdout + p.stderr, end="")
    got = "pass" if p.returncode == 0 else "fail"
    print(f"exit={p.returncode} result={got} expected={expect} {'OK' if expect in (got, 'probe') else 'MISMATCH'}\n")
    return expect in (got, "probe")


if __name__ == "__main__":
    repo, work, *names = sys.argv[1:]
    ok = all([run(repo, work, n) for n in (names or CASES)])
    print("ALL-AS-EXPECTED" if ok else "SOME-MISMATCH")
    sys.exit(0 if ok else 1)
