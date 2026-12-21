#!/bin/bash
# #327 r1 coder regression probe: plain `scroll down 600` on www-extra pages with a modal open, N runs (default 3)
# each, a fresh load each. CODE=<abx project dir>. Throwaway headless Chrome on 9342 (up.sh); www-extra served on 8791.
#  ML modal.html?lock: body overflow:hidden (scroll lock), a dialog whose body scrolls. Main wheels its central point.
#  MU modal.html: the same with no scroll lock.
#  D  dialog.html: a native showModal() dialog that scrolls, over a long page with no scroll lock.
SV=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/c327
CODE=${CODE:?set CODE to the abx project dir}
HOMEDIR=$SV/home-$(echo "$CODE" | md5 | cut -c1-8)
B=http://127.0.0.1:8791
a() { ABX_PORT=9342 ABX_HOME=$HOMEDIR ABX_PROFILE=$SV/prof ABX_PACE=0 ABX_AGENT=c327 uv run -q --project "$CODE" abx "$@"; }
st() { a text 2>/dev/null | grep -E "^($1)=" | head -1; }
ptr() { python3 -c 'import json,sys; s=json.load(open(sys.argv[1])); print("pointer: mouse=%s" % (s.get("mouse"),))' "$HOMEDIR/agents/c327.json"; }
echo "code: $CODE"
for i in $(seq 1 ${N:-3}); do
  for c in "ML modal.html?lock" "MU modal.html?" "D dialog.html?"; do
    set -- $c
    echo "== $1 run $i: $2 scroll down 600"
    a open "$B/$2&tag=$1$i" >/dev/null
    a scroll down 600 | head -1; st "body|dialog"; ptr
  done
done
