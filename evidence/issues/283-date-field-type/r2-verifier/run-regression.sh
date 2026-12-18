#!/bin/bash
# #283 r2 verifier: main (origin/main ce0d3197, git archive to scratch) vs branch (worktree HEAD), same pages, same texts.
# Throwaway Chrome :9346 (fresh profile per run), local server :8791 serving stealth-check/www + r1 edge pages + r2 edge page.
WT=/Users/dphang/dev/agent-browser-wt/issue-283
MAIN=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/r2v283/main
E=$WT/evidence/issues/283-date-field-type/r2-verifier
EDGE=$WT/evidence/issues/283-date-field-type/r1-verifier/edge/edge.py
WWW=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/r2v283/www
export V283_CASES='[["/edge.html","Stretch date",0,"02/16/2029",["--clear"]],["/edge.html","Nomonth date",0,"16/2029",["--clear"]],["/edge.html","Season",0,"03/2028",["--clear"]],["/edge.html","Local when",0,"02/16/2029 10:30 AM",["--clear"]],["/edge.html","Week no",0,"05/2028",["--clear"]],["/edge.html","Rtl date",0,"02/16/2029",["--clear"]],["/edge.html","Narrow date",0,"02/16/2029",["--clear"]],["/frames283.html","Tee date",0,"02/16/2029",["--clear"]],["/frames283.html","Tee date",1,"02/16/2029",["--clear"]],["/dates.html","Tee time",0,"10:30 PM",[]],["/edgeprobe.html?tag=v283","Probe date",0,"02/16/2029",["--clear"]],["/edgeprobe.html?tag=v283","Probe time",0,"10:30 PM",["--clear"]],["/edge-r2.html","Hidmonth date",0,"16/2029",["--clear"]],["/edge-r2.html","Noedit date",0,"02/16/2029",["--clear"]],["/edge-r2.html","Nohour time",0,"30PM",["--clear"]]]'
for side in main branch; do
  [ $side = main ] && T=$MAIN || T=$WT
  lsappinfo info -only bundleid "$(lsappinfo front)" | grep -o 'bundleID="[^"]*"' > $E/repro-$side-screen-state.txt
  { echo "# $side: $T"; python3 $WT/evidence/issues/283-date-field-type/r1-verifier/repro.py $T 5; echo "exit=$?"; } > $E/repro-$side.txt 2>&1
  mkdir -p $E/edge/$side
  lsappinfo info -only bundleid "$(lsappinfo front)" | grep -o 'bundleID="[^"]*"' > $E/edge/$side/screen-state.txt
  { echo "# $side: abx from $T/abx; www=$WWW; 3 fresh loads per case"; V283_OUT=$E/edge/$side python3 $EDGE $T/abx $WWW 3; echo "exit=$?"; } > $E/edge/$side/edge.txt 2>&1
  python3 $WT/evidence/issues/283-date-field-type/r1-verifier/edge/probe_summary.py $E/edge/$side/probe-log.jsonl > $E/edge/$side/probe-summary.txt 2>&1
done
echo REGRESSION-DONE
