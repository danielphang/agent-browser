#!/bin/bash
# Verifier e2e for #11 on a throwaway Chrome (port 9347, scratch profile) and local pages in ./www (server.py, port 8791).
SP=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v11
rm -rf $SP; mkdir -p $SP
export ABX_PORT=9347 ABX_PROFILE=$SP/profile ABX_HOME=$SP/home ABX_PACE=0 ABX_AGENT=verify
EV=$(cd "$(dirname "$0")" && pwd); ROOT=/Users/dphang/dev/agent-browser-wt/issue-11
: > $EV/e2e-probe.jsonl
uv run --project $ROOT/abx python $ROOT/stealth-check/server.py $EV/www $EV/e2e-probe.jsonl 8791 & SRV=$!
sleep 1
cd $ROOT
B=http://127.0.0.1:8791
a() { echo "\$ abx $*"; local t0=$(python3 -c 'import time;print(time.time())'); uv run --project abx abx "$@" 2>&1; local c=$?; echo "[exit $c] [$(python3 -c "import time;print(round(time.time()-$t0,2))")s]"; }
snap() { SNAP=$(uv run --project abx abx snapshot); echo "$SNAP"; }
ref() { echo "$SNAP" | grep "$1" | grep -o '\[e[0-9]*\]' | tr -d '[]' | tail -1; }
res() { a text | grep -E 'result|chain|late|long|submit|onload|frame' ; }

echo "=== V1 open a page that alerts during load"
a open "$B/onload.html?tag=v1"
a text
echo "=== V2 one click opens alert, confirm(unicode), prompt in sequence (default dismiss)"
a open "$B/chain.html?tag=v2"; snap
a click $(ref 'button "Chain"')
a text
echo "=== V3 same with --dialog accept"
a click $(ref 'button "Chain"') --dialog accept
a text
echo "=== V4 400-char confirm message (pause cap)"
a click $(ref 'button "Long"')
a text
echo "=== V5 type triggers alert on 2nd char"
a type $(ref 'textbox "Field"') "abc"
a text
echo "=== V6 press Enter submits a form with confirm"
a type $(ref 'textbox "Enter field"') "x"
a press Enter --dialog accept
a text
echo "=== V9 iframes: same-origin and cross-site (OOPIF) confirm, click by point"
a open "$B/frames.html?tag=v9"
a click 200,75 --dialog accept
a click 200,275 --dialog accept
a screenshot $EV/v9-frames.png
echo "=== V10 observe command with no dialog after all of this"
a snapshot
echo "--- fresh Chrome (kill previous throwaway, new profile)"; pkill -f "$ABX_PROFILE"; sleep 2; export ABX_PROFILE=$ABX_PROFILE.x ABX_HOME=$ABX_HOME.x
echo "=== V8 link opens new tab whose page alerts on load"
a open "$B/chain.html?tag=v8"; snap >/dev/null
a click $(ref 'link "New tab with alert"')
a snapshot
a text
echo "--- fresh Chrome (kill previous throwaway, new profile)"; pkill -f "$ABX_PROFILE"; sleep 2; export ABX_PROFILE=$ABX_PROFILE.x ABX_HOME=$ABX_HOME.x
echo "=== V7 late alert (3 s after click) -> expected hand-off on next command"
a open "$B/chain.html?tag=v7"; snap >/dev/null
a click $(ref 'button "Late"')
a snapshot
echo "(manual: dialog left open; check status next)"
a text
pkill -f "$ABX_PROFILE"
kill $SRV
