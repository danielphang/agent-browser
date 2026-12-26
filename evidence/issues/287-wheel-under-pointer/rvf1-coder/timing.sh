#!/bin/zsh
# far.html (no inner scroller; Go 300vh down, page idle): the far click's wall time, main vs review r1 HEAD (a01bd311,
# code 4cc60df5) vs this fix wave, interleaved one run at a time, a fresh headless Chrome 158 each, 1440x900, driven by
# rf1-coder/repro.py (scenario far). Appends to timing.jsonl. (timing-poll40.jsonl: an earlier, stopped run of this script with the
# box re-read every 40 ms instead of 16 ms.)
S=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/rvf287
E=/Users/dphang/dev/agent-browser-wt/issue-287/evidence/issues/287-wheel-under-pointer
export RF287=$S
for i in 1 2 3 4 5 6 7 8; do
  for lab in main head fix; do python3 -I $E/rf1-coder/repro.py $S/$lab/abx $lab 1440x900 1 $E/rvf1-coder/timing.jsonl far; done
done
