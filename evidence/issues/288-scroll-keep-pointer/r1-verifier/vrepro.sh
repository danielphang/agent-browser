#!/bin/bash
# r1 verifier reproduction for #288, run once per code version: CODE=<abx project dir> (branch worktree's abx, or an
# export of main 9ca14741's abx). Throwaway headless Chrome on 9389 (scratch profile, 1200x800) and the stealth-check
# probe server on 8839 serving this worktree's stealth-check/www; started by vup.sh. Never 9222/9335.
#  A  Done-when: panes.html, hover Result 3, scroll down 1500 twice; the page's status line after each.
#  B  hover Result 3, then observe-only commands (text, snapshot), then scroll: the hover still counts.
#  C  hover Result 3, click Result 5 (the pointer moves), scroll: mid-page, as on main.
#  D  hover Result 3, open panes.html again (new document), scroll: mid-page, as on main.
#  E  longform.html: type 12 into Guests (focused number field), hover Guests, scroll down 600.
#  F  fresh ABX_HOME (no saved pointer), keys.html, scroll down 2000: the page moves (Done-when part 2).
SV=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v288
CODE=${CODE:?set CODE to the abx project dir}
HOMEDIR=${HOMEDIR:-$SV/home-$(basename $(dirname $CODE))}
B=http://127.0.0.1:8839
a() { ABX_PORT=9389 ABX_HOME=$HOMEDIR ABX_PROFILE=$SV/prof ABX_PACE=0 ABX_AGENT=v288 uv run -q --project "$CODE" abx "$@"; }
ref() { grep -F "$1" | grep -o '\[e[0-9]*\]' | head -1 | tr -d '[]'; }
run() { echo "\$ abx $*"; a "$@" > $SV/out.txt 2>&1; c=$?; grep -v '^screenshot:' $SV/out.txt | head -2; echo "exit=$c"; }
st() { a text 2>/dev/null | grep -E "^($1)=" | head -1; }
echo "code: $CODE   home: $HOMEDIR"
grep -n 'hovered' "$CODE/abx/cli.py" | head -3 || echo "(no 'hovered' in cli.py: main's code)"
for i in $(seq 1 ${N:-3}); do
  echo "== A panes run $i"
  a open "$B/panes.html?tag=a$i" >/dev/null; s=$(a snapshot)
  run hover "$(echo "$s" | ref 'button "Result 3"')"
  run scroll down 1500; st list
  run scroll down 1500; st list
  echo "== B panes run $i: hover, text, snapshot, then scroll"
  a open "$B/panes.html?tag=b$i" >/dev/null; s=$(a snapshot)
  run hover "$(echo "$s" | ref 'button "Result 3"')"
  a text >/dev/null; a snapshot >/dev/null
  run scroll down 1500; st list
  echo "== C panes run $i: hover, click Result 5, scroll"
  a open "$B/panes.html?tag=c$i" >/dev/null; s=$(a snapshot)
  run hover "$(echo "$s" | ref 'button "Result 3"')"
  run click "$(echo "$s" | ref 'button "Result 5"')"
  run scroll down 1500; st list
  echo "== D panes run $i: hover, open again, scroll"
  a open "$B/panes.html?tag=d$i" >/dev/null; s=$(a snapshot)
  run hover "$(echo "$s" | ref 'button "Result 3"')"
  run open "$B/panes.html?tag=d${i}b"
  run scroll down 1500; st list
  echo "== E longform run $i: type 12 into Guests, hover Guests, scroll down 600"
  a open "$B/longform.html?tag=e$i" >/dev/null; s=$(a snapshot)
  g=$(echo "$s" | ref 'spinbutton "Guests"')
  run type "$g" 12
  run hover "$g"
  run scroll down 600; st guests
done
echo "== F no saved pointer: keys.html"
rm -rf $SV/home-fresh
HOMEDIR=$SV/home-fresh; a open "$B/keys.html" >/dev/null
run scroll down 2000; a text | grep -o 'scrollY=[0-9]*'
