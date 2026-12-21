#!/bin/sh
# Start (up) or stop (down) a throwaway headless Chrome on CDP port 9342 (scratch profile, 1200x800) and the probe
# server on 8790 serving this worktree's stealth-check/www, for repro.sh. Lane ports only; never 9222 or 9350-9359.
WT=/Users/dphang/dev/agent-browser-wt/issue-327
SV=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/c327
if [ "$1" = down ]; then kill $(cat $SV/chrome.pid) $(cat $SV/http.pid) 2>/dev/null; exit 0; fi
mkdir -p $SV
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --remote-debugging-port=9342 \
  --user-data-dir=$SV/prof --window-size=${SIZE:-1200,800} --no-first-run about:blank >$SV/chrome.log 2>&1 &
echo $! > $SV/chrome.pid
python3 $WT/stealth-check/server.py $WT/stealth-check/www $SV/probe.jsonl 8790 >$SV/http.log 2>&1 &
echo $! > $SV/http.pid
