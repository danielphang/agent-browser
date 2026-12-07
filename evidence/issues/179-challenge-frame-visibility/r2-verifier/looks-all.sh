#!/bin/bash
# r2-verifier #179: Tab.challenge looks (r1-verifier/looks.py) under main, r1 (9d8d039) and the branch, same pages.
S=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/r2v179
W=/Users/dphang/dev/agent-browser-wt/issue-179
E=$W/evidence/issues/179-challenge-frame-visibility
cp "$E/r2-verifier/www/cbfixed.html" "$S/www/"
cd "$W" || exit 1
PAGES=(vendorframe.html? "vendorframe.html?root=closed" "vendorframe.html?root=open" "vendorframe.html?root=closed&site=same"
  "vendorframe.html?hide=visibility" "vendorframe.html?hide=above" "vendorframe.html?root=closed&hide=above"
  "vendorframe.html?root=closed&hide=visibility" "vendorframe.html?hide=below" "vendorframe.html?hide=scrolled"
  "vendorframe.html?root=closed&hide=scrolled" "vendorframe.html?hide=fixed" "vendorframe.html?root=closed&dup=1"
  shadow-inproc.html shadow-oopif.html badge-shown.html badge-hidden.html fixedright.html opacity.html dupurl.html
  navvendor.html "navvendor.html?hide=visibility" "navvendor.html?hide=visibility&big=16000" "fixedparked.html?y=0"
  "fixedparked.html?y=15000" mixed.html "mixed.html?big=16000" big.html index.html frames.html
  "cbfixed.html?cb=none&y=3000" "cbfixed.html?cb=transform&y=0" "cbfixed.html?cb=transform&y=3000"
  "cbfixed.html?cb=filter&y=3000" "cbfixed.html?cb=contain&y=3000" "cbfixed.html?cb=will-change&y=3000")
for t in "main:$S/main/abx:git archive origin/main 53960da" "r1:$S/r1/abx:git archive 9d8d039 (r1 fix, before rf1)" \
         "branch:$W/abx:worktree a9a18f6"; do
  IFS=: read -r label tree desc <<< "$t"
  echo "\$ uv run --project <$desc>/abx python evidence/issues/179-challenge-frame-visibility/r1-verifier/looks.py <www: stealth-check/www + r1-coder/spike/www + r1-verifier/www + rf1-coder/www + r2-verifier/www> $label ${PAGES[*]}"
  uv run -q --project "$tree" python "$E/r1-verifier/looks.py" "$S/www" "$label" "${PAGES[@]}" 2>&1
  echo "exit=$?"
  echo
done
