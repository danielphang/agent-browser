#!/bin/bash
# r3 verifier (copy of r2-verifier/vrepro.sh, own ports) reproduction for #288, run once per code version: CODE=<abx project dir> (this worktree's abx at HEAD,
# or main 9ca14741's abx exported with `git archive`). Throwaway headless Chrome on 9393 and the probe server on 8843
# (vup.sh). Never 9222/9335.
#  A  Done-when: panes.html, hover Result 3, scroll down 1500 twice: the list scrolls and loads rows, map 0 wheels.
#  E  V288-1 as reported: longform.html, type 12 into Guests, hover Guests, scroll down 600: 12 kept, page scrolls.
#  G  V288-1 pattern: longform.html, type 12 into Guests, hover the heading above it, scroll down 600: 12 kept.
#  P1 panefield.html, type 12 into Guests (inside the pane), hover Result 3 above it, scroll down 600: 12 kept.
#  P2 panefield.html, type 12 into Guests, hover Guests, scroll down 600: 12 kept.
#  P3 panefield.html, type x into Search (outside the pane), hover Result 3, scroll down 600: the list scrolls, map 0.
#  K  panes.html, click Result 5 (Chrome focuses a clicked button), hover Result 3, scroll down 1500: does the
#     fix wave's "any focused element inside the pane" rule turn the Done-when flow back to main's map wheel?
#  K2 (r3) panes.html, click Result 5, hover that same focused button, scroll down 1500: the list scrolls, map 0.
#  F  fresh ABX_HOME (no saved pointer), keys.html, scroll down 2000: the page moves (Done-when part 2).
SV=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v288r3
CODE=${CODE:?set CODE to the abx project dir}
HOMEDIR=$SV/home-$(echo "$CODE" | md5 | cut -c1-8)
B=http://127.0.0.1:8843
a() { ABX_PORT=9393 ABX_HOME=$HOMEDIR ABX_PROFILE=$SV/prof ABX_PACE=0 ABX_AGENT=v288r3 uv run -q --project "$CODE" abx "$@"; }
ref() { grep -F "$1" | grep -oE '\[(f[0-9]+)?e[0-9]+\]' | head -1 | tr -d '[]'; }
run() { echo "\$ abx $*"; a "$@" > $SV/out.txt 2>&1; c=$?; grep -v '^screenshot:' $SV/out.txt | head -2; echo "exit=$c"; }
st() { a text 2>/dev/null | grep -E "^($1)=" | head -1; }
echo "code: $CODE   home: $HOMEDIR"
grep -n 'off_pane' "$CODE/abx/cli.py" | head -2 || echo "(no off_pane in cli.py: main's code)"
for i in $(seq 1 ${N:-3}); do
  echo "== A panes run $i: hover Result 3, scroll down 1500 twice"
  a open "$B/panes.html?tag=a$i" >/dev/null; s=$(a snapshot)
  run hover "$(echo "$s" | ref 'button "Result 3"')"
  run scroll down 1500; st list
  run scroll down 1500; st list
  echo "== E longform run $i: type 12 into Guests, hover Guests, scroll down 600"
  a open "$B/longform.html?tag=e$i" >/dev/null; s=$(a snapshot)
  g=$(echo "$s" | ref 'spinbutton "Guests"')
  run type "$g" 12
  run hover "$g"
  run scroll down 600; st guests
  echo "== G longform run $i: type 12 into Guests, hover the heading, scroll down 600"
  a open "$B/longform.html?tag=g$i" >/dev/null; s=$(a snapshot)
  run type "$(echo "$s" | ref 'spinbutton "Guests"')" 12
  run hover "$(echo "$s" | ref 'heading "Booking"')"
  run scroll down 600; st guests
  echo "== P1 panefield run $i: type 12 into Guests (in the pane), hover Result 3, scroll down 600"
  a open "$B/panefield.html?tag=p1$i" >/dev/null; s=$(a snapshot)
  run type "$(echo "$s" | ref 'spinbutton "Guests"')" 12
  run hover "$(echo "$s" | ref 'button "Result 3"')"
  run scroll down 600; st list
  echo "== P2 panefield run $i: type 12 into Guests, hover Guests, scroll down 600"
  a open "$B/panefield.html?tag=p2$i" >/dev/null; s=$(a snapshot)
  g=$(echo "$s" | ref 'spinbutton "Guests"')
  run type "$g" 12
  run hover "$g"
  run scroll down 600; st list
  echo "== P3 panefield run $i: type x into Search (outside the pane), hover Result 3, scroll down 600"
  a open "$B/panefield.html?tag=p3$i" >/dev/null; s=$(a snapshot)
  run type "$(echo "$s" | ref 'textbox "Search"')" x
  run hover "$(echo "$s" | ref 'button "Result 3"')"
  run scroll down 600; st list
  echo "== K panes run $i: click Result 5, hover Result 3, scroll down 1500"
  a open "$B/panes.html?tag=k$i" >/dev/null; s=$(a snapshot)
  run click "$(echo "$s" | ref 'button "Result 5"')"
  s=$(a snapshot); echo "focused per snapshot: $(echo "$s" | grep -i focused | head -2)"
  run hover "$(echo "$s" | ref 'button "Result 3"')"
  run scroll down 1500; st list
  echo "== K2 panes run $i (r3 addition): click Result 5, hover Result 5 itself (the focused button), scroll down 1500"
  a open "$B/panes.html?tag=kk$i" >/dev/null; s=$(a snapshot)
  r5=$(echo "$s" | ref 'button "Result 5"')
  run click "$r5"
  s=$(a snapshot); echo "focused per snapshot: $(echo "$s" | grep -i focused | head -2)"
  run hover "$(echo "$s" | ref 'button "Result 5"')"
  run scroll down 1500; st list
done
echo "== F no saved pointer: keys.html, scroll down 2000"
rm -rf $SV/home-fresh
HOMEDIR=$SV/home-fresh; a open "$B/keys.html" >/dev/null
run scroll down 2000; a text | grep -o 'scrollY=[0-9]*'
