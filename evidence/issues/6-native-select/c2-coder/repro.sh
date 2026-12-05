#!/bin/bash
# Fresh coder loop 3: re-run the verifier r3 V7/V8 reproductions (and V4, V9, V10) on the fixed branch.
# Throwaway Chrome 9356, probe server 8802 (not 9222, not the agent profile). Usage: repro.sh <scratch dir>
SP=$1; E=$(cd "$(dirname "$0")" && pwd); WT=/Users/dphang/dev/agent-browser-wt/issue-6; cd $WT
rm -rf $SP/www $SP/profile $SP/home; mkdir -p $SP; cp -R stealth-check/www $SP/www; cp $E/edge3.html $E/jump.html $SP/www/; : > $SP/probe.jsonl
python3 stealth-check/server.py $SP/www $SP/probe.jsonl 8802 & SRV=$!
trap 'kill $SRV; pkill -f "user-data-dir=$SP/profile"' EXIT
ENV="ABX_PORT=9356 ABX_PROFILE=$SP/profile ABX_HOME=$SP/home ABX_PACE=0 ABX_AGENT=c2"
A() { echo "\$ abx $*"; env $ENV uv run --project $WT/abx abx "$@" > $SP/out.txt 2>&1; rc=$?; grep -v '^screenshot:' $SP/out.txt; echo "[exit $rc]"; }
snap() { S=$(env $ENV uv run --project $WT/abx abx snapshot); }
ref() { echo "$S" | sed -n "s/.*$1 \"$2\"[^[]*\[\(e[0-9]*\)\].*/\1/p" | head -1; }
probe() { sleep 1.5; grep "\"tag\":\"$1\"" $SP/probe.jsonl | tail -1 | python3 -c "
import json,sys; l=json.loads(sys.stdin.read()); x=l['x']
print('probe', '$1', 'fields', {k: v for k, v in l['fields'].items() if k in ('go','rer','color','lock','shirt')},
      'keydowns', [(k['key'], k['el']) for k in x['keys'] if k['ty']=='d'],
      'changes', [(c['ty'], c['el'], c['value'], c['trusted']) for c in x.get('changes', [])], 'progFocus', x.get('progFocus'))"; }
for i in 1 2 3; do
  A open "http://127.0.0.1:8802/jump.html?tag=jc$i"; snap
  echo "=== V8 run $i: Go -> Canada (the wanted option navigates)"; A select $(ref combobox Go) Canada
  grep '"tag":"jumped"' $SP/probe.jsonl | tail -1 | python3 -c "import json,sys; l=json.loads(sys.stdin.read()); print('landed', l.get('url', l.get('href')), 'go field', l['fields'].get('go'))" 2>/dev/null
  probe jc$i
done
A open "http://127.0.0.1:8802/jump.html?tag=ju"; snap
echo "=== V4: Go -> United States (United Kingdom, passed on the way, navigates)"; A select $(ref combobox Go) "United States"; probe ju
for i in 1 2; do
  A open "http://127.0.0.1:8802/edge3.html?tag=rr$i"; snap
  echo "=== V7 run $i: Rerender -> United States (United Kingdom re-renders the select)"; A select $(ref combobox Rerender) "United States"; probe rr$i
done
A open "http://127.0.0.1:8802/edge3.html?tag=rc"; snap
echo "=== V7 reached: Rerender -> Canada (the wanted option re-renders the select)"; A select $(ref combobox Rerender) Canada; probe rc
A open "http://127.0.0.1:8802/edge3.html?tag=ed"; snap
echo "=== V9: Color -> Cobalt (display:none)"; A select $(ref combobox Color) Cobalt
echo "=== V10: Lock -> Two (fieldset disabled)"; A select $(ref combobox Lock) Two
echo "=== regression: Shirt -> Medium (placeholder disabled selected hidden)"; A select $(ref combobox Shirt) Medium
echo "=== regression: Color -> Cyan"; A select $(ref combobox Color) Cyan
probe ed
