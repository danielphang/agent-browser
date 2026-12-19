#!/bin/sh
# throwaway headless Chrome (port 9387) and the probe server on stealth-check/www of the given worktree (port 8837)
WT=${1:-/Users/dphang/dev/agent-browser-wt/issue-287}
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --remote-debugging-port=9387 --user-data-dir=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i287/prof --window-size=1200,800 --no-first-run about:blank >/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i287/chrome.log 2>&1 &
echo $! > /private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i287/chrome.pid
python3 $WT/stealth-check/server.py $WT/stealth-check/www /private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i287/probe.jsonl 8837 >/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i287/http.log 2>&1 &
echo $! > /private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i287/http.pid
