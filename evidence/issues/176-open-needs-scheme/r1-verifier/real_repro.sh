#!/bin/bash
# #176 r1 verifier: main vs branch on a real throwaway Chrome and local pages only.
# The tab sits on http://[::1]:W/ (domain "::1", which is paced, unlike 127.0.0.1/localhost); pacing.json holds "::1"
# for HOLD seconds, as a 429 would. Then: (1) `abx open b.test/index.html` (no scheme; .test is reserved, and Chrome
# refuses a schemeless URL before any request), (2) `abx open http://a.localhost:W/...` (another paced site; Chrome
# maps *.localhost to loopback). Main: (1) waits out ::1's hold, records the slot on ::1, then CDPError, exit 1.
# Branch: (1) exit 2 at once, no slot, no Chrome call. Both: (2) no wait.
# Usage: real_repro.sh <main-abx-project-dir> <branch-abx-project-dir> <www-dir> <scratch-dir>
set -u
MAIN=$1 BRANCH=$2 WWW=$3 S=$4
W=8763 P=9341 HOLD=30
mkdir -p "$S"
python3 -m http.server $W --directory "$WWW" >"$S/http.log" 2>&1 &
HTTP=$!
trap 'kill $HTTP 2>/dev/null; pkill -f "remote-debugging-port=$P" 2>/dev/null' EXIT
sleep 1
echo "# local server: python3 -m http.server $W --directory stealth-check/www (dual stack)"
echo "# Chrome: throwaway, ABX_PORT=$P, ABX_PROFILE=<scratch>/prof; ABX_HOME per side"

hold() {  # hold "::1" for HOLD s from now, keep everything else in pacing.json
  python3 - "$1/pacing.json" "$HOLD" <<'EOF'
import json, sys, time
p, hold = sys.argv[1], float(sys.argv[2])
st = json.load(open(p))
st.setdefault("next", {})["::1"] = time.time() + hold
st.setdefault("backoff", {})["::1"] = 1
json.dump(st, open(p, "w"))
EOF
}

hist() {
  python3 -c 'import json,sys; st=json.load(open(sys.argv[1])); print("pacing.json hist:", {d: len(v) for d, v in st.get("hist", {}).items()})' "$1/pacing.json"
}

run() {  # side project home args...
  local side=$1 proj=$2 home=$3; shift 3
  echo "\$ [$side] abx $*"
  local t0 t1
  t0=$(python3 -c 'import time; print(time.time())')
  ABX_HOME="$home" ABX_PROFILE="$S/prof" ABX_PORT=$P uv run -q --project "$proj" abx "$@" >"$S/out" 2>"$S/err"
  local rc=$?
  t1=$(python3 -c 'import time; print(time.time())')
  echo "[exit $rc] [elapsed $(python3 -c "print(round($t1-$t0,1))") s]"
  echo "--- stdout"; cat "$S/out"; echo "--- stderr"; cat "$S/err"
}

for side in main branch; do
  [ $side = main ] && proj=$MAIN || proj=$BRANCH
  home="$S/home-$side"; rm -rf "$home"; mkdir -p "$home"
  echo; echo "########## $side ($proj)"
  run $side "$proj" "$home" open "http://[::1]:$W/index.html?tag=v176-$side"
  hist "$home"
  hold "$home"; echo "# held ::1 for ${HOLD}s"
  run $side "$proj" "$home" open "b.test/index.html"
  hist "$home"
  echo "# files in ABX_HOME after the schemeless open:"; ls "$home"
  hold "$home"; echo "# held ::1 for ${HOLD}s"
  run $side "$proj" "$home" open "http://a.localhost:$W/index.html?tag=v176full-$side"
  hist "$home"
  python3 -c 'import json,sys,time; st=json.load(open(sys.argv[1])); print("::1 still held for %.0f s" % (st["next"]["::1"]-time.time()))' "$home/pacing.json"
done

echo; echo "########## branch: more schemeless or hostless URLs (parse-time refusals, Chrome untouched)"
for u in example.com www.example.com localhost:8000 "127.0.0.1:$W/index.html" "[::1]:$W/index.html" "http:///x" "http://www./" "mailto:a@b.test" "javascript:void(0)"; do
  run branch "$BRANCH" "$S/home-branch" open "$u"
done
hist "$S/home-branch"
echo; echo "# local server log (every request the pages got):"; cat "$S/http.log"
