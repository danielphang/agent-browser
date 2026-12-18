#!/bin/bash
# r2 review: the issue's Done-when real half at HEAD. python3 -m http.server holds 127.0.0.1:9383; abx snapshot on a
# throwaway profile must print the port-in-use error in < 2 s and leave no lock and no Chrome. No second run (that
# would launch a Chrome); local only, never 9222.
ROOT=$(cd "$(dirname "$0")/../../../.." && pwd)
BASE=$(cd "$(mktemp -d "${TMPDIR:-/tmp}/abx177r2.XXXXXX")" && pwd)
echo "# abx at $(git -C "$ROOT" rev-parse --short HEAD); scratch $BASE"
(cd "$BASE" && exec python3 -m http.server 9383 --bind 127.0.0.1 >/dev/null 2>&1) & SRV=$!
sleep 1
echo "\$ ABX_PORT=9383 ABX_PROFILE=\$BASE/p abx snapshot   # http.server pid $SRV holds the port"
t=$(python3 -c 'import time; print(time.time())')
ABX_PORT=9383 ABX_PROFILE="$BASE/p" ABX_HOME="$BASE/home" uv run --project "$ROOT/abx" abx snapshot | head -2; echo "exit=${PIPESTATUS[0]}"
python3 -c "import time; print(f'elapsed={time.time()-$t:.2f}s (includes uv startup)')"
readlink "$BASE/p/SingletonLock"; echo "readlink exit=$? (1 = no lock)"
pgrep -fl "user-data-dir=$BASE/p" | cut -c1-160; echo "pgrep exit=${PIPESTATUS[0]} (1 = no Chrome on the profile)"
kill $SRV; wait $SRV 2>/dev/null
rm -rf "$BASE"
