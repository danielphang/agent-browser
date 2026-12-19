#!/bin/sh
# throwaway headless Chrome (port 9388, scratch profile) and the probe server on stealth-check/www of worktree $1 (port 8838)
WT=${1:-/Users/dphang/dev/agent-browser-wt/issue-288}
S=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i288
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --remote-debugging-port=9388 --user-data-dir=$S/prof --window-size=1200,800 --no-first-run about:blank >$S/chrome.log 2>&1 &
echo $! > $S/chrome.pid
python3 $WT/stealth-check/server.py $WT/stealth-check/www $S/probe.jsonl 8838 >$S/http.log 2>&1 &
echo $! > $S/http.pid
