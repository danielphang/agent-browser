#!/bin/sh
# #327 r3 verifier: start (up) or stop (down) a throwaway headless Chrome on CDP port 9348 (scratch profile, 1200x800)
# and the probe server on 8791 serving this worktree's stealth-check/www plus every earlier round's www-extra pages and
# this round's (copied into the scratch folder). Exports origin/main's abx tree (995b2111, the same abx tree as
# ea107988) and the r2 head's (01820676) into the scratch folder. Lane ports only; never 9222, 9350-9359 or 8871-8899.
WT=/Users/dphang/dev/agent-browser-wt/issue-327
EV=$WT/evidence/issues/327-plain-scroll-wheel-point
SV=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v327r3
if [ "$1" = down ]; then kill $(cat $SV/chrome.pid) $(cat $SV/http.pid) 2>/dev/null; exit 0; fi
mkdir -p $SV/www $SV/main $SV/r2head && cp -R $WT/stealth-check/www/. $SV/www/
cp $EV/r1-coder/www-extra/* $EV/r1-verifier/www-extra/* $EV/rf1-coder/www-extra/* $EV/r2-verifier/www-extra/* $EV/r3-verifier/www-extra/* $SV/www/
git -C $WT archive 995b2111 abx | tar -x -C $SV/main
git -C $WT archive 01820676 abx | tar -x -C $SV/r2head
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --remote-debugging-port=9348 \
  --user-data-dir=$SV/prof --window-size=1200,800 --no-first-run about:blank >$SV/chrome.log 2>&1 &
echo $! > $SV/chrome.pid
python3 $WT/stealth-check/server.py $SV/www $SV/probe.jsonl 8791 >$SV/http.log 2>&1 &
echo $! > $SV/http.pid
