#!/bin/bash
# Coder r3 for #6: reproduce V3 (option in <optgroup disabled>), V6 (hidden option), V4 (jump menu) on a throwaway
# Chrome (port 9353, scratch profile) and a local server on 8799 serving stealth-check/www + edge2.html, jump.html
# (copied from r2-verifier, beside this file). Usage: repro.sh <scratch dir>
SP=$1; E=$(cd "$(dirname "$0")" && pwd); WT=/Users/dphang/dev/agent-browser-wt/issue-6; cd $WT
echo "git HEAD: $(git rev-parse --short HEAD) dirty-files: $(git status --porcelain abx | tr '\n' ' ')"
rm -rf $SP/www $SP/profile $SP/home; mkdir -p $SP; cp -R stealth-check/www $SP/www; cp $E/edge2.html $E/jump.html $SP/www/; : > $SP/probe.jsonl
python3 stealth-check/server.py $SP/www $SP/probe.jsonl 8799 & SRV=$!
trap 'kill $SRV; pkill -f "user-data-dir=$SP/profile"' EXIT
ENV="ABX_PORT=9353 ABX_PROFILE=$SP/profile ABX_HOME=$SP/home ABX_PACE=0 ABX_AGENT=rc"
A() { echo "\$ abx $*"; env $ENV uv run --project $WT/abx abx "$@" 2>&1 | grep -v '^screenshot:'; echo "[exit ${PIPESTATUS[0]}]"; }
snap() { S=$(env $ENV uv run --project $WT/abx abx snapshot); }
ref() { echo "$S" | sed -n "s/.*$1 \"$2\" \[\(e[0-9]*\)\].*/\1/p" | head -1; }
fields() { sleep 1.5; grep "\"tag\":\"$1\"" $SP/probe.jsonl | tail -1 | python3 -c "
import json,sys; l=json.loads(sys.stdin.read()); x=l['x']
print('probe fields', l['fields']); print('probe changes', [(c['ty'], c['el'], c['value'], c['trusted']) for c in x['changes']])
print('untrustedInput', l['untrustedInput'], 'cdpEver', l['cdpEver'])"; }
echo "frontmost: $(lsappinfo info -only bundleid "$(lsappinfo front)" | grep bundleID)"
A open 'http://127.0.0.1:8799/edge2.html?tag=r3'; snap
echo "=== V3: Planet -> Mars (in <optgroup disabled>)"; A select $(ref combobox Planet) Mars
echo "=== V6: Fruit -> Cherry (<option hidden>)"; sleep 1.5; A select $(ref combobox Fruit) Cherry
echo "=== regression: Planet -> Venus, Fruit -> Coconut"; sleep 1.5; A select $(ref combobox Planet) Venus
sleep 1.5; A select $(ref combobox Fruit) Coconut
fields r3
echo "=== V4: jump menu (onchange navigates)"
A open 'http://127.0.0.1:8799/jump.html?tag=jump'; snap
A select $(ref combobox Go) "United States"
sleep 2; A snapshot | head -3
