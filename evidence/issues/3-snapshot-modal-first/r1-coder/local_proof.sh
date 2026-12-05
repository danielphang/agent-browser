#!/bin/bash
# Real abx snapshot of stealth-check/www/dialog.html on a throwaway Chrome (CDP 9345, web 8785, scratch profile).
# "before" = abx from the main checkout (origin/main code), "after" = abx from this worktree. Same Chrome, same page.
WT=$1; MAIN=$2; RUN=$3
mkdir -p "$RUN/profile" "$RUN/home"
python3 "$WT/stealth-check/server.py" "$WT/stealth-check/www" "$RUN/probe.jsonl" 8785 & SRV=$!
sleep 1
export ABX_PORT=9345 ABX_PROFILE="$RUN/profile" ABX_HOME="$RUN/home" ABX_PACE=0 ABX_AGENT=proof
run() { echo "\$ $*"; "$@"; echo "[exit $?]"; echo; }
run uv run --project "$WT/abx" abx open "http://127.0.0.1:8785/dialog.html?tag=proof"
echo "=== BEFORE (main checkout abx, $(git -C "$MAIN" rev-parse --short HEAD)) ==="
run uv run --project "$MAIN/abx" abx snapshot --max 2000
echo "=== AFTER (worktree abx, $(git -C "$WT" rev-parse --short HEAD) + working tree) ==="
run uv run --project "$WT/abx" abx snapshot --max 2000
echo "=== AFTER, default cap (full outline) ==="
run uv run --project "$WT/abx" abx snapshot
pkill -f "user-data-dir=$RUN/profile"; kill $SRV; sleep 1; pkill -9 -f "user-data-dir=$RUN/profile"
