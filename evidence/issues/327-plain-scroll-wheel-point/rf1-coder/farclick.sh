#!/bin/bash
# #327 rf1 coder: is V327-2's pattern (a hit test that lands on a pseudo-element) already on main for far acts (#287)?
# pseudofar.html (pseudo.html with a Far button at the bottom), a fresh load, the pointer moved onto the ::before
# hero by `click 600,300`, then `click` the Far button 5000 px below. CODE=<abx project dir>. Chrome 9344 + server
# 8794 (up.sh).
SV=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/c327f
CODE=${CODE:?set CODE to the abx project dir}
HOMEDIR=$SV/home-$(echo "$CODE" | md5 | cut -c1-8)
a() { ABX_PORT=9344 ABX_HOME=$HOMEDIR ABX_PROFILE=$SV/prof ABX_PACE=0 ABX_AGENT=c327 uv run -q --project "$CODE" abx "$@"; }
for i in $(seq 1 ${N:-3}); do
  echo "== far click run $i"; a open "http://127.0.0.1:8794/pseudofar.html?tag=far$i" >/dev/null
  a click 600,300 | head -1; echo "exit=${PIPESTATUS[0]}"
  r=$(a snapshot | grep -F 'button "Far"' | grep -oE '\[e[0-9]+\]' | tr -d '[]'); echo "\$ abx click $r"
  a click "$r" 2>&1 | grep -v '^screenshot:' | head -2; echo "exit=${PIPESTATUS[0]}"
  a text | grep -E '^(page|clicked)' | head -3
done
