#!/bin/bash
# #176 rf1 coder: V1 main vs branch on a real throwaway Chrome, local pages only.
# The tab sits on http://[::1]:W/ (domain "::1", which is paced); pacing.json holds "::1" for HOLD s, as a 429 would.
# Then each of about:blank, a file:/// probe page and a data: page is opened. Main paces each on ::1 (waits the hold,
# spends a ::1 slot). The branch loads each with no wait, paced on the empty domain '', ::1 untouched.
# Then the branch's refusals: no scheme and the hostless schemes it keeps refusing.
# Usage: hostless_repro.sh <main-abx-project-dir> <branch-abx-project-dir> <www-dir> <scratch-dir>
set -u
MAIN=$1 BRANCH=$2 WWW=$3 S=$4
W=8764 P=9344 HOLD=20
mkdir -p "$S"
python3 -m http.server $W --directory "$WWW" >"$S/http.log" 2>&1 &
HTTP=$!
trap 'kill $HTTP 2>/dev/null; pkill -f "remote-debugging-port=$P" 2>/dev/null' EXIT
sleep 1
echo "# local server: python3 -m http.server $W --directory stealth-check/www; Chrome: throwaway, ABX_PORT=$P, pacing on"

hold() {
  python3 - "$1/pacing.json" "$HOLD" <<'EOF'
import json, sys, time
p, hold = sys.argv[1], float(sys.argv[2])
st = json.load(open(p))
st.setdefault("next", {})["::1"] = time.time() + hold
st.setdefault("backoff", {})["::1"] = 1
json.dump(st, open(p, "w"))
EOF
  echo "# held ::1 for ${HOLD}s"
}

state() {
  python3 -c 'import json,sys,time; st=json.load(open(sys.argv[1])); print("pacing.json hist:", {d: len(v) for d, v in st.get("hist", {}).items()}, "| ::1 held for %.0f s more" % (st["next"].get("::1", 0) - time.time()))' "$1/pacing.json"
}

run() {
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
  for u in about:blank "file://$WWW/index.html?tag=rf1-$side" "data:text/html,<title>inline</title><p>rf1-$side</p>"; do
    run $side "$proj" "$home" open "http://[::1]:$W/index.html?tag=rf1-$side"
    hold "$home"; state "$home"
    run $side "$proj" "$home" open "$u"
    state "$home"
  done
done

echo; echo "########## branch: refused at parse time (Chrome untouched)"
for u in example.com localhost:8000 "view-source:http://[::1]:$W/index.html" "javascript:void(0)"; do
  run branch "$BRANCH" "$S/home-branch" open "$u"
done
echo; echo "# local server log (every request the pages got):"; cat "$S/http.log"
