#!/bin/sh
# #173 verifier proof: run abx from <code root> against a throwaway Chrome (scratch profile, local probe page) with
# several fake `lsof`s first on PATH. Same script for main and branch. Never port 9222 or ~/.agent-chrome.
# Usage: sh proof.sh <code root holding abx/ and stealth-check/> <cdp port> <web port>
ROOT=$1 PORT=$2 WEB=$3
TMP=${TMPDIR:-/tmp}
S=$(mktemp -d "${TMP%/}/abx173v.XXXXXX")
export ABX_HOME="$S/home" ABX_PORT=$PORT ABX_PROFILE="$S/prof" ABX_PACE=0
REALPATH=$PATH
mkdir -p "$S/home" "$S/bin" "$S/stall" "$S/grandchild" "$S/noexec" "$S/empty"
# stall: lsof never answers (the issue's fake)
printf '#!/bin/sh\nexec sleep 20\n' > "$S/stall/lsof"
# grandchild: a background child keeps lsof's stdout pipe open after lsof itself is killed
printf '#!/bin/sh\nsleep 20 &\nexec sleep 20\n' > "$S/grandchild/lsof"
# noexec: the shell is killed, its foreground sleep is orphaned and still holds the pipe
printf '#!/bin/sh\nsleep 20\necho 1\n' > "$S/noexec/lsof"
# empty: lsof answers at once with no pid (the pre-existing None path)
printf '#!/bin/sh\nexit 1\n' > "$S/empty/lsof"
chmod +x "$S"/*/lsof
python3 "$ROOT/stealth-check/server.py" "$ROOT/stealth-check/www" "$S/probe.log" "$WEB" &
SRV=$!
sleep 0.5
printf '#!/bin/sh\nexec uv run --quiet --project "%s/abx" abx "$@"\n' "$ROOT" > "$S/bin/abx"
chmod +x "$S/bin/abx"
abx=$S/bin/abx
# snapshot tree lines (starting "- ") are dropped; the rest of stdout/stderr and the exit code are kept
step() { echo; echo "\$ $*" | sed "s#$REALPATH#\$PATH#"; /usr/bin/time -p "$@" > "$S/out" 2>&1; rc=$?; grep -v '^ *- ' "$S/out"; echo "tree lines: $(grep -c '^ *- ' "$S/out")"; echo "exit=$rc"; }
with() { d=$1; shift; echo; echo "== fake lsof: $d ($(tail -n +2 "$S/$d/lsof" | tr '\n' ';'))"; step env PATH="$S/$d:$REALPATH" "$@"; }

echo "code: $ROOT ($(cat "$ROOT/SHA" 2>/dev/null || git -C "$ROOT" log --oneline -1))"
echo "chrome_pid source:"; sed -n '/^def chrome_pid/,/^def parse_user_data_dir/p' "$ROOT/abx/abx/chrome.py" | sed '$d'
echo "scratch: $S  port=$PORT web=$WEB"

echo; echo "#1 launch with the real lsof"
step "$abx" open "http://127.0.0.1:$WEB/index.html"
PID=$(lsof -b -nP -t -iTCP:"$PORT" -sTCP:LISTEN); echo "real lsof -b pid=$PID"
ps -ww -o command= -p "$PID" | grep -o -- "--user-data-dir=[^ ]*"
step "$abx" snapshot

echo; echo "#2 stalled lsof (the issue's Done-when)"
with stall "$abx" snapshot
with stall "$abx" scroll down 100
echo; echo "#3 lsof whose child outlives it"
with grandchild "$abx" snapshot
with noexec "$abx" snapshot
echo; echo "#4 lsof answers with no pid"
with empty "$abx" snapshot
echo; echo "#5 real lsof again, ABX_PROFILE names another dir: check_profile must warn"
step env ABX_PROFILE="$S/other" "$abx" snapshot

echo; echo "#6 relaunch with the stalled lsof (ensure -> restore_front loop)"
pkill -f -- "--user-data-dir=$S/prof"
for _ in 1 2 3 4 5 6 7 8 9 10; do lsof -b -nP -t -iTCP:"$PORT" -sTCP:LISTEN >/dev/null || break; sleep 0.5; done
with stall "$abx" open "http://127.0.0.1:$WEB/index.html"

pkill -f -- "--user-data-dir=$S/"
kill "$SRV"
sleep 1
echo; echo "cleanup: chrome left=$(pgrep -f -- "--user-data-dir=$S/" | wc -l | tr -d ' ') server left=$(ps -p "$SRV" -o pid= | wc -l | tr -d ' ')"
