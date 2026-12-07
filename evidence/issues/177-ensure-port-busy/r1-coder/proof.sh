#!/bin/bash
# #177 proof: three real cases on throwaway profiles, local only (ports 9367, 9370, 9371; never 9222).
#   1. python3 -m http.server holds the port: abx snapshot, is a Chrome left on the profile, then again once the port is free.
#   2. a Chrome started on the profile without --remote-debugging-port: abx snapshot on 9370.
#   3. an abx-launched Chrome paused 3 s (SIGSTOP): abx snapshot, page targets before and after.
# Usage: proof.sh <dir holding abx's pyproject.toml>   (a main checkout for "before", the branch for "after")
ABX_DIR=$(cd "$1" && pwd)
BASE=$(cd "$(mktemp -d "${TMPDIR:-/tmp}/abx177.XXXXXX")" && pwd)  # no "//": abx normalizes the path it gives Chrome
abx() { uv run --project "$ABX_DIR" abx "$@"; }
now() { python3 -c 'import time; print(time.time())'; }
since() { python3 -c "import time; print(f'elapsed={time.time()-$1:.2f}s (includes uv startup)')"; }
pages() { python3 -c "
import json, urllib.request
with urllib.request.urlopen('http://127.0.0.1:$1/json/list', timeout=5) as r:
    print([t['url'] for t in json.load(r) if t['type'] == 'page'])"; }
lockpid() { readlink "$1/SingletonLock" 2>/dev/null | sed 's/.*-//'; }
echo "# abx from $ABX_DIR ($(git -C "$ABX_DIR" rev-parse --short HEAD 2>/dev/null || echo 'not a git checkout')); scratch $BASE"
echo "# frontmost: $(lsappinfo info -only bundleid "$(lsappinfo front)" | grep -o 'bundleID="[^"]*"')"

echo; echo "## 1. port 9367 held by http.server"
mkdir -p "$BASE/www" "$BASE/p1"
(cd "$BASE/www" && exec python3 -m http.server 9367 --bind 127.0.0.1 >/dev/null 2>&1) & SRV=$!
sleep 1
echo "\$ ABX_PORT=9367 ABX_PROFILE=\$BASE/p1 abx snapshot   # run 1, http.server pid $SRV holds the port"
t=$(now); ABX_PORT=9367 ABX_PROFILE="$BASE/p1" ABX_HOME="$BASE/home" abx snapshot | head -2; echo "exit=${PIPESTATUS[0]}"; since "$t"
echo "\$ readlink \$BASE/p1/SingletonLock; pgrep -fl 'user-data-dir=\$BASE/p1'   # a Chrome left on the profile?"
readlink "$BASE/p1/SingletonLock"; echo "readlink exit=$? (1 = no lock)"
pgrep -fl "user-data-dir=$BASE/p1" | grep -v Helper | cut -c1-160; echo "pgrep exit=${PIPESTATUS[0]} (1 = none)"
kill $SRV; wait $SRV 2>/dev/null
echo "\$ ABX_PORT=9367 ABX_PROFILE=\$BASE/p1 abx snapshot   # run 2, server stopped, port free"
t=$(now); ABX_PORT=9367 ABX_PROFILE="$BASE/p1" ABX_HOME="$BASE/home" abx snapshot | head -2; echo "exit=${PIPESTATUS[0]}"; since "$t"

echo; echo "## 2. a Chrome on the profile without the debugging port, abx on 9370"
open -na "Google Chrome" --args --user-data-dir="$BASE/p2" --no-first-run --no-default-browser-check
for _ in $(seq 50); do [ -L "$BASE/p2/SingletonLock" ] && break; sleep 0.2; done
P2=$(lockpid "$BASE/p2"); echo "SingletonLock -> $(readlink "$BASE/p2/SingletonLock"); ps: $(ps -o command= -p "$P2" | cut -c1-120)"
echo "\$ ABX_PORT=9370 ABX_PROFILE=\$BASE/p2 abx snapshot"
t=$(now); ABX_PORT=9370 ABX_PROFILE="$BASE/p2" ABX_HOME="$BASE/home" abx snapshot | head -2; echo "exit=${PIPESTATUS[0]}"; since "$t"

echo; echo "## 3. an abx-launched Chrome on 9371 paused 3 s"
ABX_PORT=9371 ABX_PROFILE="$BASE/p3" ABX_HOME="$BASE/home" abx snapshot | head -1
P3=$(lockpid "$BASE/p3"); echo "pages before: $(pages 9371)"
kill -STOP "$P3"; (sleep 3; kill -CONT "$P3") &
echo "\$ ABX_PORT=9371 ABX_PROFILE=\$BASE/p3 abx snapshot   # Chrome pid $P3 stopped for 3 s"
t=$(now); ABX_PORT=9371 ABX_PROFILE="$BASE/p3" ABX_HOME="$BASE/home" abx snapshot | head -1; echo "exit=${PIPESTATUS[0]}"; since "$t"
wait
echo "pages after:  $(pages 9371)"

echo; echo "## cleanup: every Chrome on a profile under \$BASE"
for p in p1 p2 p3; do pid=$(lockpid "$BASE/$p"); [ -n "$pid" ] && kill "$pid" 2>/dev/null && echo "killed $p browser pid $pid"; done
sleep 2; pgrep -fl "$BASE" | cut -c1-120; echo "pgrep exit=${PIPESTATUS[0]} (1 = nothing left)"
rm -rf "$BASE"
