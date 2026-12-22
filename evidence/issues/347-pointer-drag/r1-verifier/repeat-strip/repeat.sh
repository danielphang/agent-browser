#!/bin/zsh
# Repeat t_abx.py's check_strip alone 3 times on lane A's ports (CDP 9335, web 8771), as the flake rule asks for a FAIL
# the diff does not explain. Uses the r1 coder's run_check.py (t_abx's own server, Chrome and helpers).
# Usage: repeat.sh <worktree> <scratch dir>
set -u
wt=$1 scratch=$2
out=$wt/evidence/issues/347-pointer-drag/r1-verifier/repeat-strip
for i in 1 2 3; do
  lsappinfo info -only bundleid "$(lsappinfo front)" > $out/screen-state-$i.txt
  sysctl -n vm.loadavg > $out/loadavg-$i.txt
  {
    echo "\$ ABX_IT_CDP_PORT=9335 ABX_IT_WEB_PORT=8771 ABX_IT_BASE=<scratch>/strip-$i uv run --project abx python evidence/issues/347-pointer-drag/r1-coder/run_check.py <worktree> check_strip   # at $(git -C $wt rev-parse HEAD)"
    (cd $wt && ABX_IT_CDP_PORT=9335 ABX_IT_WEB_PORT=8771 ABX_IT_BASE=$scratch/strip-$i uv run --project abx python evidence/issues/347-pointer-drag/r1-coder/run_check.py $wt check_strip 2>&1)
    echo "[exit $?]"
  } > $out/run-$i.txt
done
for i in 1 2 3; do echo "run $i: load $(cat $out/loadavg-$i.txt) | $(grep -E '^(PASS|FAIL) strip: `Dec 25`' $out/run-$i.txt | cut -c1-6) | $(grep '^SUMMARY' $out/run-$i.txt)"; done > $out/tally.txt
cat $out/tally.txt
