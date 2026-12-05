#!/bin/bash
# Verifier r3: is "Go -> Canada" (target reached with the first key, its onchange navigates) reported as an error every
# time? And re-run the re-render case. Throwaway Chrome 9354, server 8800. Usage: jump-repeat.sh <scratch dir>
SP=$1; E=$(cd "$(dirname "$0")" && pwd); WT=/Users/dphang/dev/agent-browser-wt/issue-6; cd $WT
rm -rf $SP/www $SP/profile $SP/home; mkdir -p $SP; cp -R stealth-check/www $SP/www; cp $E/edge3.html $E/jump.html $SP/www/; : > $SP/probe.jsonl
python3 stealth-check/server.py $SP/www $SP/probe.jsonl 8800 & SRV=$!
trap 'kill $SRV; pkill -f "user-data-dir=$SP/profile"' EXIT
ENV="ABX_PORT=9354 ABX_PROFILE=$SP/profile ABX_HOME=$SP/home ABX_PACE=0 ABX_AGENT=v3"
A() { echo "\$ abx $*"; env $ENV uv run --project $WT/abx abx "$@" > $SP/out.txt 2>&1; rc=$?; grep -v '^screenshot:' $SP/out.txt; echo "[exit $rc]"; }
snap() { S=$(env $ENV uv run --project $WT/abx abx snapshot); }
ref() { echo "$S" | sed -n "s/.*$1 \"$2\" \[\(e[0-9]*\)\].*/\1/p" | head -1; }
for i in 1 2 3; do
  A open "http://127.0.0.1:8800/jump.html?tag=jr$i"; snap
  echo "=== run $i: Go -> Canada"; A select $(ref combobox Go) Canada
done
for i in 1 2; do
  A open "http://127.0.0.1:8800/edge3.html?tag=rr$i"; snap
  echo "=== run $i: Rerender -> United States"; A select $(ref combobox Rerender) "United States"
  sleep 1.5; grep "\"tag\":\"rr$i\"" $SP/probe.jsonl | tail -1 | python3 -c "
import json,sys; l=json.loads(sys.stdin.read()); x=l['x']
print('rer value', l['fields']['rer'], 'keydowns by element', [(k['key'], k['el']) for k in x['keys'] if k['ty']=='d'])"
done
