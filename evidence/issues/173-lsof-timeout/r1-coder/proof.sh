#!/bin/sh
# #173 proof: abx against a throwaway Chrome (port 9351, scratch profile) with a fake `lsof` that sleeps 20 s first
# on PATH. Usage: sh proof.sh <worktree root>. Local probe page only; never port 9222 or ~/.agent-chrome.
WT=$1
TMP=${TMPDIR:-/tmp}
S=$(mktemp -d "${TMP%/}/abx173.XXXXXX")
export ABX_HOME="$S/home" ABX_PORT=9351 ABX_PROFILE="$S/prof" ABX_PACE=0
WEB=8793
mkdir -p "$S/fake" "$S/home" "$S/bin"
printf '#!/bin/sh\nexec sleep 20\n' > "$S/fake/lsof"
chmod +x "$S/fake/lsof"
python3 "$WT/stealth-check/server.py" "$WT/stealth-check/www" "$S/probe.log" "$WEB" &
SRV=$!
sleep 0.5
printf '#!/bin/sh\nexec uv run --quiet --project "%s/abx" abx "$@"\n' "$WT" > "$S/bin/abx"
chmod +x "$S/bin/abx"
abx=$S/bin/abx
step() { echo; echo "\$ $*"; /usr/bin/time -p "$@" 2>&1; echo "exit=$?"; }

echo "code at: $(git -C "$WT" log --oneline -1)"
echo "scratch: $S"
step "$abx" open "http://127.0.0.1:$WEB/index.html"
echo; echo "real lsof -b finds the throwaway Chrome:"
PID=$(lsof -b -nP -t -iTCP:9351 -sTCP:LISTEN); echo "pid=$PID"
ps -ww -o command= -p "$PID" | grep -o -- "--user-data-dir=[^ ]*"
step "$abx" snapshot
PATH="$S/fake:$PATH"
export PATH
echo; echo "fake lsof first on PATH: $(command -v lsof)"
step "$abx" snapshot
step "$abx" scroll down 100
PATH=${PATH#"$S/fake:"}
echo; echo "real lsof again, ABX_PROFILE set to another dir: check_profile must warn"
step env ABX_PROFILE="$S/other" "$abx" snapshot

pkill -f -- "--user-data-dir=$S/"
kill "$SRV"
sleep 1
echo; echo "cleanup: chrome left=$(pgrep -f -- "--user-data-dir=$S/" | wc -l | tr -d ' ') server left=$(ps -p "$SRV" -o pid= | wc -l | tr -d ' ')"
