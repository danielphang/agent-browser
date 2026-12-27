#!/bin/bash
# Reproduces review finding R1: does REPORT.md (and the PR body) still lag the r2 verifier's full integration run?
# usage: r1-check.sh <evidence folder> <saved PR body> <report.py>
ev=$1; body=$2; report=$3
echo "\$ $0 $*"
echo "HEAD $(git -C "$ev" rev-parse HEAD)"
echo "--- lines of REPORT.md's Not exercised section naming the rf1 full run (want 0)"
sed -n '/^## Not exercised$/,/^## Nits$/p' "$ev/REPORT.md" | grep -c "full integration run on the rf1 fix"
echo "--- REPORT.md Not exercised section, as it stands"
sed -n '/^## Not exercised$/,/^## Nits$/p' "$ev/REPORT.md"
echo "--- rounds with a verdict.json (<) vs rounds with a Checks section in REPORT.md (>) (want no lines)"
diff <(for v in "$ev"/*/verdict.json; do basename "$(dirname "$v")"; done | sort) \
     <(grep -o '^### [a-z0-9-]* — ' "$ev/REPORT.md" | sed 's/^### //; s/ — $//' | sort)
echo "--- REPORT.md Checks section vs report.py output (want no diff)"
diff <(sed -n '/^## Checks$/,$p' "$ev/REPORT.md" | tail -n +3) <(python3 "$report" "$ev") && echo "identical"
echo "--- PR body lines citing the c185fdcd full run (want at least one)"
grep -n 'c185fdcd' "$body"
echo "--- files outside evidence/ that differ from c185fdcd, the commit the r2 full run tested, working tree included (want none)"
git -C "$ev" diff --stat c185fdcd -- ':(top)' ':(top,exclude)evidence'
git -C "$ev" status --porcelain --untracked-files=all -- ':(top)' ':(top,exclude)evidence'
