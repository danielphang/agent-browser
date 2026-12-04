#!/bin/bash
# Verifier r2 for #6: re-prove V1 fix and hunt new paths. Throwaway Chrome on 9352 (scratch profile), local server on
# 8798 serving a scratch copy of stealth-check/www plus edge2.html, jump.html (beside this file). Usage: verify.sh <scratch>
SP=$1; E=$(cd "$(dirname "$0")" && pwd); WT=/Users/dphang/dev/agent-browser-wt/issue-6; cd $WT
rm -rf $SP/www $SP/profile $SP/home; cp -R stealth-check/www $SP/www; cp $E/edge2.html $E/jump.html $SP/www/; : > $SP/probe.jsonl
python3 stealth-check/server.py $SP/www $SP/probe.jsonl 8798 & SRV=$!
trap 'kill $SRV; pkill -f "user-data-dir=$SP/profile"' EXIT
ENV="ABX_PORT=9352 ABX_PROFILE=$SP/profile ABX_HOME=$SP/home ABX_PACE=0 ABX_AGENT=vf"
A() { echo "\$ abx $*"; env $ENV uv run --project $WT/abx abx "$@" 2>&1 | grep -v '^url='; echo "[exit ${PIPESTATUS[0]}]"; }
AX() { uv run --project $WT/abx python $E/ax.py $SP/home/agents/vf.json | grep -E "\"?$1"; }
snap() { S=$(env $ENV uv run --project $WT/abx abx snapshot); }
ref() { echo "$S" | sed -n "s/.*$1 \"$2\" \[\(e[0-9]*\)\].*/\1/p" | head -1; }
probe() { sleep 1.5; echo "--- probe tag=$1 (latest line)"; grep "\"tag\":\"$1\"" $SP/probe.jsonl | tail -1 | python3 -c "
import json,sys; l=json.loads(sys.stdin.read()); x=l['x']
print('fields', l['fields'])
for c in x['changes']: print('change', c['ty'], c['el'], repr(c['value']), 'trusted' if c['trusted'] else 'UNTRUSTED', c['wall'])
d=[k for k in x['keys'] if k['ty']=='d']
print('keydowns', [(k['key'], k['el'], k['wall']) for k in d])
print('max gap between consecutive keydowns (ms) per select:', {e: max([b-a for a,b in zip(w,w[1:])] or [0]) for e in {k['el'] for k in d} for w in [[k['wall'] for k in d if k['el']==e]]})
print('untrustedInput', l['untrustedInput'], 'cdpEver', l['cdpEver'], 'webdriver', l['webdriver'], 'progFocus', x['progFocus'], x['progFocusLog'])
"; }
echo "frontmost: $(lsappinfo info -only bundleid "$(lsappinfo front)" | grep bundleID)"
A open 'http://127.0.0.1:8798/edge2.html?tag=e2'; snap; echo "$S" | grep -E 'combobox'
for case in "State|New York" "State|New Jersey" "Zone|(GMT-05:00) Indiana (East)" "Zone|(GMT-05:00) Eastern Time (US & Canada)" \
  "Price|\$100" "Price|\$10" "Cell|AA Battery" "Cell|A Battery" "Cell|AAA Battery" "Town|Zug" "Town|Zug 2" \
  "Year|2030" "Year|2034" "Year|2031" "Day|11" "Day|29" "Day|2" "Day|22" "Day|3" "Mon|Jun" "Mon|Jul" "Mon|Jan" \
  "Fruit|Coconut" "Fruit|Cherry" "Planet|Mars" "Planet|Venus"; do
  name=${case%%|*}; opt=${case#*|}; echo "=== case: $name -> '$opt'"; sleep 1.5
  A select $(ref combobox $name) "$opt"; AX "$name"
done
probe e2
echo "=== jump menu: onchange navigates on the first change"
A open 'http://127.0.0.1:8798/jump.html?tag=jump'; snap; echo "$S" | grep combobox
A select $(ref combobox Go) "United States"
sleep 2; A snapshot | head -3
echo "--- probe lines for jump/jumped"; grep -E '"tag":"jump(ed)?"' $SP/probe.jsonl | python3 -c "
import json,sys
for line in sys.stdin:
  l=json.loads(line); print(l.get('tag'), l.get('page', l.get('url','')), 'fields', l['fields'], 'changes', [(c['ty'],c['value']) for c in l['x']['changes']], 'untrusted', l['untrustedInput'])" | sort -u
