#!/bin/sh
# Runs the new source-level case against four versions of stealth-check/t_abx.py, then restores the branch's file.
# Usage, from the worktree root: sh evidence/issues/307-harness-loopback-no-proxy/rf1-coder/red.sh
H=stealth-check/t_abx.py
T=tests/test_it_proxy.py::test_no_harness_call_takes_the_default_proxy
run() {
  echo "=== $1"
  out=$(cd abx && uv run pytest -vv "$T" 2>&1); rc=$?
  echo "$out" | grep -E '^E  |passed|failed'
  echo "pytest exit=$rc"
  git checkout -- "$H"
}
echo "HEAD $(git rev-parse --short HEAD); origin/main $(git rev-parse --short origin/main); PR #232 head $(git rev-parse --short origin/issue/146-closed-tab-opener)"
run "branch HEAD t_abx.py (expect pass)"
git show origin/main:$H > $H
run "origin/main t_abx.py, before the fix (expect fail: 24 urlopen, 3 connect)"
TREE=$(git merge-tree --write-tree HEAD origin/issue/146-closed-tab-opener | head -1)
echo "merge tree of HEAD and PR #232 head: $TREE"
git show "$TREE:$H" > $H
run "HEAD merged with PR #232 (issue/146-closed-tab-opener), t_abx.py merges cleanly (expect fail: its 2 urlopen)"
sed -i '' 's|devtools/page/{tid}", max_size=None, proxy=None)|devtools/page/{tid}", max_size=None)|' $H
git diff --stat -- $H
run "mutant: proxy=None dropped from crash_renderer's connect only (expect fail: that line)"
git diff --quiet -- $H && echo "t_abx.py restored: git diff empty"
