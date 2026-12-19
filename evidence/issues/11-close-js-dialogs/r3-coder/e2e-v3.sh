#!/bin/bash
# r3 coder: V3 repro (verifier's late.html: confirms 50 ms apart keep opening after the click's act ends).
# Usage: e2e-v3.sh <label>. Throwaway Chrome on 9361, throwaway profile, local pages only.
L=$1
SP=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v11r3-$L
rm -rf $SP; mkdir -p $SP
export ABX_PORT=9361 ABX_PROFILE=$SP/profile ABX_HOME=$SP/home ABX_PACE=0 ABX_AGENT=coder3
EV=$(cd "$(dirname "$0")" && pwd); ROOT=/Users/dphang/dev/agent-browser-wt/issue-11
P=$EV/e2e-v3-$L-probe.jsonl; : > $P
uv run --project $ROOT/abx python $ROOT/stealth-check/server.py $EV/www $P 8795 & SRV=$!
sleep 1; cd $ROOT; B=http://127.0.0.1:8795
now() { python3 -c 'import time;print(int(time.time()*1000))'; }
a() { local t0=$(now); echo "\$ abx $*   [start $t0]"; uv run --project abx abx "$@" 2>&1; local c=$?; echo "[exit $c] [end $(now)]"; }
for i in 1 2 3; do
  a open "$B/late.html?tag=acc$i"
  SNAP=$(uv run --project abx abx snapshot); R=$(echo "$SNAP" | grep 'button "Loop"' | grep -o 'e[0-9]*' | head -1)
  a click $R --dialog accept
  sleep 2
  a snapshot | head -3   # next command: what does the agent see for a dialog left open?
done
echo "--- page answers (probe log)"; grep '"page": *"late"' $P
echo "--- state file"; cat $ABX_HOME/agents/coder3.json; echo
pkill -f "$ABX_PROFILE"; kill $SRV
