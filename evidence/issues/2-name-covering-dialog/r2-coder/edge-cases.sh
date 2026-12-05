#!/bin/bash
# Coder r2 edge-case driver (adapted from r1-verifier/edge-cases.sh): throwaway Chrome on 9335 (fresh profile under the
# scratchpad), local http.server on 8772 serving r2-coder/pages (r1-verifier pages + offscreen.html). Usage: edge-cases.sh
WT=/Users/dphang/dev/agent-browser-wt/issue-2
E=$WT/evidence/issues/2-name-covering-dialog/r2-coder
SP=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/cd2
RUN=$SP/run-$(date +%H%M%S); mkdir -p $RUN/profile $RUN/home
export ABX_PORT=9335 ABX_PROFILE=$RUN/profile ABX_HOME=$RUN/home ABX_PACE=0 ABX_AGENT=cd2
python3 -m http.server 8772 --bind 127.0.0.1 --directory $E/pages >/dev/null 2>&1 & SRV=$!
sleep 1
echo "# commit: $(git -C $WT rev-parse --short HEAD) dirty: $(git -C $WT status --porcelain abx | wc -l | tr -d ' ') files"
abx() { echo "\$ abx $*"; uv run --project $WT/abx abx "$@" 2>&1; echo "[exit $?]"; }
B=http://127.0.0.1:8772
ref() { grep -E "$1" | grep -oE '\be[0-9]+\b' | head -1; }
for p in sticky form cookie; do
  echo "=== $p"; abx open $B/$p.html; S=$(abx snapshot); echo "$S"; T=$(echo "$S" | ref 'link "Target link"'); abx click $T
done
for p in twodialogs offscreen; do
  echo "=== $p: click, click the reported close ref, then retry"
  abx open $B/$p.html; S=$(abx snapshot); echo "$S"; T=$(echo "$S" | ref 'link "Target link"'); OUT=$(abx click $T); echo "$OUT"
  C=$(echo "$OUT" | grep -oE 'close: e[0-9]+' | grep -oE 'e[0-9]+'); [ -n "$C" ] && abx click $C; abx click $T
  [ $p = twodialogs ] && abx screenshot $E/twodialogs-after.png
done
kill $SRV; pkill -f "user-data-dir=$RUN/profile"; echo done
