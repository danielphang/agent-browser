#!/bin/bash
# Coder r2 e2e for #11: V2 (dialog order) and V8 (new-tab alert) on a throwaway Chrome (port 9347, scratch profile),
# local pages from ../r1-verifier/www served by stealth-check/server.py on port 8791.
SP=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/c11r2
rm -rf $SP; mkdir -p $SP
export ABX_PORT=9347 ABX_PROFILE=$SP/profile ABX_HOME=$SP/home ABX_PACE=0 ABX_AGENT=verify
EV=$(cd "$(dirname "$0")" && pwd); ROOT=/Users/dphang/dev/agent-browser-wt/issue-11
P=$EV/e2e-probe-$1.jsonl; : > $P
uv run --project $ROOT/abx python $ROOT/stealth-check/server.py $EV/../r1-verifier/www $P 8791 & SRV=$!
sleep 1
cd $ROOT
B=http://127.0.0.1:8791
a() { echo "\$ abx $*"; local t0=$(python3 -c 'import time;print(time.time())'); uv run --project abx abx "$@" 2>&1; local c=$?; echo "[exit $c] [$(python3 -c "import time;print(round(time.time()-$t0,2))")s]"; }
snap() { SNAP=$(uv run --project abx abx snapshot); }
ref() { echo "$SNAP" | grep "$1" | grep -o '\[e[0-9]*\]' | tr -d '[]' | tail -1; }
echo "=== V2 one click opens alert, confirm, prompt (default dismiss)"
a open "$B/chain.html?tag=v2"; snap
a click $(ref 'button "Chain"')
echo "=== V8 link opens new tab whose page alerts on load"
a open "$B/chain.html?tag=v8"; snap
a click $(ref 'link "New tab with alert"')
a snapshot
pkill -f "$ABX_PROFILE"
kill $SRV
