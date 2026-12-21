#!/bin/bash
# #327 rf1 coder, for a follow-up issue: the pseudo-element hit on main's other paths, pseudobtn.html, a fresh load each.
#  C: `click` the Go button, whose 300x120 ::before block fills it (the click's cover test, COVER_JS)
#  H: `hover` Row 3 of the list (each row is a ::before block), then `scroll down 300` (OFF_PANE_JS, #288)
# CODE=<abx project dir>. Chrome 9344 + server 8794 (up.sh).
SV=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/c327f
CODE=${CODE:?set CODE to the abx project dir}
HOMEDIR=$SV/home-$(echo "$CODE" | md5 | cut -c1-8)
a() { ABX_PORT=9344 ABX_HOME=$HOMEDIR ABX_PROFILE=$SV/prof ABX_PACE=0 ABX_AGENT=c327 uv run -q --project "$CODE" abx "$@"; }
ref() { grep -F "$1" | grep -oE '\[e[0-9]+\]' | head -1 | tr -d '[]'; }
run() { echo "\$ abx $*"; a "$@" 2>&1 | grep -v '^screenshot:' | head -2; echo "exit=${PIPESTATUS[0]}"; }
for i in $(seq 1 ${N:-2}); do
  echo "== C run $i"; a open "http://127.0.0.1:8794/pseudobtn.html?tag=c$i" >/dev/null
  run click "$(a snapshot | ref 'button "Go"')"; a text | grep -E '^clicks='
  echo "== H run $i"; a open "http://127.0.0.1:8794/pseudobtn.html?tag=h$i" >/dev/null
  run hover "$(a snapshot | ref 'button "Row 3"')"; run scroll down 300; a text | grep -E '^clicks='
done
