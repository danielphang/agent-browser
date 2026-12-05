#!/bin/bash
# Proof for #6 with the implemented `abx select`: throwaway Chrome on 9347 (scratch profile), local server on 8797
# serving stealth-check/www (probe log at $SP/probe.jsonl). AX state read with ax.py (beside this file).
SP=$1; E=$(cd "$(dirname "$0")" && pwd); cd /Users/dphang/dev/agent-browser-wt/issue-6
A() { echo "\$ abx $*"; $SP/abx.sh "$@"; }
AX() { echo "\$ ax.py (combobox AX: expanded must be False)"; uv run --project abx python $E/ax.py $SP/home/agents/sp.json | grep combobox; }
ref() { echo "$S" | sed -n "s/.*$1 \"$2\" \[\(e[0-9]*\)\].*/\1/p"; }
echo "frontmost: $(lsappinfo info -only bundleid "$(lsappinfo front)" | grep bundleID)"
A open 'http://127.0.0.1:8797/select.html?tag=proof'
S=$(A snapshot); echo "$S"; C=$(ref combobox Country); Z=$(ref combobox Size); H=$(ref heading "Select page")
A select $C France; AX
A select $C "United States"; AX
A select $C "united kingdom"; AX
A select $C "Uruguay"; AX
A select $Z Huge; AX
A select $Z Large; AX
A select $Z Large
A select $H Large
A select 300,200 Large
A open 'http://127.0.0.1:8797/select.html?tag=proof2'
A select $C France
sleep 1.5
echo "--- probe (tag=proof, latest line)"
grep '"tag":"proof"' $SP/probe.jsonl | tail -1 | python3 -c "
import json,sys; l=json.loads(sys.stdin.read()); x=l['x']
print('fields', l['fields'])
for c in x['changes']: print('change', c)
print('keydowns', ''.join(k['key'] if len(k['key'])==1 else '<'+k['key']+'>' for k in x['keys'] if k['ty']=='d'))
print('key targets', sorted({k['el'] for k in x['keys']}))
for c in x['clicks']: print('click', {k: c[k] for k in ('el','moves','buttons','hold','upButtons','clicked','vis','focus')})
print('untrustedInput', l['untrustedInput'], 'cdpEver', l['cdpEver'], 'webdriver', l['webdriver'], 'progFocus', x['progFocus'], x['progFocusLog'], 'scrollNoWheel', x['scrollNoWheel'], 'inputHidden', l['inputHidden'], 'inputUnfocused', l['inputUnfocused'])
"
