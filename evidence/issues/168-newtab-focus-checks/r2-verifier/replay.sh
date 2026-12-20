#!/bin/bash
# usage: replay.sh <tree root> <label> ; runs r1-coder/replay.py (unchanged copy) on the #106 r2-verifier recorded run, plain and --left 0/1/2
D=$1; W=/Users/dphang/dev/agent-browser-wt/issue-168
R=evidence/issues/168-newtab-focus-checks/r1-coder/replay.py
T=$W/evidence/issues/106-close-tab-opener/r2-verifier/it-branch-run/transcript.txt
echo "# $2"
for left in "" 0 1 2; do
  args=($T); [ -n "$left" ] && args+=(--left $left)
  echo "\$ uv run --project abx python $R <#106 r2-verifier transcript> ${left:+--left $left}"
  (cd "$D" && uv run -q --project abx python $R "${args[@]}" 2>&1); echo "[exit $?]"; echo
done
