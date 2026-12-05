#!/bin/bash
# R1 repeat with --dialog accept: does a confirm answered during close() get accepted without a report line?
SP=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v11r2a
rm -rf $SP; mkdir -p $SP
export ABX_PORT=9352 ABX_PROFILE=$SP/profile ABX_HOME=$SP/home ABX_PACE=0 ABX_AGENT=verify2a
EV=$(cd "$(dirname "$0")" && pwd); ROOT=/Users/dphang/dev/agent-browser-wt/issue-11
: > $EV/e2e-r1accept-probe.jsonl
uv run --project $ROOT/abx python $ROOT/stealth-check/server.py $EV/www $EV/e2e-r1accept-probe.jsonl 8794 & SRV=$!
sleep 1; cd $ROOT; B=http://127.0.0.1:8794
now() { python3 -c 'import time;print(int(time.time()*1000))'; }
a() { local t0=$(now); echo "\$ abx $*   [start $t0]"; uv run --project abx abx "$@" 2>&1; local c=$?; echo "[exit $c] [end $(now)]"; }
for i in 1 2 3; do
  a open "$B/late.html?tag=acc$i"
  SNAP=$(uv run --project abx abx snapshot); R=$(echo "$SNAP" | grep 'button "Loop"' | grep -o 'e[0-9]*' | head -1)
  a click $R --dialog accept
  sleep 2
done
echo "--- page answers (probe log)"; grep '"page": *"late"' $EV/e2e-r1accept-probe.jsonl
pkill -f "$ABX_PROFILE"; kill $SRV
