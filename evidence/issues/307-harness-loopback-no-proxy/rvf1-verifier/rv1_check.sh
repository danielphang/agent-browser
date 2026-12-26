#!/bin/bash
# #307 rvf1 verifier: re-check finding RV1 at HEAD. Run from the worktree root.
#  1. every urlopen( / connect( in HEAD's t_abx.py, and the two #232 call sites in check_self_close
#  2. test_no_harness_call_takes_the_default_proxy on the merge commit's t_abx.py (expect fail at 820, 847) and on HEAD's,
#     each in a scratch tree
#  3. DECISIONS.md keeps both sides: every line of origin/main's file and of the branch's pre-merge file (ea62ccd2)
#     appears in HEAD's, in order; no conflict markers
#  4. the merge's conflict resolution touches no test line (remerge-diff limited to the test paths)
set -u
H=stealth-check/t_abx.py
T=tests/test_it_proxy.py::test_no_harness_call_takes_the_default_proxy
MERGE=1f337dd9 PRE=ea62ccd2
echo "HEAD $(git rev-parse --short HEAD); merge $MERGE; branch before merge $PRE; origin/main $(git rev-parse --short origin/main)"
echo; echo "=== 1. \$ grep -n 'urllib.request.urlopen(\|urlopen(' $H   (HEAD)"
grep -n 'urlopen(' "$H" || echo "(no match)"
echo "\$ grep -n 'connect(' $H"; grep -n 'connect(' "$H"
echo "\$ sed -n '819,822p;846,849p' $H"; sed -n '819,822p;846,849p' "$H"
echo "\$ grep -n '^DIRECT' $H"; grep -n '^DIRECT' "$H"
echo; echo "=== 2. source-level case"
# Runs in a scratch tree (test file + that revision's t_abx.py), so the worktree's t_abx.py is never rewritten while
# an integration run uses it. Same test file, same venv (abx/.venv).
PY=$PWD/abx/.venv/bin/python
for rev in $MERGE HEAD; do
  S=$(mktemp -d); mkdir -p "$S/abx/tests" "$S/stealth-check"
  git show "HEAD:abx/tests/test_it_proxy.py" > "$S/abx/tests/test_it_proxy.py"
  git show "$rev:$H" > "$S/$H"
  echo "--- t_abx.py from $rev (scratch tree $S)"
  out=$(cd "$S/abx" && "$PY" -m pytest -p no:cacheprovider -vv "$T" 2>&1); rc=$?
  echo "$out" | grep -E '^E  |passed|failed'
  echo "pytest exit=$rc"
  rm -rf "$S"
done
echo; echo "=== 3. DECISIONS.md keeps both sides"
python3 - "$PRE" <<'PY'
import subprocess, sys
def lines(rev): return subprocess.run(["git", "show", f"{rev}:DECISIONS.md"], capture_output=True, text=True, check=True).stdout.splitlines()
head = lines("HEAD")
def in_order(sub, sup):
    it = iter(sup); missing = [l for l in sub if not any(l == x for x in it)]
    return missing
for label, rev in (("origin/main", "origin/main"), ("branch before merge", sys.argv[1])):
    src = lines(rev)
    miss = in_order(src, head)
    print(f"{label}: {len(src)} lines; missing from HEAD (in order): {len(miss)}")
    for l in miss[:10]: print("   ", l[:150])
markers = [i + 1 for i, l in enumerate(head) if l.startswith(("<<<<<<<", "=======", ">>>>>>>"))]
print(f"HEAD DECISIONS.md: {len(head)} lines; conflict-marker lines: {markers}")
PY
echo; echo "=== 4. \$ git show --remerge-diff $MERGE -- abx/tests $H"
git show --remerge-diff --format='commit %h' "$MERGE" -- abx/tests "$H"
echo "(end; only the commit line above means the resolution changed no test line)"
