#!/bin/bash
WT=$1; WWW=$2; RUN=$3
mkdir -p "$RUN/profile" "$RUN/home"
python3 "$WT/stealth-check/server.py" "$WWW" "$RUN/probe.jsonl" 8787 & SRV=$!
sleep 1
export ABX_PORT=9347 ABX_PROFILE="$RUN/profile" ABX_HOME="$RUN/home" ABX_PACE=0 ABX_AGENT=verify
for p in dialog native nonmodal offscreen two; do
  echo "\$ abx open $p.html; ax_props.py snapshot --max 300"
  uv run --project "$WT/abx" abx open "http://127.0.0.1:8787/$p.html" >/dev/null; echo "[open exit $?]"
  uv run --project "$WT/abx" python "$(dirname "$0")/ax_props.py" snapshot --max 300 | grep AXNODE; echo "[exit ${PIPESTATUS[0]}]"
done
pkill -f "user-data-dir=$RUN/profile"; kill $SRV; sleep 1; pkill -9 -f "user-data-dir=$RUN/profile"; true
