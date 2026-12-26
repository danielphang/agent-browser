#!/bin/zsh
# r1 verifier runs for #361, one at a time in lane A2 (CDP 9350, web 8871, base $TMPDIR/abx-it-a2), from the worktree root.
#   1 full t_abx.py on the branch                        -> integration.txt, it/
#   2 check_tabs_journey alone on the branch             -> alone-branch.txt
#   3 check_tabs_journey alone on origin/main's tree with the branch's t_abx.py and fixture pages copied in
#     (main-vs-branch: same reproduction, main's abx)    -> alone-main.txt
#   4 check_tabs_journey on the branch with no 1 s pause between commands -> nopause.txt
# Before each run: frontmost app to screen-state-<name>.txt, load average to loadavg-<name>.txt.
W=/Users/dphang/dev/agent-browser-wt/issue-361
E=$W/evidence/issues/361-compare-tabs-journey/r1-verifier
MAIN=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/main-tree
RC=$W/evidence/issues/361-compare-tabs-journey/r1-coder/run_check.py
export ABX_IT_CDP_PORT=9350 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2
cd $W
pre() {
  lsappinfo info -only bundleid "$(lsappinfo front)" > $E/screen-state-$1.txt 2>&1
  sysctl -n vm.loadavg > $E/loadavg-$1.txt
}
run() {  # name, root, cmd...
  local name=$1 root=$2; shift 2
  pre $name
  { echo "\$ $*   # root=$root head=$(git -C $W rev-parse --short HEAD) lane A2; screen: $(grep -o 'bundleID=.*' $E/screen-state-$name.txt); loadavg $(cat $E/loadavg-$name.txt)"
    (cd $root && "$@") 2>&1; echo "exit=$?"; } > $E/$name.txt
}
run integration $W uv run --project abx python stealth-check/t_abx.py --out $E/it
run alone-branch $W uv run --project abx python $RC . check_tabs_journey
run alone-main $MAIN uv run --project abx python $RC . check_tabs_journey
run nopause $W uv run --project abx python $RC . $E/nopause.py:run
echo ALL-DONE
