#!/bin/bash
# Verifier r3 for #6: independently re-prove V3/V4/V6 fixes and hunt new paths. Throwaway Chrome on 9354 (scratch
# profile), local server on 8800 serving a scratch copy of stealth-check/www + edge2/edge3/jump.html (beside this file).
# Usage: verify.sh <scratch dir>
SP=$1; E=$(cd "$(dirname "$0")" && pwd); WT=/Users/dphang/dev/agent-browser-wt/issue-6; cd $WT
echo "git HEAD: $(git rev-parse --short HEAD) dirty: $(git status --porcelain abx | tr '\n' ' ')"
rm -rf $SP/www $SP/profile $SP/home; mkdir -p $SP; cp -R stealth-check/www $SP/www; cp $E/edge2.html $E/edge3.html $E/jump.html $SP/www/; : > $SP/probe.jsonl
python3 stealth-check/server.py $SP/www $SP/probe.jsonl 8800 & SRV=$!
trap 'kill $SRV; pkill -f "user-data-dir=$SP/profile"' EXIT
ENV="ABX_PORT=9354 ABX_PROFILE=$SP/profile ABX_HOME=$SP/home ABX_PACE=0 ABX_AGENT=v3"
A() { echo "\$ abx $*"; env $ENV uv run --project $WT/abx abx "$@" 2>&1 | grep -v '^screenshot:'; echo "[exit ${PIPESTATUS[0]}]"; }
snap() { S=$(env $ENV uv run --project $WT/abx abx snapshot); }
ref() { echo "$S" | sed -n "s/.*$1 \"$2\" \[\(e[0-9]*\)\].*/\1/p" | head -1; }
probe() { sleep 1.5; echo "--- probe tag=$1 (latest line)"; grep "\"tag\":\"$1\"" $SP/probe.jsonl | tail -1 | python3 -c "
import json,sys; l=json.loads(sys.stdin.read()); x=l['x']
print('fields', l['fields'])
for c in x['changes']: print('change', c['ty'], c['el'], repr(c['value']), 'trusted' if c['trusted'] else 'UNTRUSTED')
d=[k for k in x['keys'] if k['ty']=='d']
print('keydowns', [(k['key'], k['el']) for k in d])
print('untrustedInput', l['untrustedInput'], 'cdpEver', l['cdpEver'], 'webdriver', l['webdriver'], 'progFocus', x['progFocus'], x['progFocusLog'])
"; }
echo "frontmost: $(lsappinfo info -only bundleid "$(lsappinfo front)" | grep bundleID)"
echo "##### re-prove r3 fixes on edge2"
A open 'http://127.0.0.1:8800/edge2.html?tag=e2'; snap; echo "$S" | grep -E 'combobox|"(Mars|Cherry)"'
echo "=== V3 Planet -> Mars (optgroup disabled)"; A select $(ref combobox Planet) Mars
echo "=== V6 Fruit -> Cherry (hidden attr)"; sleep 1.5; A select $(ref combobox Fruit) Cherry
echo "=== regression Planet -> Venus, Fruit -> Coconut, Day -> 11, Town -> Zug"
for c in "Planet|Venus" "Fruit|Coconut" "Day|11" "Town|Zug"; do sleep 1.5; A select $(ref combobox ${c%%|*}) "${c#*|}"; done
probe e2
echo "##### new paths on edge3"
A open 'http://127.0.0.1:8800/edge3.html?tag=e3'; snap; echo "$S" | grep -E 'combobox|option'
echo "=== Shirt -> Medium (selected placeholder is disabled+hidden)"; A select $(ref combobox Shirt) Medium
echo "=== Shirt -> Choose a size (placeholder itself)"; sleep 1.5; A select $(ref combobox Shirt) "Choose a size"
echo "=== Color -> Cobalt (display:none via CSS, not the hidden attribute)"; sleep 1.5; A select $(ref combobox Color) Cobalt
echo "=== Color -> Cyan (passes Cobalt?)"; sleep 1.5; A select $(ref combobox Color) Cyan
echo "=== Lock -> Two (select inside <fieldset disabled>)"; sleep 1.5; A select $(ref combobox Lock) Two
echo "=== Grouped -> Spain (enabled optgroup)"; sleep 1.5; A select $(ref combobox Grouped) Spain
echo "=== Grouped -> Spain again (already selected: no input expected)"; sleep 1.5; A select $(ref combobox Grouped) spain
echo "=== Rerender -> United States (change handler replaces the select, same URL)"; sleep 1.5; A select $(ref combobox Rerender) "United States"
probe e3
echo "##### jump menu"
A open 'http://127.0.0.1:8800/jump.html?tag=jump'; snap
echo "=== V4 Go -> United States (passes United Kingdom, which navigates)"; A select $(ref combobox Go) "United States"
sleep 2; A snapshot | head -2
A open 'http://127.0.0.1:8800/jump.html?tag=jump2'; snap
echo "=== Go -> Canada (reached with the first key, then navigates: should succeed)"; A select $(ref combobox Go) Canada
sleep 2; A snapshot | head -2
echo "--- probe lines for jump*"; grep -E '"tag":"jump' $SP/probe.jsonl | python3 -c "
import json,sys
seen=set()
for line in sys.stdin:
  l=json.loads(line); s=(l.get('tag'), str(l['fields']), str([(c['ty'],c['value'],c['trusted']) for c in l['x']['changes']]), l['untrustedInput'])
  if s not in seen: seen.add(s); print(*s)"
echo "--- probe raw lines: $(wc -l < $SP/probe.jsonl)"; cp $SP/probe.jsonl $E/probe.jsonl
