#!/bin/bash
# Issue #287 reproduction: each page, a fresh load, a first act that leaves the pointer resting over the scroller /
# focused field / map, then the far act. Prints each command, its exit code and output, then the page's status line.
S=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i287
A=$S/abx.sh
B=http://127.0.0.1:8837
ref() { grep -F "$1" | grep -o '\[e[0-9]*\]' | head -1 | tr -d '[]'; }
run() { echo "\$ abx $*"; "$A" "$@" > $S/out.txt 2>&1; c=$?; grep -v '^screenshot:' $S/out.txt | head -3; echo "exit=$c"; }
status() { "$A" text 2>/dev/null | grep -E '^(grid|nav|guests|zoom)=' | head -1; }
echo "HEAD $(git -C ${WT:-/Users/dphang/dev/agent-browser-wt/issue-287} rev-parse --short HEAD) $(git -C ${WT:-/Users/dphang/dev/agent-browser-wt/issue-287} status --short abx/abx | tr '\n' ' ')"
for i in $(seq 1 ${N:-3}); do
  echo "== grid run $i"
  "$A" open "$B/grid.html?tag=g$i" >/dev/null; s=$("$A" snapshot)
  run click "$(echo "$s" | ref 'button "Row 3"')"; run click "$(echo "$s" | ref 'button "Export all"')"; status
  echo "== sidenav run $i"
  "$A" open "$B/sidenav.html?tag=n$i" >/dev/null; s=$("$A" snapshot)
  run click "$(echo "$s" | ref 'button "Section 3"')"; run click "$(echo "$s" | ref 'button "Next page: Install"')"; status
  echo "== longform run $i"
  "$A" open "$B/longform.html?tag=l$i" >/dev/null; s=$("$A" snapshot)
  run type "$(echo "$s" | ref 'spinbutton "Guests"')" 12; run type "$(echo "$s" | ref 'textbox "Name"')" Ana; status
  echo "== map run $i"
  "$A" open "$B/map.html?tag=m$i" >/dev/null; s=$("$A" snapshot)
  run click "$(echo "$s" | ref 'button "Zoom in"')"; run click "$(echo "$s" | ref 'button "Show all stores"')"; status
done
