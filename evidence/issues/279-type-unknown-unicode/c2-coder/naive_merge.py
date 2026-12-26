"""Builds the naive keep-both resolution of the ALL_CHECKS conflict (#279's name where the branch had it, ahead of
main's #280 name) in a scratch tree beside the two check-site tests, then runs them there and on the real tree.
Usage: python3 -I naive_merge.py <worktree> <scratch dir>"""
import ast
import shutil
import subprocess
import sys
from pathlib import Path

wt, scratch = Path(sys.argv[1]), Path(sys.argv[2])
NAME = "type: emoji and symbols newer than Python's Unicode tables land as trusted insertText, keydowns with no key (#279)"
ANCHOR = "    \"frames: click on a role=presentation iframe's button lands in that frame, trusted (#278)\",\n"
src = (wt / "stealth-check/t_abx.py").read_text()
entry = f'    "{NAME}",\n'
assert src.count(entry) == 1 and src.count(ANCHOR) == 1, "entry or anchor not found once"
naive = src.replace(entry, "").replace(ANCHOR, ANCHOR + entry)


def names(text):
    tree = ast.parse(text)
    return next(ast.literal_eval(n.value) for n in tree.body
                if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")


for label, text in (("real merge", src), ("naive merge", naive)):
    n = names(text)
    print(f"{label}: len(ALL_CHECKS)={len(n)} index of #279 name={n.index(NAME)} ALL_CHECKS[186]={n[186][:70]!r}")
root = scratch / "naive"
shutil.rmtree(root, ignore_errors=True)
(root / "abx/tests").mkdir(parents=True)
(root / "stealth-check").mkdir()
(root / "stealth-check/t_abx.py").write_text(naive)
tests = ["test_it_check_ids.py", "test_it_check_sites.py"]
for t in tests:
    shutil.copy(wt / "abx/tests" / t, root / "abx/tests" / t)
for label, base in (("real merge", wt), ("naive merge", root)):
    cmd = ["uv", "run", "--project", str(wt / "abx"), "pytest", "-q", "-p", "no:cacheprovider", "--rootdir", str(base),
           *[str(base / "abx/tests" / t) for t in tests]]
    print(f"\n$ ({label}) {' '.join(cmd)}", flush=True)
    rc = subprocess.run(cmd).returncode
    print(f"exit={rc}", flush=True)
