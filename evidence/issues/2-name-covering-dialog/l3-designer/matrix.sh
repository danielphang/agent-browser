#!/bin/bash
# Designer (loop 3) matrix driver. Usage: matrix.sh <abx project dir> <label> <pages dir> <port>
# Uses an already-running HEADLESS throwaway Chrome on <port> (not 9222/9335; no window, no focus change), so it never
# competes with the integration lane. Local http.server on 8791 serves <pages dir>. For each page: open, snapshot,
# click the target; if the error offers a close ref, click it, then retry the target.
PROJ=$1; LABEL=$2; PAGES_DIR=$3; PORT=$4
SP=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/designer2
RUN=$SP/run-$LABEL-$(date +%H%M%S); mkdir -p $RUN/home
export ABX_PORT=$PORT ABX_PROFILE=$SP/prof ABX_HOME=$RUN/home ABX_PACE=0 ABX_AGENT=d3-$LABEL
python3 -m http.server 8791 --bind 127.0.0.1 --directory $PAGES_DIR >/dev/null 2>&1 & SRV=$!
sleep 1
echo "# $LABEL: abx project=$PROJ ($(git -C $PROJ/.. rev-parse --short HEAD 2>/dev/null || echo archive)) port=$PORT"
abx() { echo "\$ abx $*"; uv run -q --project $PROJ abx "$@" 2>&1 | grep -v '^screenshot:'; echo "[exit ${PIPESTATUS[0]}]"; }
B=http://127.0.0.1:8791
for p in ${PAGES:-$(cd $PAGES_DIR; ls *.html | sed 's/\.html$//')}; do
  echo; echo "=== $p"
  abx open $B/$p.html >/dev/null; S=$(abx snapshot); echo "$S"
  T=$(echo "$S" | grep -E 'link "(Target link|Book tee times)"' | grep -oE '\[f?[0-9]*e[0-9]+\]' | tr -d '[]' | head -1)
  OUT=$(abx click $T); echo "$OUT"
  C=$(echo "$OUT" | grep -oE 'close: f?[0-9]*e[0-9]+' | sed 's/close: //')
  if [ -n "$C" ]; then echo "--- follow the close ref $C, then retry $T"; abx click $C; abx click $T; fi
done
kill $SRV; echo done
