#!/bin/bash
# Issue #288 reproduction on panes.html (a 22vw lazy results list beside a map that zooms on a wheel): a fresh load,
# hover Result 3, scroll down 1500 twice, the page's status line after each. Then, with a fresh ABX_HOME (no saved
# pointer), keys.html (a 6000 px page): scroll down 2000 and its scrollY. WT picks the abx code (main export or branch).
A=/Users/dphang/dev/agent-browser-wt/issue-288/evidence/issues/288-scroll-keep-pointer/r1-coder/abx.sh
B=http://127.0.0.1:8838
ref() { grep -F "$1" | grep -o '\[e[0-9]*\]' | head -1 | tr -d '[]'; }
run() { echo "\$ abx $*"; "$A" "$@" > /private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i288/out.txt 2>&1; c=$?; grep -v '^screenshot:' /private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i288/out.txt | head -2; echo "exit=$c"; }
echo "code: ${WT:-/Users/dphang/dev/agent-browser-wt/issue-288} $(git -C ${WT:-/Users/dphang/dev/agent-browser-wt/issue-288} rev-parse --short HEAD 2>/dev/null) $(git -C ${WT:-/Users/dphang/dev/agent-browser-wt/issue-288} status --short abx/abx 2>/dev/null | tr '\n' ' ')"
for i in $(seq 1 ${N:-3}); do
  echo "== panes run $i"
  "$A" open "$B/panes.html?tag=p$i" >/dev/null; s=$("$A" snapshot)
  run hover "$(echo "$s" | ref 'button "Result 3"')"
  run scroll down 1500; "$A" text | grep '^list='
  run scroll down 1500; "$A" text | grep '^list='
done
echo "== no saved pointer: keys.html"
rm -rf /private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i288/home-fresh
HOME288=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i288/home-fresh "$A" open "$B/keys.html" >/dev/null
HOME288=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i288/home-fresh run scroll down 2000; HOME288=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i288/home-fresh "$A" text | grep -o 'scrollY=[0-9]*'
