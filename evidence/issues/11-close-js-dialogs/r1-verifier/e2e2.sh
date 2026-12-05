#!/bin/bash
# Follow-ups: V7b late alert with a wait (documented hand-off); V8-main: new-tab-alert case on main's abx (baseline).
SP=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v11b
rm -rf $SP; mkdir -p $SP
export ABX_PORT=9348 ABX_PROFILE=$SP/profile ABX_HOME=$SP/home ABX_PACE=0 ABX_AGENT=verify
EV=$(cd "$(dirname "$0")" && pwd); ROOT=/Users/dphang/dev/agent-browser-wt/issue-11; MAIN=/Users/dphang/dev/agent-browser
uv run --project $ROOT/abx python $ROOT/stealth-check/server.py $EV/www $EV/e2e2-probe.jsonl 8792 & SRV=$!
sleep 1; B=http://127.0.0.1:8792
run() { local P=$1; shift; echo "\$ [$P] abx $*"; local t0=$(python3 -c 'import time;print(time.time())'); uv run --project $P/abx abx "$@" 2>&1; local c=$?; echo "[exit $c] [$(python3 -c "import time;print(round(time.time()-$t0,2))")s]"; }
ref() { echo "$SNAP" | grep "$1" | grep -o '\[e[0-9]*\]' | tr -d '[]' | tail -1; }
echo "branch HEAD: $(git -C $ROOT rev-parse --short HEAD)  main HEAD: $(git -C $MAIN rev-parse --short HEAD) ($(git -C $MAIN branch --show-current))"
echo "=== V7b late alert (3 s after click), wait 5 s, then snapshot (branch)"
run $ROOT open "$B/chain.html?tag=v7b"; SNAP=$(uv run --project $ROOT/abx abx snapshot)
run $ROOT click $(ref 'button "Late"')
sleep 5
run $ROOT snapshot
run $ROOT click $(ref 'button "Chain"')
pkill -f "$ABX_PROFILE"; sleep 2; export ABX_PROFILE=$ABX_PROFILE.x ABX_HOME=$ABX_HOME.x
echo "=== V8-main: link opens new tab whose page alerts on load, with main's abx (baseline)"
run $MAIN open "$B/chain.html?tag=v8m"; SNAP=$(uv run --project $MAIN/abx abx snapshot)
run $MAIN click $(ref 'link "New tab with alert"')
pkill -f "$ABX_PROFILE"; sleep 2; export ABX_PROFILE=$ABX_PROFILE.x ABX_HOME=$ABX_HOME.x
echo "=== V1-main: open a page that alerts on load, with main's abx (baseline)"
run $MAIN open "$B/onload.html?tag=v1m"
pkill -f "$ABX_PROFILE"
kill $SRV
