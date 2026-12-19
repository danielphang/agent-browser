#!/bin/bash
# Verifier r1 proof for #6. Throwaway Chrome on 9351 (scratch profile), local server on 8799 serving a scratch copy of
# stealth-check/www plus edge.html (beside this file). Usage: verify.sh <scratch dir>
SP=$1; E=$(cd "$(dirname "$0")" && pwd); WT=/Users/dphang/dev/agent-browser-wt/issue-6; cd $WT
rm -rf $SP/www; cp -R stealth-check/www $SP/www; cp $E/edge.html $SP/www/; : > $SP/probe.jsonl
python3 stealth-check/server.py $SP/www $SP/probe.jsonl 8799 & SRV=$!
trap 'kill $SRV; pkill -f "user-data-dir=$SP/profile"' EXIT
A() { echo "\$ abx $*"; env ABX_PORT=9351 ABX_PROFILE=$SP/profile ABX_HOME=$SP/home ABX_PACE=0 ABX_AGENT=vf uv run --project $WT/abx abx "$@" 2>&1; echo "[exit $?]"; }
ref() { echo "$S" | sed -n "s/.*$1 \"$2\" \[\(e[0-9]*\)\].*/\1/p" | head -1; }
echo "frontmost: $(lsappinfo info -only bundleid "$(lsappinfo front)" | grep bundleID)"
sleep 0.5
probe() { sleep 1.5; echo "--- probe tag=$1 (latest line)"; grep "\"tag\":\"$1\"" $SP/probe.jsonl | tail -1 | python3 -c "
import json,sys; l=json.loads(sys.stdin.read()); x=l['x']
print('fields', l['fields'])
for c in x['changes']: print('change', c)
print('keydowns', ''.join(k['key'] if len(k['key'])==1 else '<'+k['key']+'>' for k in x['keys'] if k['ty']=='d'))
print('key targets', sorted({k['el'] for k in x['keys']}))
for c in x['clicks']: print('click', {k: c.get(k) for k in ('el','moves','buttons','hold','clicked')})
print('untrustedInput', l['untrustedInput'], 'cdpEver', l['cdpEver'], 'webdriver', l['webdriver'], 'progFocus', x['progFocus'], x['progFocusLog'])
"; }
# 1. the issue's own page: country/size
A open 'http://127.0.0.1:8799/select.html?tag=v1'
S=$(A snapshot); echo "$S"; C=$(ref combobox Country); Z=$(ref combobox Size)
A select $C "United States"
A select $C Canada
A select $C "UNITED KINGDOM"
A select $Z Medium
A select $Z Medium
A select $Z Huge
probe v1
# 2. edge cases
A open 'http://127.0.0.1:8799/edge.html?tag=v2'
S=$(A snapshot); echo "$S"
D=$(ref combobox Day); M=$(ref combobox Month); P=$(ref combobox Prefix); L=$(ref combobox Labelled); G=$(ref combobox Grouped); N=$(ref combobox Names)
A select $D 31
A select $D 11
A select $D 22
A select $D 2
A select $M 11
A select $P Can
A select $P Cameroon
A select $L Bravo
A select $L "Zulu text"
A select $G "Sri Lanka"
A select $N Aaron
A select $N Aab
probe v2
