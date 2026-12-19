#!/bin/bash
# Issue #288 risk check: a plain `scroll` right after an act that is not a hover. sidenav.html: click a section in a
# fixed scrolling sidebar, then scroll down 2000 (the reader wants the article). longform.html: type 12 into a number
# field, then scroll down 600 (Chrome steps a focused number field on a wheel over it). The page's status line after.
A=/Users/dphang/dev/agent-browser-wt/issue-288/evidence/issues/288-scroll-keep-pointer/r1-coder/abx.sh
B=http://127.0.0.1:8838
ref() { grep -F "$1" | grep -o '\[e[0-9]*\]' | head -1 | tr -d '[]'; }
run() { echo "\$ abx $*"; "$A" "$@" > /private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i288/out.txt 2>&1; c=$?; grep -v '^screenshot:' /private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i288/out.txt | head -2; echo "exit=$c"; }
status() { "$A" text 2>/dev/null | grep -E '^(nav|guests)=' | head -1; }
echo "code: ${WT:-/Users/dphang/dev/agent-browser-wt/issue-288} $(git -C ${WT:-/Users/dphang/dev/agent-browser-wt/issue-288} rev-parse --short HEAD 2>/dev/null) $(git -C ${WT:-/Users/dphang/dev/agent-browser-wt/issue-288} status --short abx/abx 2>/dev/null | tr '\n' ' ')"
for i in $(seq 1 ${N:-3}); do
  echo "== sidenav run $i"
  "$A" open "$B/sidenav.html?tag=n$i" >/dev/null; s=$("$A" snapshot)
  run click "$(echo "$s" | ref 'button "Section 3"')"; run scroll down 2000; status
  echo "== longform run $i"
  "$A" open "$B/longform.html?tag=l$i" >/dev/null; s=$("$A" snapshot)
  run type "$(echo "$s" | ref 'spinbutton "Guests"')" 12; run scroll down 600; status
done
