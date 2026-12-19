#!/bin/bash
# r2 verifier end-to-end: real abx against a throwaway Chrome (CDP 9349, scratch profile), local pages on 8789.
# BEFORE = abx from main checkout ($MAIN); AFTER = abx from the worktree ($WT). No real websites.
# Usage: e2e.sh <worktree> <main-checkout> <www> <rundir>
WT=$1; MAIN=$2; WWW=$3; RUN=$4
mkdir -p "$RUN/profile" "$RUN/home"
python3 "$WT/stealth-check/server.py" "$WWW" "$RUN/probe.jsonl" 8789 & SRV=$!
sleep 1
export ABX_PORT=9349 ABX_PROFILE="$RUN/profile" ABX_HOME="$RUN/home" ABX_PACE=0 ABX_AGENT=r2verify
run() { echo "\$ $*"; "$@"; echo "[exit $?]"; echo; }
A() { uv run --project "$WT/abx" abx "$@"; }
B=http://127.0.0.1:8789
echo "main=$(git -C "$MAIN" rev-parse --short HEAD) worktree=$(git -C "$WT" rev-parse --short HEAD) dirty=$(git -C "$WT" status --porcelain -- abx | wc -l)"
echo "########## 1. issue proof: dialog.html --max 2000, BEFORE vs AFTER"
run A open "$B/dialog.html?tag=r2v"
echo "=== BEFORE (main)"; run uv run --project "$MAIN/abx" abx snapshot --max 2000
echo "=== AFTER (branch)"; run A snapshot --max 2000
echo "########## 2. dialog.html --all --max 2000 (no duplicates expected)"
run A snapshot --all --max 2000
echo "########## 3. pages"
for p in mixed opacity bootstrap shadow; do
  echo "########## $p.html"
  run A open "$B/$p.html?tag=r2v"
  run A snapshot --max 1500
done
echo "########## 4. dynamic.html: no dialog -> click Open -> dialog first -> click hoisted Close -> no dialog"
run A open "$B/dynamic.html?tag=r2v"
S=$(A snapshot --max 1500); echo "$S" | head -5; echo "note present: $(echo "$S" | grep -c 'rest of the page is behind')"
OPEN=$(echo "$S" | grep -m1 'button "Open offers"' | grep -oE '\[e[0-9]+\]' | tr -d '[]'); echo "open ref=$OPEN"
run A click "$OPEN"
run A snapshot --max 1500
S=$(A snapshot --max 1500)
CLOSE=$(echo "$S" | grep -m1 'button "Close offers"' | grep -oE '\[e[0-9]+\]' | tr -d '[]'); echo "close ref=$CLOSE"
run A screenshot "$RUN/dynamic-open.png"
run A click "$CLOSE"
run A snapshot --max 600
echo "########## 5. opacity.html screenshot (the modal is invisible)"
run A open "$B/opacity.html?tag=r2v-shot"
run A screenshot "$RUN/opacity.png"
pkill -f "user-data-dir=$RUN/profile"; kill $SRV; sleep 1; pkill -9 -f "user-data-dir=$RUN/profile"; true
