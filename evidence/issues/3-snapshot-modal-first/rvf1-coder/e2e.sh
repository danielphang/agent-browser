#!/bin/bash
# rvf1 coder end-to-end (copy of r5-verifier/e2e.sh) (from r4-verifier/e2e.sh, + headlessclosed): abx from <abxdir> (branch worktree or an origin/main export) against a throwaway Chrome
# (scratch profile, CDP port <port>) and local pages served on <httpport>. No real websites.
# Usage: e2e.sh <abxproject> <www> <rundir> <port> <httpport> <label>
ABXP=$1; WWW=$2; RUN=$3; PORT=$4; HP=$5; LABEL=$6
WT=/Users/dphang/dev/agent-browser-wt/issue-3
mkdir -p "$RUN/profile" "$RUN/home"
python3 "$WT/stealth-check/server.py" "$WWW" "$RUN/probe.jsonl" $HP & SRV=$!
sleep 1
export ABX_PORT=$PORT ABX_PROFILE="$RUN/profile" ABX_HOME="$RUN/home" ABX_PACE=0 ABX_AGENT=rvf1coder
run() { echo "\$ $*"; "$@"; echo "[exit $?]"; echo; }
B=http://127.0.0.1:$HP
echo "label=$LABEL abx=$ABXP"
for p in dialog drawermodal headless longmodal headlessclosed; do
  for m in default 2000; do
    echo "########## $LABEL $p.html max=$m"
    run uv run --project "$ABXP" abx open "$B/$p.html?tag=rvf1"
    if [ $m = default ]; then run uv run --project "$ABXP" abx snapshot; else run uv run --project "$ABXP" abx snapshot --max $m; fi
  done
done
pkill -f "user-data-dir=$RUN/profile"; kill $SRV; sleep 1; pkill -9 -f "user-data-dir=$RUN/profile"; true
