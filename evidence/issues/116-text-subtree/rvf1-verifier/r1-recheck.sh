#!/bin/bash
# Independent re-check of review finding R1 (#116): REPORT.md and the live PR body must cite the r2 verifier's full
# integration run at c185fdcd, and REPORT.md must not list that run as not exercised.
# usage: r1-recheck.sh <worktree> <report.py>   (the live PR body is fetched separately into pr-body-live.md)
wt=$1; report=$2
ev=$wt/evidence/issues/116-text-subtree
raw=/Users/dphang/dev/agent-browser-evidence/issues/116-text-subtree/r2-verifier/integration.txt
echo "\$ $0 $*"
echo "HEAD $(git -C "$wt" rev-parse HEAD)"
echo
echo "--- 1. REPORT.md 'Not exercised' section (want: no line naming the rf1/removed-node full run)"
sed -n '/^## Not exercised$/,/^## Nits$/p' "$ev/REPORT.md"
echo "lines naming 'full integration run on the rf1 fix' in that section: $(sed -n '/^## Not exercised$/,/^## Nits$/p' "$ev/REPORT.md" | grep -c 'full integration run on the rf1 fix')"
echo "lines naming it anywhere in REPORT.md prose (above ## Checks): $(sed -n '1,/^## Checks$/p' "$ev/REPORT.md" | grep -c 'full integration run on the rf1 fix')"
echo
echo "--- 2. Checks tables vs report.py at HEAD, rounds before this one (want identical)"
diff <(sed -n '/^## Checks$/,$p' "$ev/REPORT.md" | tail -n +3) \
     <(python3 "$report" "$ev" | awk '/^### rvf1-verifier/{exit} {print}') && echo "identical"
echo "round headings in REPORT.md: $(grep -o '^### [a-z0-9-]* — ' "$ev/REPORT.md" | sed 's/^### //; s/ — $//' | tr '\n' ' ')"
echo
echo "--- 3. raw r2 integration file: sha256 vs MANIFEST.tsv, and the lines REPORT.md quotes"
echo "sha256 raw:      $(shasum -a 256 "$raw" | cut -d' ' -f1)"
echo "MANIFEST.tsv:    $(grep '^r2-verifier/integration.txt	' "$ev/MANIFEST.tsv" | cut -f3)"
echo "line count: $(wc -l < "$raw")"
echo "line 1:    $(sed -n 1p "$raw")"
for n in 173 174 175 1974; do echo "line $n: $(sed -n ${n}p "$raw" | cut -c1-400)"; done
echo "FAIL lines: $(grep -c '^FAIL' "$raw")"
echo "NOT-EXERCISED lines: $(grep -c '^NOT-EXERCISED' "$raw"); of them saying 'screen locked': $(grep '^NOT-EXERCISED' "$raw" | grep -c 'screen locked')"
echo
echo "--- 4. REPORT.md's quote of the removed-node check is in the raw line"
grep -c "refs=\['e380', 'e384'\] outs=\[(1, 'error: stale ref, run snapshot" "$raw"
echo
echo "--- 5. removed-summary.txt: reads after removal (REPORT.md says 30, all exit 1 stale ref, in 3 fresh loads)"
s=/Users/dphang/dev/agent-browser-evidence/issues/116-text-subtree/r2-verifier/removed-summary.txt
grep -iE 'total|after removal|loads|summary' "$s" | head -20
echo
echo "--- 6. files outside evidence/ that differ between c185fdcd (the r2 full run) and HEAD, working tree included (want none)"
git -C "$wt" diff --name-only c185fdcd HEAD -- ':(top)' ':(top,exclude)evidence'
git -C "$wt" status --porcelain --untracked-files=all -- ':(top)' ':(top,exclude)evidence'
for p in abx skills stealth-check; do echo "tree $p: c185fdcd $(git -C "$wt" rev-parse c185fdcd:$p) HEAD $(git -C "$wt" rev-parse HEAD:$p)"; done
echo "end"
