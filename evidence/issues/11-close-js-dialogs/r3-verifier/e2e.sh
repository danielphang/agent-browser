#!/bin/bash
# r3 verifier e2e for #11: throwaway Chrome (port 9371, scratch profiles, a fresh one per section because a dialog left
# open blocks the tab), local pages in ./www served by stealth-check/server.py on 8797 (probe log e2e-probe.jsonl).
SP=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v11r3v
rm -rf $SP; mkdir -p $SP
export ABX_PORT=9371 ABX_PACE=0 ABX_AGENT=verify3
EV=$(cd "$(dirname "$0")" && pwd); ROOT=/Users/dphang/dev/agent-browser-wt/issue-11
P=$EV/e2e-probe.jsonl; : > $P
uv run --project $ROOT/abx python $ROOT/stealth-check/server.py $EV/www $P 8797 & SRV=$!
sleep 1; cd $ROOT; B=http://127.0.0.1:8797
now() { python3 -c 'import time;print(int(time.time()*1000))'; }
a() { local t0=$(now); echo "\$ abx $*   [start $t0]"; uv run --project abx abx "$@" 2>&1; local c=$?; local t1=$(now); echo "[exit $c] [end $t1] [$((t1-t0))ms]"; }
snap() { SNAP=$(uv run --project abx abx snapshot); }
ref() { echo "$SNAP" | grep "$1" | grep -o '\[e[0-9]*\]' | tr -d '[]' | tail -1; }
fresh() { pkill -f "$SP/profile" 2>/dev/null; sleep 2; export ABX_PROFILE=$SP/profile-$1 ABX_HOME=$SP/home-$1; echo; echo "=== $1: $2"; }

fresh E1 "dialog.html: alert, confirm (default dismiss), confirm --dialog accept, prompt --dialog accept"
a open "$B/dialog.html"; snap
a click $(ref 'button "Alert"');                       snap; echo "$SNAP" | grep -i 'result\|open ms'
a click $(ref 'button "Confirm"');                     snap; echo "$SNAP" | grep -i 'result\|open ms'
a click $(ref 'button "Confirm"') --dialog accept;     snap; echo "$SNAP" | grep -i 'result\|open ms'
a click $(ref 'button "Prompt"') --dialog accept;      snap; echo "$SNAP" | grep -i 'result\|open ms'

for mode in dismiss accept; do
fresh "E2-$mode" "r2 V3 re-check: confirms keep opening 50 ms apart after the click ends (--dialog $mode)"
a open "$B/late.html?tag=$mode"; snap
a click $(ref 'button "Loop"') --dialog $mode
echo "--- page answers right after the click (probe log)"; sleep 1; grep '"page":"late"' $P | grep "\"tag\|loop" | tail -8
echo "--- state file after the click"; cat $ABX_HOME/agents/verify3.json; echo
a snapshot
echo "--- page answers after the next command"; sleep 1; grep '"page":"late"' $P | tail -8
done

fresh E3 "r2 V4 re-check: back from a beforeunload page"
a open "$B/more.html"; snap
a click $(ref 'link "Go to leave page"'); snap
a type $(ref 'textbox "Field"') "hi"
a back
a back --dialog accept

fresh E4 "one click handler opens 4 short confirms synchronously (control), --dialog accept"
a open "$B/sync.html?tag=short"; snap
a click $(ref 'button "Four short"') --dialog accept
sleep 1; grep '"page":"sync"' $P

fresh E5 "one click handler opens 4 long (100+ char) confirms synchronously, --dialog accept"
a open "$B/sync.html?tag=long"; snap
a click $(ref 'button "Four long"') --dialog accept
sleep 6; echo "--- page answers (probe log)"; grep '"page":"sync"' $P | grep long
a snapshot
sleep 1; echo "--- page answers after next command"; grep '"page":"sync"' $P | grep long

pkill -f "$SP/profile"; kill $SRV
