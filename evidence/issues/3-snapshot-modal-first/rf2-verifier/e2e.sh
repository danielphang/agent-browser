#!/bin/bash
# rf2 verifier end-to-end: committed HEAD abx against a throwaway Chrome (CDP 9353, scratch profile) and local pages
# (r2-review ariadrawer/hiddendrawer + dialog/native/two from rf2-coder/www) served on 8793. No real websites.
# Default cap (no --max) and --max 2000. Usage: e2e.sh <worktree> <www> <rundir>
WT=$1; WWW=$2; RUN=$3
mkdir -p "$RUN/profile" "$RUN/home"
python3 "$WT/stealth-check/server.py" "$WWW" "$RUN/probe.jsonl" 8793 & SRV=$!
sleep 1
export ABX_PORT=9353 ABX_PROFILE="$RUN/profile" ABX_HOME="$RUN/home" ABX_PACE=0 ABX_AGENT=rf2verifier
run() { echo "\$ $*"; "$@"; echo "[exit $?]"; echo; }
B=http://127.0.0.1:8793
echo "worktree=$(git -C "$WT" rev-parse --short HEAD) dirty=$(git -C "$WT" status --porcelain abx | wc -l)"
for p in ariadrawer hiddendrawer dialog native two; do
  for m in default 2000; do
    echo "########## $p.html max=$m"
    run uv run --project "$WT/abx" abx open "$B/$p.html?tag=rf2v"
    if [ $m = default ]; then run uv run --project "$WT/abx" abx snapshot; else run uv run --project "$WT/abx" abx snapshot --max $m; fi
  done
done
pkill -f "user-data-dir=$RUN/profile"; kill $SRV; sleep 1; pkill -9 -f "user-data-dir=$RUN/profile"; true
