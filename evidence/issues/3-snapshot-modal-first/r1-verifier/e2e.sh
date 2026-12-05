#!/bin/bash
# Verifier end-to-end: real abx against a throwaway Chrome (CDP 9347, scratch profile), local pages served on 8787.
# BEFORE = abx from main checkout ($MAIN); AFTER = abx from this worktree ($WT). No real websites.
WT=$1; MAIN=$2; WWW=$3; RUN=$4
mkdir -p "$RUN/profile" "$RUN/home"
python3 "$WT/stealth-check/server.py" "$WWW" "$RUN/probe.jsonl" 8787 & SRV=$!
sleep 1
export ABX_PORT=9347 ABX_PROFILE="$RUN/profile" ABX_HOME="$RUN/home" ABX_PACE=0 ABX_AGENT=verify
run() { echo "\$ $*"; "$@"; echo "[exit $?]"; echo; }
B=http://127.0.0.1:8787
echo "main=$(git -C "$MAIN" rev-parse --short HEAD) worktree=$(git -C "$WT" rev-parse --short HEAD)"
echo "########## dialog.html (issue proof page)"
run uv run --project "$WT/abx" abx open "$B/dialog.html?tag=v"
echo "=== BEFORE"; run uv run --project "$MAIN/abx" abx snapshot --max 2000
echo "=== AFTER";  run uv run --project "$WT/abx" abx snapshot --max 2000
for p in native nonmodal offscreen two inert; do
  echo "########## $p.html"
  run uv run --project "$WT/abx" abx open "$B/$p.html"
  echo "=== AFTER --max 1200"; run uv run --project "$WT/abx" abx snapshot --max 1200
done
echo "########## click the hoisted close button on dialog.html, then re-snapshot"
run uv run --project "$WT/abx" abx open "$B/dialog.html?tag=v2"
S=$(uv run --project "$WT/abx" abx snapshot --max 2000); echo "$S" | head -8
REF=$(echo "$S" | grep -m1 'button "Close modal"' | grep -oE '\[e[0-9]+\]' | tr -d '[]')
echo "close ref=$REF"
run uv run --project "$WT/abx" abx screenshot "$RUN/dialog-open.png"
run uv run --project "$WT/abx" abx click "$REF"
pkill -f "user-data-dir=$RUN/profile"; kill $SRV; sleep 1; pkill -9 -f "user-data-dir=$RUN/profile"; true
