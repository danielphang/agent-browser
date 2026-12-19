#!/bin/bash
# #177 r1 verifier reproduction, run once against main and once against the branch. Throwaway profiles and ABX_HOME,
# local listeners only, ports 9381-9384 (never 9222 or 9335).
#   1. python3 -m http.server holds 9381 (the issue's Done-when): abx snapshot; Chrome/lock left on the profile?;
#      then again with the port free.
#   2. a local server answering /json/version with {"webSocketDebuggerUrl": null} holds 9382: abx snapshot; Chrome left?
#   3. a Chrome on the profile without --remote-debugging-port, abx on 9383.
#   4. an abx-launched Chrome on 9384 paused 3 s (SIGSTOP): abx snapshot; page targets before/after.
# Usage: repro.sh <abx project dir>
ABX_DIR=$(cd "$1" && pwd)
BASE=$(cd "$(mktemp -d "${TMPDIR:-/tmp}/v177.XXXXXX")" && pwd)
export ABX_HOME="$BASE/home"
abx() { uv run --project "$ABX_DIR" abx "$@"; }
now() { python3 -c 'import time; print(time.time())'; }
since() { python3 -c "import time; print(f'elapsed={time.time()-$1:.2f}s (includes uv startup)')"; }
lockpid() { readlink "$1/SingletonLock" 2>/dev/null | sed 's/.*-//'; }
left() {  # is a Chrome browser process running on profile $1?
  echo "SingletonLock: $(readlink "$1/SingletonLock" || echo none)"
  pgrep -f "user-data-dir=$1" | while read -r p; do ps -o pid=,command= -p "$p" | grep -v Helper | cut -c1-150; done
  echo "chrome processes on profile: $(pgrep -f "user-data-dir=$1" | wc -l | tr -d ' ')"
}
pages() { python3 -c "
import json, urllib.request
with urllib.request.urlopen('http://127.0.0.1:$1/json/list', timeout=5) as r:
    print(sorted(t['url'] for t in json.load(r) if t['type'] == 'page'))"; }
echo "# abx from $ABX_DIR; scratch $BASE; $(date)"
echo "# frontmost: $(lsappinfo info -only bundleid "$(lsappinfo front)" | grep -o 'bundleID="[^"]*"')"

echo; echo "## 1. port 9381 held by python3 -m http.server"
mkdir -p "$BASE/www"
(cd "$BASE/www" && exec python3 -m http.server 9381 --bind 127.0.0.1 >/dev/null 2>&1) & SRV=$!
sleep 1
echo "\$ ABX_PORT=9381 ABX_PROFILE=\$BASE/p1 abx snapshot   # http.server pid $SRV"
t=$(now); ABX_PORT=9381 ABX_PROFILE="$BASE/p1" abx snapshot 2>&1 | head -2; echo "exit=${PIPESTATUS[0]}"; since "$t"
left "$BASE/p1"
kill $SRV; wait $SRV 2>/dev/null; sleep 0.5
echo "\$ ABX_PORT=9381 ABX_PROFILE=\$BASE/p1 abx snapshot   # server stopped"
t=$(now); ABX_PORT=9381 ABX_PROFILE="$BASE/p1" abx snapshot 2>&1 | head -2; echo "exit=${PIPESTATUS[0]}"; since "$t"

echo; echo "## 2. port 9382 held by a server answering {\"webSocketDebuggerUrl\": null}"
python3 -c '
import http.server
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(b"{\"webSocketDebuggerUrl\": null}")
    def log_message(self, *a): pass
http.server.HTTPServer(("127.0.0.1", 9382), H).serve_forever()' & SRV2=$!
sleep 1
echo "\$ ABX_PORT=9382 ABX_PROFILE=\$BASE/p2 abx snapshot   # server pid $SRV2"
t=$(now); ABX_PORT=9382 ABX_PROFILE="$BASE/p2" abx snapshot 2>&1 | head -2; echo "exit=${PIPESTATUS[0]}"; since "$t"
left "$BASE/p2"
kill $SRV2; wait $SRV2 2>/dev/null

echo; echo "## 3. a Chrome on the profile without the debugging port, abx on 9383"
open -na "Google Chrome" --args --user-data-dir="$BASE/p3" --no-first-run --no-default-browser-check
for _ in $(seq 50); do [ -L "$BASE/p3/SingletonLock" ] && break; sleep 0.2; done
echo "SingletonLock -> $(readlink "$BASE/p3/SingletonLock")"
echo "\$ ABX_PORT=9383 ABX_PROFILE=\$BASE/p3 abx snapshot"
t=$(now); ABX_PORT=9383 ABX_PROFILE="$BASE/p3" abx snapshot 2>&1 | head -2; echo "exit=${PIPESTATUS[0]}"; since "$t"
left "$BASE/p3"

echo; echo "## 4. an abx-launched Chrome on 9384 paused 3 s"
ABX_PORT=9384 ABX_PROFILE="$BASE/p4" abx snapshot 2>&1 | head -1
P4=$(lockpid "$BASE/p4"); echo "pages before: $(pages 9384)"
kill -STOP "$P4"; (sleep 3; kill -CONT "$P4") &
echo "\$ ABX_PORT=9384 ABX_PROFILE=\$BASE/p4 abx snapshot   # Chrome pid $P4 stopped for 3 s"
t=$(now); ABX_PORT=9384 ABX_PROFILE="$BASE/p4" abx snapshot 2>&1 | head -1; echo "exit=${PIPESTATUS[0]}"; since "$t"
wait
echo "pages after:  $(pages 9384)"

echo; echo "## cleanup"
for p in p1 p2 p3 p4; do pid=$(lockpid "$BASE/$p"); [ -n "$pid" ] && kill "$pid" 2>/dev/null && echo "killed $p browser pid $pid"; done
sleep 3; pgrep -fl "$BASE" | cut -c1-120; echo "pgrep exit=${PIPESTATUS[0]} (1 = nothing left)"
rm -rf "$BASE"
