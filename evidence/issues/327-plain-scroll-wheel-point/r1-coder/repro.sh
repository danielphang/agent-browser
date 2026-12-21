#!/bin/bash
# #327 reproduction, run once per code version: CODE=<abx project dir>. Throwaway headless Chrome on 9342 and the
# probe server on 8790 (up.sh). N runs (default 3) of each case, a fresh load each:
#  P  bigpanel.html (a 70vw x 70vh panel that scrolls on its own at the top of a long page): `scroll down 3000`, no
#     hover. Want page=3000 and panel=0.
#  F  midfield.html (a 50vw number field about 65vh down): `type 12` into Guests (it keeps focus), `scroll down 600`.
#     Want guests=12 and page=600.
#  L  longform.html (#287/#288's page; Guests at the top): `type 12` into Guests, `scroll down 600`. Want guests=12
#     and page=600 (main passes; regression check).
#  A  panes.html (a page that does not scroll itself: a list pane beside a map): `scroll down 600`, no hover. Main's
#     random central point; the branch must not wheel a point that scrolls nothing (regression check). Prints state.
SV=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/c327
CODE=${CODE:?set CODE to the abx project dir}
HOMEDIR=$SV/home-$(echo "$CODE" | md5 | cut -c1-8)
B=http://127.0.0.1:8790
a() { ABX_PORT=9342 ABX_HOME=$HOMEDIR ABX_PROFILE=$SV/prof ABX_PACE=0 ABX_AGENT=c327 uv run -q --project "$CODE" abx "$@"; }
ref() { grep -F "$1" | grep -oE '\[(f[0-9]+)?e[0-9]+\]' | head -1 | tr -d '[]'; }
run() { echo "\$ abx $*"; a "$@" > $SV/out.txt 2>&1; c=$?; grep -v '^screenshot:' $SV/out.txt | head -2; echo "exit=$c"; }
st() { a text 2>/dev/null | grep -E "^($1)=" | head -1; }
ptr() { python3 -c 'import json,sys; s=json.load(open(sys.argv[1])); print("pointer: mouse=%s" % (s.get("mouse"),))' "$HOMEDIR/agents/c327.json"; }
echo "code: $CODE   home: $HOMEDIR   git: $(git -C "$CODE" rev-parse --short HEAD 2>/dev/null || echo export)"
for i in $(seq 1 ${N:-3}); do
  echo "== P bigpanel run $i: scroll down 3000"
  a open "$B/bigpanel.html?tag=p$i" >/dev/null
  run scroll down 3000; st panel; ptr
  echo "== F midfield run $i: type 12 into Guests, scroll down 600"
  a open "$B/midfield.html?tag=f$i" >/dev/null; s=$(a snapshot)
  run type "$(echo "$s" | ref 'spinbutton "Guests"')" 12
  run scroll down 600; st guests; ptr
  echo "== L longform run $i: type 12 into Guests, scroll down 600"
  a open "$B/longform.html?tag=l$i" >/dev/null; s=$(a snapshot)
  run type "$(echo "$s" | ref 'spinbutton "Guests"')" 12
  run scroll down 600; st guests; ptr
  echo "== A panes run $i: scroll down 600 (no hover)"
  a open "$B/panes.html?tag=a$i" >/dev/null
  run scroll down 600; st list; ptr
done
