#!/bin/bash
# c2 verifier e2e for #11 (derived from c2-coder/e2e.sh; same pages). Usage: e2e.sh <label> <abx project dir>
# Throwaway Chrome on 9384, scratch profiles (fresh per section), local pages in ./www (copied from rvf1-verifier/www)
# served by stealth-check/server.py on 8810. Every abx call is wrapped in `timeout 120` so a hang shows as exit 124.
LABEL=$1; PROJ=$2
SP=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/c2v-e2e-$LABEL
rm -rf $SP; mkdir -p $SP
export ABX_PORT=9384 ABX_PACE=0 ABX_AGENT=c2v
EV=$(cd "$(dirname "$0")" && pwd); ROOT=/Users/dphang/dev/agent-browser-wt/issue-11
P=$EV/e2e-probe-$LABEL.jsonl; : > $P
uv run --project $ROOT/abx python $ROOT/stealth-check/server.py $EV/www $P 8810 & SRV=$!
sleep 1; cd $ROOT; B=http://127.0.0.1:8810
echo "abx project: $PROJ  ($(git -C $PROJ rev-parse HEAD 2>/dev/null || cat $PROJ/SHA)) dirty: $(git -C $PROJ status --short -- abx/abx 2>/dev/null | wc -l)"
now() { python3 -c 'import time;print(int(time.time()*1000))'; }
a() { local t0=$(now); echo "\$ abx $*   [start $t0]"; timeout 120 uv run --project $PROJ abx "$@" 2>&1; local c=$?; local t1=$(now); echo "[exit $c] [end $t1] [$((t1-t0))ms]"; }
snap() { SNAP=$(timeout 60 uv run --project $PROJ abx snapshot 2>&1); }
ref() { echo "$SNAP" | grep "$1" | grep -o '\[e[0-9]*\]' | tr -d '[]' | tail -1; }
fresh() { pkill -f "$SP/profile" 2>/dev/null; sleep 2; export ABX_PROFILE=$SP/profile-$1 ABX_HOME=$SP/home-$1; echo; echo "=== $1: $2"; }

if true; then
fresh E1 "Done-when: alert, confirm (default dismiss), confirm --dialog accept, prompt --dialog accept"
a open "$B/dialog.html"; snap
a click $(ref 'button "Alert"');                       snap; echo "$SNAP" | grep -i 'result\|error'
a click $(ref 'button "Confirm"');                     snap; echo "$SNAP" | grep -i 'result\|error'
a click $(ref 'button "Confirm"') --dialog accept;     snap; echo "$SNAP" | grep -i 'result\|error'
a click $(ref 'button "Prompt"') --dialog accept;      snap; echo "$SNAP" | grep -i 'result\|error'

fresh E5 "R1 regression: one click handler opens 4 long (100+ char) confirms synchronously, --dialog accept"
a open "$B/sync.html?tag=long"; snap
a click $(ref 'button "Four long"') --dialog accept
sleep 3; echo "--- page answers (probe log)"; grep '"page":"sync"' $P | grep long
a snapshot
fi

fresh E6 "R5/RV1: a page that re-asks until OK (while(!confirm())) under default --dialog dismiss"
a open "$B/nag.html"; snap
a click $(ref 'button "Nag"')
echo "--- nag answers seen by the page: $(grep -c '"page":"nag"' $P)"; grep '"page":"nag"' $P | tail -3
a snapshot

pkill -f "$SP/profile"; kill $SRV
