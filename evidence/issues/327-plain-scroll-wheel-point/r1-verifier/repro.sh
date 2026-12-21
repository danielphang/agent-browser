#!/bin/bash
# #327 r1 verifier reproduction, run once per code version: CODE=<abx project dir>. Chrome 9343 + server 8792 (up.sh).
# N runs (default 3) of each case, a fresh load each, plain `scroll` (no hover). Prints exit, page state, pointer,
# and the scroll command's wall time (uv startup included, equal on both sides).
#  P  bigpanel.html scroll down 3000        want page=3000 panel=0 (issue proof, symptom 1)
#  F  midfield.html type 12, scroll down 600 want guests=12 page=600 (issue proof, symptom 2)
#  L  longform.html type 12, scroll down 600 regression (#288's page)
#  A  panes.html scroll down 600             regression (page that does not scroll itself)
#  SA shadowmodal.html?aria                  aria-modal dialog inside a shadow root, no scroll lock
#  SD shadowmodal.html?dialog                showModal() <dialog> inside a shadow root
#  O  overlay.html                           overlay with no aria-modal, no scroll lock (coder's residual)
#  Q  quirks.html                            quirks mode, html,body{overflow-x:hidden}: scrollingElement is null
#  K  footpanel.html                         fixed bottom panel that scrolls: cost of a search where every column fails
SV=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v327
CODE=${CODE:?set CODE to the abx project dir}
HOMEDIR=$SV/home-$(echo "$CODE" | md5 | cut -c1-8)
B=http://127.0.0.1:8792
a() { ABX_PORT=9343 ABX_HOME=$HOMEDIR ABX_PROFILE=$SV/prof ABX_PACE=0 ABX_AGENT=v327 uv run -q --project "$CODE" abx "$@"; }
ref() { grep -F "$1" | grep -oE '\[(f[0-9]+)?e[0-9]+\]' | head -1 | tr -d '[]'; }
TIMEFORMAT='time=%R s'
run() { echo "\$ abx $*"; { time a "$@" > $SV/out.txt 2>&1; c=$?; } 2>$SV/time.txt; grep -v '^screenshot:' $SV/out.txt | head -3; echo "exit=$c $(cat $SV/time.txt)"; }
st() { a text 2>/dev/null | grep -E "^($1)=" | head -1; }
ptr() { python3 -c 'import json,sys; s=json.load(open(sys.argv[1])); print("pointer: mouse=%s" % (s.get("mouse"),))' "$HOMEDIR/agents/v327.json"; }
echo "code: $CODE   git: $(git -C "$CODE" rev-parse --short HEAD 2>/dev/null || echo "export of $MAINSHA")"
for i in $(seq 1 ${N:-3}); do
  echo "== P bigpanel run $i"; a open "$B/bigpanel.html?tag=vp$i" >/dev/null; run scroll down 3000; st panel; ptr
  echo "== F midfield run $i"; a open "$B/midfield.html?tag=vf$i" >/dev/null; s=$(a snapshot)
  run type "$(echo "$s" | ref 'spinbutton "Guests"')" 12; run scroll down 600; st guests; ptr
  echo "== L longform run $i"; a open "$B/longform.html?tag=vl$i" >/dev/null; s=$(a snapshot)
  run type "$(echo "$s" | ref 'spinbutton "Guests"')" 12; run scroll down 600; st guests; ptr
  echo "== A panes run $i"; a open "$B/panes.html?tag=va$i" >/dev/null; run scroll down 600; st list; ptr
  echo "== SA shadowmodal?aria run $i"; a open "$B/shadowmodal.html?aria&tag=vsa$i" >/dev/null; run scroll down 600; st modal; ptr
  echo "== SD shadowmodal?dialog run $i"; a open "$B/shadowmodal.html?dialog&tag=vsd$i" >/dev/null; run scroll down 600; st modal; ptr
  echo "== O overlay run $i"; a open "$B/overlay.html?tag=vo$i" >/dev/null; run scroll down 600; st modal; ptr
  echo "== Q quirks run $i"; a open "$B/quirks.html?tag=vq$i" >/dev/null; run scroll down 600; st page; ptr
  echo "== K footpanel run $i"; a open "$B/footpanel.html?tag=vk$i" >/dev/null; run scroll down 600; st dock; ptr
done
