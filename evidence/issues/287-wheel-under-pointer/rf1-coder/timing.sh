#!/bin/zsh
# far.html timing, main vs r1 (before) vs this fix wave, interleaved one run at a time (a fresh headless Chrome each), 1440x900, so
# both see the same machine load. Appends to timing.jsonl; summary by table.py.
S=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/rf287
E=/Users/dphang/dev/agent-browser-wt/issue-287/evidence/issues/287-wheel-under-pointer/rf1-coder
cd $E
for i in 1 2 3 4 5 6 7 8; do
  for lab in main before fix; do python3 repro.py $S/$lab/abx $lab 1440x900 1 $E/timing.jsonl far; done
done
