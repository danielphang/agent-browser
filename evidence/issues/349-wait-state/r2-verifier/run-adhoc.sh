#!/bin/zsh
# Verifier r2 (#349): the ad hoc runs of this round, one throwaway Chrome (abx launches it on 9345, profile in the
# scratch folder) and one stealth-check/server.py on 8790 serving a copy of stealth-check/www plus big.html and
# bigen.html. usage: run-adhoc.sh <scratch dir>   (run from the worktree root)
S=$1; W=$PWD; E=$W/evidence/issues/349-wait-state; V=$E/r2-verifier; R1=$E/r1-verifier
export ABX_PORT=9345 ABX_PROFILE=$S/profile ABX_HOME=$S/home ABX_PACE=0 ABX_AGENT=v349r2
uv run --project abx python stealth-check/server.py $S/www $S/probe.jsonl 8790 > $S/server.log 2>&1 &
SRV=$!
trap 'kill $SRV' EXIT
sleep 1
mkdir -p $V/proof $V/stale-now $V/regress $V/bench
for d in proof stale-now regress bench; do
  lsappinfo info -only bundleid "$(lsappinfo front)" > $V/$d/screen-state.txt; sysctl -n vm.loadavg > $V/$d/loadavg.txt
done
export V_BASE=http://127.0.0.1:8790 V_PROBE=$S/probe.jsonl
# 1. the issue's Done-when on waitstate.html, branch HEAD, then main's abx on the same page (same Chrome)
{ echo "\$ proof.py <worktree abx> proof/branch pb   # HEAD $(git rev-parse --short HEAD), $(date)"
  uv run --project abx python -I $R1/proof/proof.py $W/abx $V/proof/branch pb > /dev/null 2>&1; echo "[exit $?]"
  echo "\$ proof.py <origin/main $(git rev-parse --short origin/main) abx> proof/main pm"
  ABX_HOME=$S/home-main uv run --project $S/mainsrc/abx python -I $R1/proof/proof.py $S/mainsrc/abx $V/proof/main pm > /dev/null 2>&1; echo "[exit $?]"
} > $V/proof/runs.txt
# 2. r1-verifier V1's reproduction (16 000-element page, Continue enabled ~3 s before an 8 s timeout): HEAD, then r1's head
{ echo "\$ repro.py <worktree abx> <scratch>   # HEAD $(git rev-parse --short HEAD)"
  uv run --project abx python -I $R1/stale-now/repro.py $W/abx $S 2>&1; echo "[exit $?]"
  echo "\$ repro.py <5d82ec02 abx (r1 head, before the fix)> <scratch>"
  ABX_HOME=$S/home-r1 uv run --project $S/r1src/abx python -I $R1/stale-now/repro.py $S/r1src/abx $S 2>&1; echo "[exit $?]"
} > $V/stale-now/output.txt
# 3. the existing wait modes, branch vs main, 3 fresh loads each
{ echo "\$ regress.py <scratch> <worktree abx> <origin/main abx>   # HEAD $(git rev-parse --short HEAD)"
  uv run --project abx python -I $R1/regress/regress.py $S $W/abx $S/mainsrc/abx 2>&1; echo "[exit $?]"
} > $V/regress/wait-modes-main-vs-branch.txt
# 4. TELLS B14 stall numbers the fix wave's docs state, at the committed HEAD
{ echo "\$ bench.py <worktree> http://127.0.0.1:8790 3   # HEAD $(git rev-parse --short HEAD)"
  uv run --project abx python -I $E/r1-coder/bench/bench.py $W http://127.0.0.1:8790 3 2>&1; echo "[exit $?]"
} > $V/bench/summary.txt
sysctl -n vm.loadavg >> $V/bench/loadavg.txt
