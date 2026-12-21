#!/bin/bash
# #327 r1 verifier: re-run of the coder's light-DOM modal probes (r1-coder/www-extra/modal.html, dialog.html, copied
# into the served folder) on this verifier's Chrome 9343 + server 8792, plain `scroll down 600`, N runs (default 3).
#  ML modal.html?lock (aria-modal, body overflow:hidden)   MU modal.html (aria-modal, no lock)   D dialog.html (showModal)
SV=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v327
CODE=${CODE:?set CODE to the abx project dir}
cp /Users/dphang/dev/agent-browser-wt/issue-327/evidence/issues/327-plain-scroll-wheel-point/r1-coder/www-extra/*.html $SV/www/
HOMEDIR=$SV/home-$(echo "$CODE" | md5 | cut -c1-8)
B=http://127.0.0.1:8792
a() { ABX_PORT=9343 ABX_HOME=$HOMEDIR ABX_PROFILE=$SV/prof ABX_PACE=0 ABX_AGENT=v327 uv run -q --project "$CODE" abx "$@"; }
st() { a text 2>/dev/null | grep -E "^($1)=" | head -1; }
echo "code: $CODE"
for i in $(seq 1 ${N:-3}); do
  for c in "ML modal.html?lock" "MU modal.html?" "D dialog.html?"; do
    set -- $c
    echo "== $1 run $i: $2 scroll down 600"; a open "$B/$2&tag=v3$1$i" >/dev/null
    a scroll down 600 2>&1 | head -1; st "body|dialog"
  done
done
