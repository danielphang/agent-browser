#!/bin/bash
# r4 verifier: the same reproductions run one after another on main (origin/main c83809f), the branch head (4abde45)
# and, for R2-1 only, the commit before the fix (e751399: the merge plus the R2-1 test), each from a git archive.
# www = the branch's stealth-check/www plus r1-verifier/www-extra/chain.html.
S=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/r4v146; E=/Users/dphang/dev/agent-browser-wt/issue-146/evidence/issues/146-closed-tab-opener/r4-verifier; EV=/Users/dphang/dev/agent-browser-wt/issue-146/evidence/issues/146-closed-tab-opener
for n in main branch; do
  lsappinfo info -only bundleid "$(lsappinfo front)" > $E/screen-state-repro-$n.txt; sysctl -n vm.loadavg > $E/loadavg-repro-$n.txt
  python3 $EV/r1-verifier/repro_v.py $S/$n/abx $S/www $E/repro-$n 3 > $E/repro-$n.txt 2>&1; echo "exit $?" >> $E/repro-$n.txt
done
for n in main prefix branch; do
  lsappinfo info -only bundleid "$(lsappinfo front)" > $E/screen-state-status-$n.txt; sysctl -n vm.loadavg > $E/loadavg-status-$n.txt
  python3 $E/repro_status_real.py $EV/r1-verifier/repro_v.py $S/$n/abx $S/www $E/status-$n 3 > $E/status-$n.txt 2>&1; echo "exit $?" >> $E/status-$n.txt
done
echo ALLDONE
