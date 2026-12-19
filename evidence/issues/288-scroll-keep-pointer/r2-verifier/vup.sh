#!/bin/sh
# start (up) or stop (down) a throwaway headless Chrome on 9391 (scratch profile, 1200x800) and the probe server on
# 8841 serving this worktree's stealth-check/www, for vrepro.sh. Never 9222/9335.
WT=/Users/dphang/dev/agent-browser-wt/issue-288
SV=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v288r2
if [ "$1" = down ]; then kill $(cat $SV/chrome.pid) $(cat $SV/http.pid) 2>/dev/null; exit 0; fi
mkdir -p $SV
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --remote-debugging-port=9391 \
  --user-data-dir=$SV/prof --window-size=1200,800 --no-first-run about:blank >$SV/chrome.log 2>&1 &
echo $! > $SV/chrome.pid
python3 $WT/stealth-check/server.py $WT/stealth-check/www $SV/probe.jsonl 8841 >$SV/http.log 2>&1 &
echo $! > $SV/http.pid
