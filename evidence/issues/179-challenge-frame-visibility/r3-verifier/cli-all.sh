#!/bin/bash
# #179 r3-verifier: `abx open` + `abx snapshot` exit codes on the same local pages under main 53960da, the r2 head
# f554e6a (rf1, before the rf2 fix) and the branch, via rf2-coder/cli-proof.sh (headed throwaway Chrome abx launches
# on ABX_PORT=9394 with a scratch profile; never 9222). A local server serves <scratch>/www on 127.0.0.1:8794.
S=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/r3v179
W=/Users/dphang/dev/agent-browser-wt/issue-179
E=$W/evidence/issues/179-challenge-frame-visibility
PAGES=(shadow-inproc.html "vendorframe.html?root=closed&site=same" dupurl.html "vendorframe.html?root=closed&dup=1"
  "navvendor.html?hide=visibility" "fixedparked.html?y=15000" "vendorframe.html?hide=fixed" "vendorframe.html?root=closed"
  badge-hidden.html badge-shown.html mixed.html "cbfixed.html?cb=none&y=3000" "cbfixed.html?cb=transform&y=0"
  "cbfixed.html?cb=transform&y=3000" "cbfixed.html?cb=filter&y=3000" "cbfixed.html?cb=contain&y=3000"
  "cbfixed.html?cb=will-change&y=3000" "vendorframe.html?hide=transformed" "vendorframe.html?root=closed&hide=transformed"
  "fixedcb.html?case=inscroller" "fixedcb.html?case=inscroller&root=closed" "fixedcb.html?case=nested"
  "fixedcb.html?case=parkedskip" "fixedcb.html?case=parkedskip&root=closed")
cd "$W" || exit 1
for t in "main:$S/main/abx" "r2head:$S/r2head/abx" "branch:$W/abx"; do
  IFS=: read -r label tree <<< "$t"
  echo "\$ ABX_PORT=9394 WEB=8794 rf2-coder/cli-proof.sh <$label abx> $label <scratch> ${PAGES[*]}"
  ABX_PORT=9394 WEB=8794 bash "$E/rf2-coder/cli-proof.sh" "$tree" "$label" "$S/cli" "${PAGES[@]}"
  echo "exit=$?"
  pkill -f "remote-debugging-port=9394" ; sleep 1
  echo
done
