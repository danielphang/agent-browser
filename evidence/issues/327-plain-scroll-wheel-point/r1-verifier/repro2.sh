#!/bin/bash
# #327 r1 verifier: plain `scroll down 600` on documents Chrome lays out itself: a tall image (tall.png), a text file
# (long.txt), a PDF (doc.pdf). CODE=<abx project dir>; Chrome 9343 + server 8792 (up.sh; re-run it after adding
# www-extra files). After each scroll, diag_scrolly.py reads the tab's scrollY, compatMode and scrollingElement over CDP.
SV=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v327
WT=/Users/dphang/dev/agent-browser-wt/issue-327
CODE=${CODE:?set CODE to the abx project dir}
HOMEDIR=$SV/home-$(echo "$CODE" | md5 | cut -c1-8)
B=http://127.0.0.1:8792
a() { ABX_PORT=9343 ABX_HOME=$HOMEDIR ABX_PROFILE=$SV/prof ABX_PACE=0 ABX_AGENT=v327 uv run -q --project "$CODE" abx "$@"; }
echo "code: $CODE"
for i in $(seq 1 ${N:-3}); do
  for p in tall.png long.txt doc.pdf; do
    echo "== $p run $i"; a open "$B/$p?tag=v2$i" | head -2
    echo '$ abx scroll down 600'; a scroll down 600 2>&1 | grep -v '^screenshot:' | head -2; echo "exit=${PIPESTATUS[0]}"
    uv run -q --project $WT/abx python $WT/evidence/issues/327-plain-scroll-wheel-point/r1-verifier/diag_scrolly.py "$p?tag=v2$i"
  done
done
