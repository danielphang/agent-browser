#!/bin/zsh
# Verifier #4, S5: another Chrome instance (a second THROWAWAY profile, no debugging port - stands in for the user's
# daily Chrome, which is never touched) is frontmost; cold `abx open` on 9335 must give the front back to THAT Chrome
# by pid (chrome.activate_cmd JXA branch), not to the agent Chrome.
WT=/Users/dphang/dev/agent-browser-wt/issue-4
S=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/s5-$(date +%H%M%S)
mkdir -p $S/other $S/profile $S/home
fr() { local a=$(lsappinfo front); echo "$(python3 -c 'import time;print(f"{time.time():.2f}")') $(lsappinfo info -only pid -only bundleid $a | tr -s ' \n' ' ')"; }
nc -z 127.0.0.1 9335 && { echo "port 9335 busy - abort"; exit 2; }
cd $WT; uv run --project abx python stealth-check/server.py stealth-check/www $S/probe.jsonl 8775 >/dev/null 2>&1 & SRV=$!
open -na "Google Chrome" --args --user-data-dir=$S/other --no-first-run --no-default-browser-check about:blank
sleep 4
OP=$(pgrep -f "MacOS/Google Chrome .*--user-data-dir=$S/other" | head -1); echo "other (stand-in daily) chrome pid=$OP"
echo "BEFORE: $(fr)"
( while [ ! -f $S/stop ]; do echo "SAMPLE: $(fr)"; sleep 0.1; done ) & MON=$!
ABX_PORT=9335 ABX_PROFILE=$S/profile ABX_HOME=$S/home ABX_PACE=0 ABX_AGENT=s5 uv run --project abx abx open "http://127.0.0.1:8775/index.html?tag=s5"; echo "abx exit=$?"
echo "abx end: $(fr)"
sleep 1; echo "AFTER+1s: $(fr)"
sleep 2; echo "AFTER+3s: $(fr)"
touch $S/stop; wait $MON
CP=$(pgrep -f "MacOS/Google Chrome .*--user-data-dir=$S/profile" | head -1); echo "agent (9335) chrome pid=$CP"
pkill -f "user-data-dir=$S/profile"; pkill -f "user-data-dir=$S/other"; kill $SRV; sleep 1
pkill -9 -f "user-data-dir=$S/profile"; pkill -9 -f "user-data-dir=$S/other"
echo "front after cleanup: $(fr)"
echo "scratch: $S"
