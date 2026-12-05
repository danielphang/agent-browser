#!/bin/bash
# Baseline on origin/main (git archive copy) + native showModal check on the branch. Throwaway Chrome 9335, fresh profile.
WT=/Users/dphang/dev/agent-browser-wt/issue-2
E=$WT/evidence/issues/2-name-covering-dialog/r1-verifier
SP=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/vf
RUN=$SP/run2-$(date +%H%M%S); mkdir -p $RUN/profile $RUN/home
export ABX_PORT=9335 ABX_PROFILE=$RUN/profile ABX_HOME=$RUN/home ABX_PACE=0 ABX_AGENT=vf
python3 -m http.server 8772 --bind 127.0.0.1 --directory $E/pages >/dev/null 2>&1 & SRV=$!
sleep 1
B=http://127.0.0.1:8772
ref() { grep -E "$1" | grep -oE '\be[0-9]+\b' | head -1; }
for proj in $SP/main/abx $WT/abx; do
  abx() { echo "\$ abx $*   [project=$proj]"; uv run --project $proj abx "$@" 2>&1; echo "[exit $?]"; }
  for p in sticky twodialogs form; do
    echo "=== $p"; abx open $B/$p.html; T=$(abx snapshot | ref 'link "Target link"'); abx click $T
  done
done
abx() { echo "\$ abx $*"; uv run --project $WT/abx abx "$@" 2>&1; echo "[exit $?]"; }
echo "=== native showModal (branch)"
abx open $B/native.html; T=$(abx snapshot | ref 'link "Target link"'); sleep 2
abx screenshot $E/native-before-click.png; abx click $T; abx snapshot; abx screenshot $E/native-after-click.png
kill $SRV; pkill -f "user-data-dir=$RUN/profile"; echo done
