#!/bin/bash
# usage: e2e.sh <tree> <label> <cdp-port> <outdir>
# Real abx CLI (uv run --project <tree>/abx abx) on a throwaway Chrome (<cdp-port>, scratch profile), local server on 8789.
TREE=$1; LABEL=$2; PORT=$3; OUT=$4
S=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v109
RUN=$S/run-$LABEL; rm -rf $RUN; mkdir -p $RUN/profile $RUN/home
export ABX_PORT=$PORT ABX_PROFILE=$RUN/profile ABX_HOME=$RUN/home ABX_PACE=0 ABX_AGENT=v109
SITES=$TREE/skills/browser/sites
T=$OUT/e2e-$LABEL.txt; : > $T
abx() { echo "\$ abx $*" >> $T; uv run -q --project $TREE/abx abx "$@" >> $T 2>&1; echo "exit=$?" >> $T; }
echo "# tree=$TREE port=$PORT profile=$RUN/profile  sites dir: $SITES" >> $T
echo "# notes files before step 1: $(cd $SITES && ls)" >> $T
abx open http://127.0.0.1:8789/index.html
abx open http://127.0.0.1:8789/page2.html
abx open http://localhost:8789/index.html
abx back
echo "# creating $SITES/localhost.md" >> $T; echo "# temp verifier notes" > $SITES/localhost.md
abx open http://127.0.0.1:8789/newhost.html
abx snapshot --find "other host"
REF=$(grep -o '\[e[0-9]*\]' $T | tail -1 | tr -d '[]'); echo "# clicking $REF" >> $T
abx click $REF
abx open http://localhost:8789/index.html
abx snapshot --max 300
echo "# agent state file:" >> $T; cat $RUN/home/agents/v109.json >> $T; echo >> $T
pkill -f "user-data-dir=$RUN/profile"; sleep 2; pkill -9 -f "user-data-dir=$RUN/profile"
echo "# chrome killed" >> $T
