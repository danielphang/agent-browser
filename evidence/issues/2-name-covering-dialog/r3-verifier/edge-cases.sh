#!/bin/bash
# Verifier r3 driver (copy of r3-coder/edge-cases.sh). Usage: edge-cases.sh <abx project dir> <label> [screenshot-prefix]
# Throwaway Chrome on 9335 (fresh profile under the scratchpad), local http.server on 8774 serving r3-verifier/pages.
# For each page: open, snapshot, click the target; if the error offers a close ref, click it, then retry the target.
PROJ=$1; LABEL=$2; SHOT=$3
WT=/Users/dphang/dev/agent-browser-wt/issue-2
E=$WT/evidence/issues/2-name-covering-dialog/r3-verifier
SP=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v3
RUN=$SP/run-$LABEL-$(date +%H%M%S); mkdir -p $RUN/profile $RUN/home
export ABX_PORT=9335 ABX_PROFILE=$RUN/profile ABX_HOME=$RUN/home ABX_PACE=0 ABX_AGENT=v3
python3 -m http.server 8774 --bind 127.0.0.1 --directory $E/pages >/dev/null 2>&1 & SRV=$!
sleep 1
echo "# $LABEL: abx project=$PROJ worktree HEAD=$(git -C $WT rev-parse --short HEAD) dirty-abx-files=$(git -C $WT status --porcelain abx | wc -l | tr -d ' ')"
abx() { echo "\$ abx $*"; uv run --project $PROJ abx "$@" 2>&1; echo "[exit $?]"; }
B=http://127.0.0.1:8774
ref() { grep -E "$1" | grep -oE '\be[0-9]+\b' | head -1; }
for p in ${PAGES:-modal sticky form cookie twodialogs offscreen chatwidget indialog indialog2 iframedialog zerobox penone loading scrollbar}; do
  echo; echo "=== $p"
  abx open $B/$p.html; S=$(abx snapshot); echo "$S"; T=$(echo "$S" | ref 'link "(Target link|Book tee times)"')
  OUT=$(abx click $T); echo "$OUT"
  [ -n "$SHOT" ] && abx screenshot $E/$SHOT-$p.png >/dev/null
  C=$(echo "$OUT" | grep -oE 'close: e[0-9]+' | grep -oE 'e[0-9]+')
  if [ -n "$C" ]; then echo "--- follow the close ref $C, then retry $T"; abx click $C; abx click $T
    echo "--- after: does the target's own dialog still exist?"; abx snapshot; fi
done
kill $SRV; pkill -f "user-data-dir=$RUN/profile"; echo done
