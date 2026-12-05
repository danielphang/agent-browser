#!/bin/bash
# Spike for #6 (before any code change): what does a native <select> do under CDP input on macOS Chrome?
# Throwaway Chrome on 9347 (profile in scratch), local server on 8797 serving stealth-check/www. ax.py / keys.py beside this file.
SP=$1; E=$(cd "$(dirname "$0")" && pwd); cd /Users/dphang/dev/agent-browser-wt/issue-6
A() { echo "\$ abx $*"; $SP/abx.sh "$@"; }
AX() { echo "\$ ax.py (Size combobox AX)"; uv run --project abx python $E/ax.py $SP/home/agents/sp.json | grep Size; }
echo "frontmost: $(lsappinfo info -only bundleid "$(lsappinfo front)" | grep bundleID)"
A open 'http://127.0.0.1:8797/select.html?tag=spike'
S=$(A snapshot); echo "$S"; R=$(echo "$S" | sed -n 's/.*combobox "Size" \[\(e[0-9]*\)\].*/\1/p')
A click $R; AX
A press Escape; AX
A press ArrowDown; AX
A press Enter; AX
echo '$ keys.py L  (Input.dispatchKeyEvent for "L", Shift-wrapped)'; uv run --project abx python $E/keys.py $SP/home/agents/sp.json L; AX
A snapshot >/dev/null; A click $R; AX
sleep 1.5; grep '"tag":"spike"' $SP/probe.jsonl | tail -1 | python3 -c "import json,sys; l=json.loads(sys.stdin.read()); print('probe fields', l['fields']); print('probe changes', l['x']['changes']); print('probe clicks (el, hold ms, click target)', [(c['el'],c['hold'],c['clicked']) for c in l['x']['clicks']]); print('untrustedInput', l['untrustedInput'])"
