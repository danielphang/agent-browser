#!/bin/bash
# #176 r2 verifier: main vs branch on one throwaway Chrome, local pages only (stealth-check/www over python http.server).
# The tab sits on http://[::1]:W/ (domain "::1", paced, unlike localhost/127.0.0.1). Before each probe open,
# pacing.json holds "::1" for HOLD s, as a 429 would. Probes:
#   issue repro: b.test/index.html and example.com (no scheme)
#   V1 repro:    about:blank, a file:/// probe page, a data: page (scheme, no host)
#   control:     http://a.localhost:W/... (another paced site with a full URL)
# For each: exit code, elapsed time, stdout/stderr, pacing.json hist per domain, and how long ::1 stays held.
# Then branch-only probes of the fix wave's url_arg: upper-case scheme, file://localhost/, two hostless opens in a row
# (the '' bucket's gap), and the refusals it keeps (localhost:8000, view-source:, javascript:, http://[::1).
# Usage: regression.sh <main-abx-dir> <branch-abx-dir> <www-dir> <scratch-dir>
set -u
MAIN=$1 BRANCH=$2 WWW=$3 S=$4
W=8765 P=9346 HOLD=20
mkdir -p "$S"
python3 -m http.server $W --directory "$WWW" >"$S/http.log" 2>&1 &
HTTP=$!
trap 'kill $HTTP 2>/dev/null; pkill -f "remote-debugging-port=$P" 2>/dev/null' EXIT
sleep 1
echo "# local server: python3 -m http.server $W --directory stealth-check/www; Chrome: throwaway, ABX_PORT=$P, pacing on (no ABX_PACE)"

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
  for u in b.test/index.html example.com about:blank "file://$WWW/index.html?tag=r2v-$side" \
           "data:text/html,<title>inline</title><p>r2v-$side</p>" "http://a.localhost:$W/index.html?tag=r2v-$side"; do
    run $side "$proj" "$home" open "http://[::1]:$W/index.html?tag=r2v-$side"
    hold "$home"; state "$home"
    run $side "$proj" "$home" open "$u"
    state "$home"
  done
done

home="$S/home-branch"
echo; echo "########## branch: fix-wave url_arg probes"
run branch "$BRANCH" "$home" open "http://[::1]:$W/index.html?tag=r2v-extra"
hold "$home"; state "$home"
for u in "FILE://$WWW/index.html?tag=upper" "file://localhost$WWW/index.html?tag=fl" about:blank about:blank; do
  run branch "$BRANCH" "$home" open "$u"
  state "$home"
done
echo "# refusals (exit 2 expected, Chrome untouched):"
for u in localhost:8000 "view-source:http://[::1]:$W/index.html" "javascript:void(0)" "http://[::1"; do
  run branch "$BRANCH" "$home" open "$u"
done
echo; echo "# local server log (every request the pages got):"; cat "$S/http.log"
