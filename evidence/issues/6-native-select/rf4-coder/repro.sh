#!/bin/bash
# Coder rf4 (#6, V12): the keydown-swallowing select that navigates (edge4 #hot), the V8 jump menu, the V4 guard and
# the issue proof, against abx from the branch worktree. Throwaway Chrome 9361, probe server 8805; never 9222 /
# ~/.agent-chrome. Pages: ../r4-verifier/{edge4,jump}.html. Usage: repro.sh <scratch dir>
SP=$1; V=$(cd "$(dirname "$0")/../r4-verifier" && pwd); WT=/Users/dphang/dev/agent-browser-wt/issue-6; cd $WT
echo "rev: $(git rev-parse HEAD)  dirty: $(git status --porcelain abx | tr '\n' ' ')"
rm -rf $SP/www $SP/profile $SP/home; mkdir -p $SP; cp -R $WT/stealth-check/www $SP/www; cp $V/edge4.html $V/jump.html $SP/www/; : > $SP/probe.jsonl
python3 $WT/stealth-check/server.py $SP/www $SP/probe.jsonl 8805 & SRV=$!
trap 'kill $SRV; pkill -f "user-data-dir=$SP/profile"' EXIT
ENV="ABX_PORT=9361 ABX_PROFILE=$SP/profile ABX_HOME=$SP/home ABX_PACE=0 ABX_AGENT=c4"
A() { echo "\$ abx $*"; env $ENV uv run --project $WT/abx abx "$@" > $SP/out.txt 2>&1; rc=$?; grep -v '^screenshot:' $SP/out.txt; echo "[exit $rc]"; }
snap() { S=$(env $ENV uv run --project $WT/abx abx snapshot); }
ref() { echo "$S" | sed -n "s/.*$1 \"$2\"[^[]*\[\(e[0-9]*\)\].*/\1/p" | head -1; }
probe() { sleep 1.5; grep "\"tag\":\"$1\"" $SP/probe.jsonl | tail -1 | python3 -c "
import json,sys; l=json.loads(sys.stdin.read()); x=l['x']
print('probe', '$1', 'fields', {k: v for k, v in l['fields'].items() if k in ('go','hot','country')},
      'keydowns', [(k['key'], k['el']) for k in x['keys'] if k['ty']=='d'],
      'changes', [(c['ty'], c['el'], c['value'], c['trusted']) for c in x.get('changes', [])])"; }
landed() { sleep 1; grep "\"tag\":\"$1\"" $SP/probe.jsonl | tail -1 | python3 -c "import json,sys; l=json.loads(sys.stdin.read()); print('landed', 'fields', {k:v for k,v in l['fields'].items() if k in ('hot','hotwas')})" 2>/dev/null || echo "no probe line tagged $1"; }
A open "http://127.0.0.1:8805/edge4.html?tag=hot"; snap
echo "=== V12: Hot -> Canada (keydown handler swallows the key and navigates; nothing selected)"; A select $(ref combobox Hot) Canada; probe hot; landed hotnav
for i in 1 2; do
  A open "http://127.0.0.1:8805/jump.html?tag=jc$i"; snap
  echo "=== V8 run $i: Go -> Canada (the wanted option navigates)"; A select $(ref combobox Go) Canada; probe jc$i
done
A open "http://127.0.0.1:8805/jump.html?tag=ju"; snap
echo "=== V4 guard: Go -> United States (United Kingdom, passed on the way, navigates)"; A select $(ref combobox Go) "United States"; probe ju
A open "http://127.0.0.1:8805/select.html?tag=base"; snap
echo "=== issue proof: Country -> United States on select.html"; A select $(ref combobox Country) "United States"; probe base
