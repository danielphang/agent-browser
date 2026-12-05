#!/bin/bash
# Verifier r1, isolate the day-select failures: fresh page per case, 2 s idle before each select (> Chrome's 1 s
# type-ahead reset), AX expanded state after each. Throwaway Chrome 9351, local server 8799. Usage: verify2.sh <scratch>
SP=$1; E=$(cd "$(dirname "$0")" && pwd); WT=/Users/dphang/dev/agent-browser-wt/issue-6; cd $WT
rm -rf $SP/www $SP/profile $SP/home; cp -R stealth-check/www $SP/www; cp $E/edge.html $SP/www/; : > $SP/probe.jsonl
python3 stealth-check/server.py $SP/www $SP/probe.jsonl 8799 & SRV=$!
trap 'kill $SRV; pkill -f "user-data-dir=$SP/profile"' EXIT
A() { echo "\$ abx $*"; env ABX_PORT=9351 ABX_PROFILE=$SP/profile ABX_HOME=$SP/home ABX_PACE=0 ABX_AGENT=vf uv run --project $WT/abx abx "$@" 2>&1 | grep -v '^url='; echo "[exit ${PIPESTATUS[0]}]"; }
AX() { uv run --project $WT/abx python $E/ax.py $SP/home/agents/vf.json | grep -E "Day|Month"; }
ref() { echo "$S" | sed -n "s/.*$1 \"$2\" \[\(e[0-9]*\)\].*/\1/p" | head -1; }
echo "frontmost: $(lsappinfo info -only bundleid "$(lsappinfo front)" | grep bundleID)"
sleep 0.5
for case in "Day 11" "Day 22" "Day 2" "Day 1" "Day 12" "Month 11" "Month 12"; do
  set -- $case
  echo "=== case: select $1 '$2' on a fresh page"
  A open "http://127.0.0.1:8799/edge.html?tag=c$1$2" >/dev/null
  S=$(env ABX_PORT=9351 ABX_PROFILE=$SP/profile ABX_HOME=$SP/home ABX_PACE=0 ABX_AGENT=vf uv run --project $WT/abx abx snapshot)
  sleep 2; A select $(ref combobox $1) "$2"; AX
done
echo "=== case: Day '2' 2 s after a failed Day '11' (same page)"
A open "http://127.0.0.1:8799/edge.html?tag=seq" >/dev/null
S=$(env ABX_PORT=9351 ABX_PROFILE=$SP/profile ABX_HOME=$SP/home ABX_PACE=0 ABX_AGENT=vf uv run --project $WT/abx abx snapshot); D=$(ref combobox Day)
sleep 2; A select $D 11; AX; sleep 2; A select $D 2; AX
echo "=== case: Day '2' 0 s after Day '31' (same page, back to back)"
A select $D 31; A select $D 2; AX
sleep 1.5; echo "--- probe tag=seq keydowns/changes"
grep '"tag":"seq"' $SP/probe.jsonl | tail -1 | python3 -c "
import json,sys; l=json.loads(sys.stdin.read()); x=l['x']
print('keydowns', [(k['key'], k.get('wall')) for k in x['keys'] if k['ty']=='d'])
for c in x['changes']: print('change', c)
print('untrustedInput', l['untrustedInput'], 'progFocus', x['progFocus'])"
