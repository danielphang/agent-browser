#!/bin/bash
# rf1 coder reproduction for #288 V288-1, run once per code version: CODE=<abx project dir> (this worktree's abx, or
# an export of another commit's abx). Throwaway headless Chrome on 9390 and the probe server on 8840 (up.sh).
#  A  Done-when: panes.html, hover Result 3, scroll down 1500: the list scrolls, the map sees no wheel.
#  E  V288-1: longform.html, type 12 into Guests (it keeps focus), hover Guests, scroll down 600: Guests must stay 12
#     and the page scroll.
#  G  longform.html, type 12 into Guests, hover the heading (outside the focused field), scroll down 600: the wheel
#     goes where the hover left the pointer (agent state: mouse still equals hovered after the scroll).
#  P  panefield.html (a results pane holding a number field, Guests, below Result 5; Search in the top bar):
#     P1 type 12 into Guests, hover Result 3, scroll down 600: Guests must stay 12 (a wheel on the pane carries the
#     field under the pointer). P2 type 12 into Guests, hover Guests, scroll down 600: Guests must stay 12.
#     P3 type x into Search (outside the pane), hover Result 3, scroll down 600: the list scrolls, the map sees no wheel.
#  H  frames.html (same-origin iframe, in Chrome's page process): type x into "same frame field", hover that field,
#     scroll: the pointer leaves it (mouse != hovered); then hover "same frame button" (outside the focused field),
#     scroll: the pointer stays (mouse == hovered).
#  X  frames.html, the cross-site iframe (its own process: the page's hit test finds the <iframe>): type x into "cross
#     frame field", hover it, scroll; then hover "cross frame button", scroll. Focus is inside that frame both times.
SV=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/c288rf1
CODE=${CODE:?set CODE to the abx project dir}
HOMEDIR=$SV/home-$(echo "$CODE" | md5 | cut -c1-8)
B=http://127.0.0.1:8840
a() { ABX_PORT=9390 ABX_HOME=$HOMEDIR ABX_PROFILE=$SV/prof ABX_PACE=0 ABX_AGENT=c288 uv run -q --project "$CODE" abx "$@"; }
ref() { grep -F "$1" | grep -oE '\[(f[0-9]+)?e[0-9]+\]' | head -1 | tr -d '[]'; }
run() { echo "\$ abx $*"; a "$@" > $SV/out.txt 2>&1; c=$?; grep -v '^screenshot:' $SV/out.txt | head -2; echo "exit=$c"; }
st() { a text 2>/dev/null | grep -E "^($1)=" | head -1; }
ptr() { python3 -c 'import json,sys; s=json.load(open(sys.argv[1])); m,h=s.get("mouse"),s.get("hovered"); print("pointer: mouse=%s hovered=%s kept=%s" % (m, h, m == h))' "$HOMEDIR/agents/c288.json"; }
echo "code: $CODE   home: $HOMEDIR"
grep -n 'hovered\|focused_at' "$CODE/abx/cli.py" | head -3 || echo "(no 'hovered' in cli.py: main's code)"
for i in $(seq 1 ${N:-3}); do
  echo "== A panes run $i"
  a open "$B/panes.html?tag=a$i" >/dev/null; s=$(a snapshot)
  run hover "$(echo "$s" | ref 'button "Result 3"')"
  run scroll down 1500; st list
  echo "== E longform run $i: type 12 into Guests, hover Guests, scroll down 600"
  a open "$B/longform.html?tag=e$i" >/dev/null; s=$(a snapshot)
  g=$(echo "$s" | ref 'spinbutton "Guests"')
  run type "$g" 12
  run hover "$g"
  run scroll down 600; st guests; ptr
  echo "== G longform run $i: type 12 into Guests, hover the heading, scroll down 600"
  a open "$B/longform.html?tag=g$i" >/dev/null; s=$(a snapshot)
  run type "$(echo "$s" | ref 'spinbutton "Guests"')" 12
  run hover "$(echo "$s" | ref 'heading "Booking"')"
  run scroll down 600; st guests; ptr
  echo "== P1 panefield run $i: type 12 into Guests (in the pane), hover Result 3, scroll down 600"
  a open "$B/panefield.html?tag=p1$i" >/dev/null; s=$(a snapshot)
  run type "$(echo "$s" | ref 'spinbutton "Guests"')" 12
  run hover "$(echo "$s" | ref 'button "Result 3"')"
  run scroll down 600; st list; ptr
  echo "== P2 panefield run $i: type 12 into Guests, hover Guests, scroll down 600"
  a open "$B/panefield.html?tag=p2$i" >/dev/null; s=$(a snapshot)
  g=$(echo "$s" | ref 'spinbutton "Guests"')
  run type "$g" 12
  run hover "$g"
  run scroll down 600; st list; ptr
  echo "== P3 panefield run $i: type x into Search (outside the pane), hover Result 3, scroll down 600"
  a open "$B/panefield.html?tag=p3$i" >/dev/null; s=$(a snapshot)
  run type "$(echo "$s" | ref 'textbox "Search"')" x
  run hover "$(echo "$s" | ref 'button "Result 3"')"
  run scroll down 600; st list; ptr
  echo "== H frames run $i: type into the same-origin frame's field, hover it, scroll; hover its button, scroll"
  a open "$B/frames.html?tag=h$i" >/dev/null; sleep 1; s=$(a snapshot)
  f=$(echo "$s" | ref 'textbox "same frame field"')
  run type "$f" x
  run hover "$f"
  run scroll down 300; ptr
  run hover "$(echo "$s" | ref 'button "same frame button"')"
  run scroll down 300; ptr
  echo "== X frames run $i: the same in the cross-site frame"
  f=$(echo "$s" | ref 'textbox "cross frame field"')
  run type "$f" x
  run hover "$f"
  run scroll down 300; ptr
  run hover "$(echo "$s" | ref 'button "cross frame button"')"
  run scroll down 300; ptr
done
