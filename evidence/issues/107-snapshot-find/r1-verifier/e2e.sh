#!/bin/bash
# usage: e2e.sh <abx project dir> <label> <outdir>
# Throwaway Chrome on 9341 + stealth-check/server.py on 8791 serving stealth-check/www (worktree copy). Never 9222/9335.
PROJ=$1; LABEL=$2; OUT=$3
WT=/Users/dphang/dev/agent-browser-wt/issue-107
RUN=$(dirname "$0")/run-$LABEL-$(date +%H%M%S); mkdir -p $RUN/profile $RUN/home $OUT
export ABX_PORT=9341 ABX_PROFILE=$RUN/profile ABX_HOME=$RUN/home ABX_PACE=0 ABX_AGENT=v107
python3 $WT/stealth-check/server.py $WT/stealth-check/www $RUN/probe.jsonl 8791 & SRV=$!
sleep 0.5
T=$OUT/transcript-$LABEL.txt; : > $T
abx() { echo "\$ abx $*" >> $T; uv run -q --project $PROJ abx "$@" >> $T 2>&1; echo "exit=$?" >> $T; echo >> $T; }
abx open http://127.0.0.1:8791/index.html
abx snapshot
abx snapshot --all
abx snapshot --max 300
abx snapshot --max 300 --find far
REF=$(grep -o 'button "Far button" \[e[0-9]*\]' $T | tail -1 | grep -o 'e[0-9]*')
[ -z "$REF" ] && REF=$(grep -o 'button "Far button" \[e[0-9]*\]' $T | head -1 | grep -o 'e[0-9]*') && echo "# --find gave no ref; ref taken from the full snapshot: $REF" >> $T || echo "# ref taken from the --find output: $REF" >> $T
[ -n "$REF" ] && abx click $REF
abx text --max 20000
abx snapshot --find "FAR BUTTON"
abx snapshot --find BUTTON
abx snapshot --all --find "probe page"
abx snapshot --find "nothing-matches-xyz"
abx snapshot --find ""
abx snapshot --find "Hidden deal"
abx snapshot --find far --max 20
pkill -f "user-data-dir=$RUN/profile"; sleep 1; pkill -9 -f "user-data-dir=$RUN/profile"
kill $SRV
cp $RUN/probe.jsonl $OUT/probe-$LABEL.jsonl
cp $RUN/home/runs/*/actions.jsonl $OUT/actions-$LABEL.jsonl 2>/dev/null
echo done $LABEL
