#!/bin/sh
# rvf1: the source-level case on the merge commit's t_abx.py (before the swap) and on HEAD's, then swap.py (r1 coder)
# run on origin/main's t_abx.py compared with HEAD's. Restores the branch's file.
# Usage, from the worktree root: sh evidence/issues/307-harness-loopback-no-proxy/rvf1-coder/red.sh <merge commit>
H=stealth-check/t_abx.py
T=tests/test_it_proxy.py::test_no_harness_call_takes_the_default_proxy
run() {
  echo "=== $1"
  out=$(cd abx && uv run pytest -vv "$T" 2>&1); rc=$?
  echo "$out" | grep -E '^E  |passed|failed'
  echo "pytest exit=$rc"
  git checkout -- "$H"
}
echo "HEAD $(git rev-parse --short HEAD); merge $(git rev-parse --short "$1"); origin/main $(git rev-parse --short origin/main)"
echo "\$ grep -n 'urlopen(' of each t_abx.py"
echo "--- merge $1:"; git show "$1:$H" | grep -n 'urlopen('
echo "--- HEAD:"; grep -n 'urlopen(' "$H" || echo "(none)"
git show "$1:$H" > $H
run "merge commit $1 t_abx.py, before the swap (expect fail: 820, 847)"
run "HEAD t_abx.py, after the swap (expect pass)"
S=$(mktemp)
git show origin/main:$H > "$S"
echo "=== swap.py (r1-coder) on origin/main's t_abx.py, diffed with HEAD's"
python3 evidence/issues/307-harness-loopback-no-proxy/r1-coder/swap.py "$S"
diff "$S" "$H"; echo "diff exit=$?"
rm -f "$S"
git diff --quiet -- $H && echo "t_abx.py restored: git diff empty"
