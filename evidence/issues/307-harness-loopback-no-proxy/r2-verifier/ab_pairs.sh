#!/bin/bash
# #307 r2 verifier: interleaved main/branch runs of the same proxied command (refusing_proxy.py on 8897, lane A2), to
# test whether the branch fails the #209 stray-keyup checks (#164 V1, #164 RV1) more often than main.
# Decision written before running: branch failing the pair of checks in >= 4 of N pairs while main fails in <= 1 would
# make it a regression (Severity a); anything closer is the #209 flake.
# A branch run is stopped with SIGINT (the harness's finally kills its Chrome and server) once the #164 RV1 line is
# printed; the main run stops by itself at 9a (HTTPError 403) after both checks. bash starts background jobs with
# SIGINT ignored, so a small exec wrapper restores its default before the harness's Python starts.
# Usage: ab_pairs.sh <N> <main tree>. Writes ab-<i>-{branch,main}.txt and appends ab-pairs.txt in this folder.
set -u
V="$(cd "$(dirname "$0")" && pwd)"
N=$1 MAIN=$2 BR=/Users/dphang/dev/agent-browser-wt/issue-307 PP=8897
python3 "$V/refusing_proxy.py" "$PP" "$V/ab-proxy-log.txt" & PROXY=$!
sleep 0.5
run() {  # <tree> <out>
  ( cd "$1" && exec env -u no_proxy -u NO_PROXY http_proxy=http://127.0.0.1:$PP https_proxy=http://127.0.0.1:$PP \
      HTTP_PROXY=http://127.0.0.1:$PP HTTPS_PROXY=http://127.0.0.1:$PP \
      ABX_IT_CDP_PORT=9350 ABX_IT_WEB_PORT=8871 ABX_IT_BASE="$TMPDIR/abx-it-a2" \
      python3 -c 'import os, signal, sys; signal.signal(signal.SIGINT, signal.SIG_DFL); os.execv(sys.argv[1], sys.argv[1:])' \
      "$1/abx/.venv/bin/python" stealth-check/t_abx.py ) > "$2" 2>&1 &
  local pid=$!
  until grep -qE '^(PASS|FAIL) .*\(#164 RV1\)' "$2" || ! kill -0 $pid 2>/dev/null; do sleep 1; done
  kill -INT $pid 2>/dev/null
  for _ in $(seq 60); do kill -0 $pid 2>/dev/null || break; sleep 1; done
  kill -0 $pid 2>/dev/null && { echo "[still running 60 s after SIGINT: SIGTERM]" >> "$2"; kill -TERM $pid; }
  wait $pid
  echo "[exit $?]" >> "$2"
  for _ in $(seq 30); do lsof -nP -iTCP:9350 -iTCP:8871 -sTCP:LISTEN >/dev/null 2>&1 || break; sleep 1; done
  pkill -f "user-data-dir=$TMPDIR/abx-it-a2/run-" 2>/dev/null
  for p in $(lsof -nP -t -iTCP:8871 -sTCP:LISTEN 2>/dev/null); do ps -o command= -p $p | grep -q stealth-check/server.py && kill $p; done
  until ! lsof -nP -iTCP:9350 -iTCP:8871 -sTCP:LISTEN >/dev/null 2>&1; do sleep 1; done
}
row() { grep -E '^(PASS|FAIL) type: (a focusable icon that focuses|a <button role=combobox>)' "$1" | cut -c1-4 | tr '\n' ' '; }
for i in $(seq "$N"); do
  echo "# pair $i $(date '+%T') load $(sysctl -n vm.loadavg) front $(lsappinfo info -only bundleid "$(lsappinfo front)" | tr -d '\n')" >> "$V/ab-pairs.txt"
  run "$BR" "$V/ab-$i-branch.txt"
  run "$MAIN" "$V/ab-$i-main.txt"
  echo "pair $i: branch [V1 RV1] = $(row "$V/ab-$i-branch.txt") | main [V1 RV1] = $(row "$V/ab-$i-main.txt")" >> "$V/ab-pairs.txt"
done
kill $PROXY
echo "# proxy log: $(grep -c accept "$V/ab-proxy-log.txt") connections (main's readiness GETs and /json/list; branch sends none)" >> "$V/ab-pairs.txt"
