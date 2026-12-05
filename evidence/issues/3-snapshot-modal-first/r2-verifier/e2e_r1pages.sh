#!/bin/bash
# Re-check the r1-verifier V1/V2 pages independently on the branch HEAD (throwaway Chrome 9349, server 8789).
WT=$1; WWW=$2; RUN=$3
mkdir -p "$RUN/profile" "$RUN/home"
python3 "$WT/stealth-check/server.py" "$WWW" "$RUN/probe.jsonl" 8789 & SRV=$!
sleep 1
export ABX_PORT=9349 ABX_PROFILE="$RUN/profile" ABX_HOME="$RUN/home" ABX_PACE=0 ABX_AGENT=r2verify
run() { echo "\$ $*"; "$@"; echo "[exit $?]"; echo; }
A() { uv run --project "$WT/abx" abx "$@"; }
echo "worktree=$(git -C "$WT" rev-parse --short HEAD)"
for p in native nonmodal offscreen two inert; do
  echo "########## $p.html"; run A open "http://127.0.0.1:8789/$p.html?tag=r2v-r1pages"; run A snapshot --max 900
done
pkill -f "user-data-dir=$RUN/profile"; kill $SRV; sleep 1; pkill -9 -f "user-data-dir=$RUN/profile"; true
