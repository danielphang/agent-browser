#!/bin/bash
# rf2 coder end-to-end: abx from this worktree against a throwaway Chrome (CDP 9352, scratch profile) and local pages
# (r2-review ariadrawer/hiddendrawer + r1-verifier dialog/native/two) served on 8792. No real websites.
# Usage: e2e.sh <worktree> <www> <rundir>
WT=$1; WWW=$2; RUN=$3
mkdir -p "$RUN/profile" "$RUN/home"
python3 "$WT/stealth-check/server.py" "$WWW" "$RUN/probe.jsonl" 8792 & SRV=$!
sleep 1
export ABX_PORT=9352 ABX_PROFILE="$RUN/profile" ABX_HOME="$RUN/home" ABX_PACE=0 ABX_AGENT=rf2coder
run() { echo "\$ $*"; "$@"; echo "[exit $?]"; echo; }
B=http://127.0.0.1:8792
echo "worktree=$(git -C "$WT" rev-parse --short HEAD) + uncommitted fix: $(git -C "$WT" diff --stat | tail -1)"
for p in ariadrawer hiddendrawer dialog native two; do
  echo "########## $p.html"
  run uv run --project "$WT/abx" abx open "$B/$p.html?tag=rf2c"
  run uv run --project "$WT/abx" abx snapshot --max 12000
done
pkill -f "user-data-dir=$RUN/profile"; kill $SRV; sleep 1; pkill -9 -f "user-data-dir=$RUN/profile"; true
