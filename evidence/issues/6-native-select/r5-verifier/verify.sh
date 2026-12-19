#!/bin/bash
# Verifier r5 (#6): re-run the r3 findings V7, V8 (and nits V9, V10, V4 guard) plus new paths in the fix wave's diff,
# against abx from tree $2 (branch worktree or an archive of origin/main). Throwaway Chrome 9363, probe server 8807;
# never 9222 / ~/.agent-chrome. Usage: verify.sh <scratch dir> <abx tree>
SP=$1; T=$2; E=$(cd "$(dirname "$0")" && pwd); WT=/Users/dphang/dev/agent-browser-wt/issue-6; cd $T
echo "tree: $T  rev: $(git -C $T rev-parse HEAD 2>/dev/null || cat $T/REV)"
rm -rf $SP/www $SP/profile $SP/home; mkdir -p $SP; cp -R $WT/stealth-check/www $SP/www; cp $E/../r4-verifier/edge3.html $E/../r4-verifier/edge4.html $E/../r4-verifier/jump.html $SP/www/; : > $SP/probe.jsonl
python3 $WT/stealth-check/server.py $SP/www $SP/probe.jsonl 8807 & SRV=$!
trap 'kill $SRV; pkill -f "user-data-dir=$SP/profile"' EXIT
ENV="ABX_PORT=9363 ABX_PROFILE=$SP/profile ABX_HOME=$SP/home ABX_PACE=0 ABX_AGENT=v5"
A() { echo "\$ abx $*"; env $ENV uv run --project $T/abx abx "$@" > $SP/out.txt 2>&1; rc=$?; grep -v '^screenshot:' $SP/out.txt; echo "[exit $rc]"; }
snap() { S=$(env $ENV uv run --project $T/abx abx snapshot); }
ref() { echo "$S" | sed -n "s/.*$1 \"$2\"[^[]*\[\(e[0-9]*\)\].*/\1/p" | head -1; }
probe() { sleep 1.5; grep "\"tag\":\"$1\"" $SP/probe.jsonl | tail -1 | python3 -c "
import json,sys; l=json.loads(sys.stdin.read()); x=l['x']
print('probe', '$1', 'fields', {k: v for k, v in l['fields'].items() if k in ('go','rer','color','lock','shirt','hot','later','country')},
      'keydowns', [(k['key'], k['el']) for k in x['keys'] if k['ty']=='d'],
      'changes', [(c['ty'], c['el'], c['value'], c['trusted']) for c in x.get('changes', [])],
      'progFocus', x.get('progFocus'), 'untrustedInput', x.get('untrustedInput'))"; }
landed() { sleep 1; grep "\"tag\":\"$1\"" $SP/probe.jsonl | tail -1 | python3 -c "import json,sys; l=json.loads(sys.stdin.read()); print('landed on', l.get('url') or l.get('href') or '?', 'fields', {k:v for k,v in l['fields'].items() if k in ('go','hot','hotwas')})" 2>/dev/null || echo "no probe line tagged $1"; }
for i in 1 2 3; do
  A open "http://127.0.0.1:8807/jump.html?tag=jc$i"; snap
  echo "=== V8 run $i: Go -> Canada (the wanted option navigates)"; A select $(ref combobox Go) Canada; probe jc$i
done
A open "http://127.0.0.1:8807/jump.html?tag=ju"; snap
echo "=== V4 guard: Go -> United States (United Kingdom, passed on the way, navigates)"; A select $(ref combobox Go) "United States"; probe ju
A open "http://127.0.0.1:8807/jump.html?tag=jk"; snap
echo "=== new: Go -> United Kingdom (wanted option reached by the first key, shares 'U' with United States, navigates)"; A select $(ref combobox Go) "United Kingdom"; probe jk
for i in 1 2; do
  A open "http://127.0.0.1:8807/edge3.html?tag=rr$i"; snap
  echo "=== V7 run $i: Rerender -> United States (United Kingdom re-renders the select)"; A select $(ref combobox Rerender) "United States"; probe rr$i
done
A open "http://127.0.0.1:8807/edge3.html?tag=rc"; snap
echo "=== V7 reached: Rerender -> Canada"; A select $(ref combobox Rerender) Canada; probe rc
A open "http://127.0.0.1:8807/edge3.html?tag=ed"; snap
echo "=== V9: Color -> Cobalt (display:none)"; A select $(ref combobox Color) Cobalt
echo "=== V10: Lock -> Two (fieldset disabled)"; A select $(ref combobox Lock) Two
echo "=== regression: Shirt -> Medium"; A select $(ref combobox Shirt) Medium
echo "=== regression: Color -> Cyan"; A select $(ref combobox Color) Cyan
echo "=== regression: Grouped -> Spain"; A select $(ref combobox Grouped) Spain
probe ed
A open "http://127.0.0.1:8807/edge4.html?tag=hot"; snap
echo "=== new (C2-1 assumption): Hot -> Canada (keydown handler swallows the key and navigates; nothing selected)"; A select $(ref combobox Hot) Canada; probe hot; landed hotnav
A open "http://127.0.0.1:8807/edge4.html?tag=al"; snap
echo "=== new: Later -> United States (United Kingdom re-renders the select 300 ms after its change)"; A select $(ref combobox Later) "United States"; probe al
A open "http://127.0.0.1:8807/select.html?tag=base"; snap
echo "=== issue proof: Country -> United States on select.html"; A select $(ref combobox Country) "United States"; probe base
snap; echo "after: $(echo "$S" | grep -i 'combobox "Country"')"
