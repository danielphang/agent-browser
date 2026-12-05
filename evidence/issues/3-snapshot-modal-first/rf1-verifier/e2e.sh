#!/bin/bash
# rf1 coder end-to-end: abx from this worktree against a throwaway Chrome (CDP 9350, scratch profile) and the
# r1-verifier pages served locally on 8790. No real websites. Usage: e2e.sh <worktree> <www> <rundir>
WT=$1; WWW=$2; RUN=$3
mkdir -p "$RUN/profile" "$RUN/home"
python3 "$WT/stealth-check/server.py" "$WWW" "$RUN/probe.jsonl" 8790 & SRV=$!
sleep 1
export ABX_PORT=9350 ABX_PROFILE="$RUN/profile" ABX_HOME="$RUN/home" ABX_PACE=0 ABX_AGENT=rf1verifier
run() { echo "\$ $*"; "$@"; echo "[exit $?]"; echo; }
B=http://127.0.0.1:8790
echo "worktree=$(git -C "$WT" rev-parse --short HEAD) + uncommitted rf1 fix"
for p in dialog native nonmodal offscreen two inert; do
  echo "########## $p.html"
  run uv run --project "$WT/abx" abx open "$B/$p.html?tag=rf1v"
  run uv run --project "$WT/abx" abx snapshot --max 1200
done
pkill -f "user-data-dir=$RUN/profile"; kill $SRV; sleep 1; pkill -9 -f "user-data-dir=$RUN/profile"; true
