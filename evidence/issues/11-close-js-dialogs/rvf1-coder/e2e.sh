#!/bin/bash
# rvf1 coder re-run of the r5 verifier e2e for #11 (narrowed round). Usage: e2e.sh <label> <abx project dir>
# Same reproduction on the branch and on origin/main (copy via git archive): throwaway Chrome on 9381, scratch
# profiles (fresh per section), local pages in ./www served by stealth-check/server.py on 8807.
LABEL=$1; PROJ=$2
SP=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v11rvf1-$LABEL
rm -rf $SP; mkdir -p $SP
export ABX_PORT=9381 ABX_PACE=0 ABX_AGENT=rvf1
EV=$(cd "$(dirname "$0")" && pwd); ROOT=/Users/dphang/dev/agent-browser-wt/issue-11
P=$EV/e2e-probe-$LABEL.jsonl; : > $P
uv run --project $ROOT/abx python $ROOT/stealth-check/server.py $EV/www $P 8807 & SRV=$!
sleep 1; cd $ROOT; B=http://127.0.0.1:8807
echo "abx project: $PROJ"
now() { python3 -c 'import time;print(int(time.time()*1000))'; }
a() { local t0=$(now); echo "\$ abx $*   [start $t0]"; uv run --project $PROJ abx "$@" 2>&1; local c=$?; local t1=$(now); echo "[exit $c] [end $t1] [$((t1-t0))ms]"; }
snap() { SNAP=$(uv run --project $PROJ abx snapshot 2>&1); }
ref() { echo "$SNAP" | grep "$1" | grep -o '\[e[0-9]*\]' | tr -d '[]' | tail -1; }
fresh() { pkill -f "$SP/profile" 2>/dev/null; sleep 2; export ABX_PROFILE=$SP/profile-$1 ABX_HOME=$SP/home-$1; echo; echo "=== $1: $2"; }

fresh E1 "Done-when: alert, confirm (default dismiss), confirm --dialog accept, prompt --dialog accept"
a open "$B/dialog.html"; snap
a click $(ref 'button "Alert"');                       snap; echo "$SNAP" | grep -i 'result\|open ms\|error'
a click $(ref 'button "Confirm"');                     snap; echo "$SNAP" | grep -i 'result\|open ms\|error'
a click $(ref 'button "Confirm"') --dialog accept;     snap; echo "$SNAP" | grep -i 'result\|open ms\|error'
a click $(ref 'button "Prompt"') --dialog accept;      snap; echo "$SNAP" | grep -i 'result\|open ms\|error'

fresh E5 "V5 re-check: one click handler opens 4 long (100+ char) confirms synchronously, --dialog accept"
a open "$B/sync.html?tag=long"; snap
a click $(ref 'button "Four long"') --dialog accept
sleep 6; echo "--- page answers (probe log)"; grep '"page":"sync"' $P | grep long
a snapshot
sleep 1; echo "--- page answers after next command"; grep '"page":"sync"' $P | grep long

pkill -f "$SP/profile"; kill $SRV
