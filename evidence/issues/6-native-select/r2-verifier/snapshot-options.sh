#!/bin/bash
# Verifier r2: does the snapshot list the hidden option (Cherry) and the option in a disabled optgroup (Mars)?
# Then: abx select of Mars again on a fresh page, to show the select is left on another option with a trusted change.
SP=$1; E=$(cd "$(dirname "$0")" && pwd); WT=/Users/dphang/dev/agent-browser-wt/issue-6; cd $WT
rm -rf $SP/www $SP/profile $SP/home; cp -R stealth-check/www $SP/www; cp $E/edge2.html $SP/www/; : > $SP/probe.jsonl
python3 stealth-check/server.py $SP/www $SP/probe.jsonl 8798 & SRV=$!
trap 'kill $SRV; pkill -f "user-data-dir=$SP/profile"' EXIT
ENV="ABX_PORT=9352 ABX_PROFILE=$SP/profile ABX_HOME=$SP/home ABX_PACE=0 ABX_AGENT=vf"
A() { echo "\$ abx $*"; env $ENV uv run --project $WT/abx abx "$@" 2>&1; echo "[exit $?]"; }
A open 'http://127.0.0.1:8798/edge2.html?tag=so'
A snapshot | grep -E -A6 'combobox "(Planet|Fruit)"'
A select e5 Mars
sleep 1.5; grep '"tag":"so"' $SP/probe.jsonl | tail -1 | python3 -c "
import json,sys; l=json.loads(sys.stdin.read())
print('fields.planet', l['fields']['planet']); print('changes', [(c['ty'], c['value'], c['trusted']) for c in l['x']['changes']])"
