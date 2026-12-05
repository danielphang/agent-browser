#!/bin/bash
# r2 verifier e2e for #11: throwaway Chrome (port 9351, scratch profile), local pages in ./www served by
# stealth-check/server.py on 8793 (probe log e2e-probe.jsonl). Each command prints wall-clock start (ms) and exit code.
SP=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v11r2
rm -rf $SP; mkdir -p $SP
export ABX_PORT=9351 ABX_PROFILE=$SP/profile ABX_HOME=$SP/home ABX_PACE=0 ABX_AGENT=verify2
EV=$(cd "$(dirname "$0")" && pwd); ROOT=/Users/dphang/dev/agent-browser-wt/issue-11
: > $EV/e2e-probe.jsonl
uv run --project $ROOT/abx python $ROOT/stealth-check/server.py $EV/www $EV/e2e-probe.jsonl 8793 & SRV=$!
sleep 1
cd $ROOT
B=http://127.0.0.1:8793
now() { python3 -c 'import time;print(int(time.time()*1000))'; }
a() { local t0=$(now); echo "\$ abx $*   [start $t0]"; uv run --project abx abx "$@" 2>&1; local c=$?; local t1=$(now); echo "[exit $c] [end $t1] [$(( (t1-t0) ))ms]"; }
snap() { SNAP=$(uv run --project abx abx snapshot); echo "$SNAP" | head -12; }
ref() { echo "$SNAP" | grep "$1" | grep -o '\[e[0-9]*\]' | tr -d '[]' | tail -1; }

echo "=== R1 late dialogs: page keeps opening confirms 50 ms apart after the click (6 total)"
a open "$B/late.html?tag=r1"; snap >/dev/null
a click $(ref 'button "Loop"')
sleep 3
echo "--- page answers so far (probe log)"; grep '"ev": *"answer"\|"ev":"answer"' $EV/e2e-probe.jsonl
a snapshot
sleep 2
echo "--- page answers after snapshot"; grep '"ev":"answer"' $EV/e2e-probe.jsonl
echo "=== R1b long-message loop (pause > 3 s close() timeout), --dialog accept"
pkill -f "$ABX_PROFILE"; sleep 2; export ABX_PROFILE=$ABX_PROFILE.b ABX_HOME=$ABX_HOME.b
a open "$B/late.html?tag=r1b"; snap >/dev/null
a click $(ref 'button "Long loop"') --dialog accept
sleep 1
echo "--- page answers so far"; grep '"ev":"answer"' $EV/e2e-probe.jsonl | grep long
a snapshot
sleep 2
echo "--- page answers after snapshot"; grep '"ev":"answer"' $EV/e2e-probe.jsonl | grep long
pkill -f "$ABX_PROFILE"; sleep 2; export ABX_PROFILE=$ABX_PROFILE.c ABX_HOME=$ABX_HOME.c
echo "=== R2 scroll whose scroll handler alerts"
a open "$B/more.html?tag=r2"; snap >/dev/null
a scroll down 400
echo "=== R3 prompt with no default text, --dialog accept -> empty string"
snap >/dev/null
a click $(ref 'button "Empty prompt"') --dialog accept
a text
echo "=== R4 back from a page with a beforeunload handler (after real typing gives activation)"
snap >/dev/null
a click $(ref 'link "Go to leave page"')
snap >/dev/null
a type $(ref 'textbox "Field"') "hi"
a back
a text
a back --dialog accept
a text
echo "=== R5 observe command afterwards (no dialog left)"
a snapshot
pkill -f "$ABX_PROFILE"
kill $SRV
