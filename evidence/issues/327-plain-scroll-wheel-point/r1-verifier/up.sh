#!/bin/sh
# #327 r1 verifier: start (up) or stop (down) a throwaway headless Chrome on CDP port 9343 (scratch profile,
# 1200x800) and the probe server on 8792 serving this worktree's stealth-check/www plus www-extra/ (copied into the
# scratch folder). Lane ports only; never 9222, 9350-9359 or 8871-8899.
WT=/Users/dphang/dev/agent-browser-wt/issue-327
SV=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v327
if [ "$1" = down ]; then kill $(cat $SV/chrome.pid) $(cat $SV/http.pid) 2>/dev/null; exit 0; fi
mkdir -p $SV/www && cp -R $WT/stealth-check/www/. $SV/www/ && cp $WT/evidence/issues/327-plain-scroll-wheel-point/r1-verifier/www-extra/* $SV/www/
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --remote-debugging-port=9343 \
  --user-data-dir=$SV/prof --window-size=1200,800 --no-first-run about:blank >$SV/chrome.log 2>&1 &
echo $! > $SV/chrome.pid
python3 $WT/stealth-check/server.py $SV/www $SV/probe.jsonl 8792 >$SV/http.log 2>&1 &
echo $! > $SV/http.pid
