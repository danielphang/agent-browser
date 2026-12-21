#!/bin/bash
# #327 r3 verifier reproduction (rf2-coder/repro.sh on this lane's ports and scratch folder, plus the r3 pages below), run once per code version: CODE=<abx project dir>. Chrome 9348 + server 8791 (up.sh).
# N runs (default 3) of each case, a fresh load each, plain `scroll` (no hover). Prints exit, page state, pointer and
# the scroll command's wall time (uv startup included, equal on both sides). CASES limits the cases (default: all).
# The verifier's r1 cases (r1-verifier/repro.sh) with the same pages, plus:
#  ML MU D  the r1 coder's modal pages (r1-coder/repro-modal.sh): modal.html?lock, modal.html, dialog.html
#  PS pseudo.html  the first screen is a ::before box: a hit test in the central half lands on generated content
# r2 verifier adds:
#  OV overlaid.html, all six kinds (aria, overlay, dialog; light DOM and &shadow): the fix wave's t_abx page
#  DP dockpanel.html scroll down 3000: the fix wave's t_abx page
#  AA AP absmodal.html?kind=aria / ?kind=plain: a modal in a position:absolute overlay, no scroll lock (rf1 residual)
# rf2 coder adds (stealth-check/www/absoverlay.html, the t_abx page for V327R2-1, with probe.js):
#  X absoverlay.html?kind=aria / ?kind=plain / ?kind=bare (an aria-modal box with no overlay)
# r3 verifier adds (r3-verifier/www-extra):
#  PO partoverlay.html?kind=plain&top=48 / &top=1 and ?kind=aria&top=48: the overlay leaves a strip of page at the top
#  FW fullwrap.html scroll down 3000: bigpanel.html inside a full-page position:absolute wrapper
SV=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v327r3
CODE=${CODE:?set CODE to the abx project dir}
HOMEDIR=$SV/home-$(echo "$CODE" | md5 | cut -c1-8)
B=http://127.0.0.1:8791
a() { ABX_PORT=9348 ABX_HOME=$HOMEDIR ABX_PROFILE=$SV/prof ABX_PACE=0 ABX_AGENT=v327r3 uv run -q --project "$CODE" abx "$@"; }
ref() { grep -F "$1" | grep -oE '\[(f[0-9]+)?e[0-9]+\]' | head -1 | tr -d '[]'; }
TIMEFORMAT='time=%R s'
run() { echo "\$ abx $*"; { time a "$@" > $SV/out.txt 2>&1; c=$?; } 2>$SV/time.txt; grep -v '^screenshot:' $SV/out.txt | head -3; echo "exit=$c $(cat $SV/time.txt)"; }
st() { a text 2>/dev/null | grep -E "^($1)=" | head -1; }
ptr() { python3 -c 'import json,sys; s=json.load(open(sys.argv[1])); print("pointer: mouse=%s" % (s.get("mouse"),))' "$HOMEDIR/agents/v327r3.json"; }
plain() { echo "== $1 run $i"; a open "$B/$2&tag=$1$i" >/dev/null; run scroll down "$3"; st "$4"; ptr; }
typed() { echo "== $1 run $i"; a open "$B/$2&tag=$1$i" >/dev/null; s=$(a snapshot)
  run type "$(echo "$s" | ref 'spinbutton "Guests"')" 12; run scroll down 600; st "$3"; ptr; }
want() { [ -z "$CASES" ] || [[ " $CASES " == *" $1 "* ]]; }
echo "code: $CODE   git: $(git -C "$CODE" rev-parse --short HEAD 2>/dev/null || echo "export of ${MAINSHA:-?}")"
for i in $(seq 1 ${N:-3}); do
  want P && plain P "bigpanel.html?" 3000 panel
  want F && typed F "midfield.html?" guests
  want L && typed L "longform.html?" guests
  want A && plain A "panes.html?" 600 list
  want SA && plain SA "shadowmodal.html?aria" 600 modal
  want SD && plain SD "shadowmodal.html?dialog" 600 modal
  want O && plain O "overlay.html?" 600 modal
  want Q && plain Q "quirks.html?" 600 page
  want K && plain K "footpanel.html?" 600 dock
  want ML && plain ML "modal.html?lock" 600 body
  want MU && plain MU "modal.html?" 600 body
  want D && plain D "dialog.html?" 600 dialog
  want PS && plain PS "pseudo.html?" 600 page
  for k in aria overlay dialog; do for sh in "" "&shadow"; do
    want OV && plain "OV-$k${sh:+-shadow}-" "overlaid.html?kind=$k$sh" 600 modal; done; done
  want DP && plain DP "dockpanel.html?" 3000 panel
  want AA && plain AA "absmodal.html?kind=aria" 600 modal
  want AP && plain AP "absmodal.html?kind=plain" 600 modal
  for k in aria plain bare; do want X && plain "X-$k-" "absoverlay.html?kind=$k" 600 modal; done
  for v in "plain&top=48" "plain&top=1" "aria&top=48"; do want PO && plain "PO-${v/&top=/-}-" "partoverlay.html?kind=$v" 600 modal; done
  want FW && plain FW "fullwrap.html?" 3000 panel
done
