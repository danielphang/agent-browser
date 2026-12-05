#!/bin/bash
# Verifier matrix driver (loop 3, round 1). Usage: matrix.sh <abx project dir> <label> <pages dir> <port> <http port>
# Needs an already-running HEADLESS throwaway Chrome on <port> (not 9222/9335). For each page: open, snapshot, click the
# target ("Target link"/"Book tee times"); if the error offers a close ref, print that ref's snapshot line, click it,
# then retry the target and print the page text.
PROJ=$1; LABEL=$2; PAGES_DIR=$3; PORT=$4; HP=$5
SP=${SP:?}
RUN=$SP/run-$LABEL-$(date +%H%M%S); mkdir -p $RUN/home
export ABX_PORT=$PORT ABX_PROFILE=$SP/prof ABX_HOME=$RUN/home ABX_PACE=0 ABX_AGENT=v-$LABEL
python3 -m http.server $HP --bind 127.0.0.1 --directory $PAGES_DIR >/dev/null 2>&1 & SRV=$!
sleep 1
echo "# $LABEL: abx project=$PROJ port=$PORT"
abx() { echo "\$ abx $*"; uv run -q --project $PROJ abx "$@" 2>&1 | grep -v '^screenshot:'; echo "[exit ${PIPESTATUS[0]}]"; }
B=http://127.0.0.1:$HP
for p in ${PAGES:-$(cd $PAGES_DIR; ls *.html | sed 's/\.html$//')}; do
  echo; echo "=== $p"
  abx open $B/$p.html >/dev/null; S=$(abx snapshot); echo "$S"
  T=$(echo "$S" | grep -E 'link "(Target link|Book tee times)"' | grep -oE '\[f?[0-9]*e[0-9]+\]' | tr -d '[]' | head -1)
  OUT=$(abx click $T); echo "$OUT"
  C=$(echo "$OUT" | grep -oE 'close: f?[0-9]*e[0-9]+' | sed 's/close: //')
  if [ -n "$C" ]; then echo "--- close ref $C is: $(echo "$S" | grep -F "[$C]")"; echo "--- follow the close ref $C, then retry $T"; abx click $C; abx click $T; abx text --max 400; fi
done
kill $SRV; echo done
