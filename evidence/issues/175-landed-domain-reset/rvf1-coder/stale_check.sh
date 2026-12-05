#!/bin/zsh
# usage: stale_check.sh <REPORT.md> <live PR body file>
R=$1; B=$2
P='rounds pending|not rerun|next verifier|[Nn]eeds a ruling|093d37a( and 0b7ce24)? \(added lines only\)'
echo "\$ awk '/^## Gates/{exit} {print}' REPORT.md | grep -nE '$P'  # prose above the Gates tables (the tables quote each round's verdict as written)"
awk '/^## Gates/{exit} {print}' $R | grep -nE "$P"; echo "matches exit=$? (1 = none)"
echo
echo "\$ grep -nE '$P' <PR #193 body, fetched with gh pr view --json body after gh pr edit>"
grep -nE "$P" $B; echo "matches exit=$? (1 = none)"
echo
echo "\$ grep -n '^### ' REPORT.md  # gate sections from report.py"
grep -n '^### ' $R
echo
echo "\$ grep -noE '(r3-verifier|rvf1-coder)/[a-z0-9*-]+\.txt' REPORT.md  # proof rows and Gates cite these (prose rows: lines < $(grep -n '^## Gates' $R | cut -d: -f1))"
awk '/^## Gates/{exit} {print}' $R | grep -noE '(r3-verifier|rvf1-coder)/[a-z0-9*-]+\.txt'
echo
echo "\$ grep -nE 'r3-verifier|rvf1-coder' <PR body>"
grep -nE 'r3-verifier|rvf1-coder' $B
echo
echo "\$ for each cited file in the REPORT.md prose: test -f"
for f in $(awk '/^## Gates/{exit} {print}' $R | grep -oE '(r[0-9a-z]+-[a-z]+)/[a-z0-9.*-]+\.(txt|json)' | sort -u); do
  ls $(dirname $R)/$~f >/dev/null 2>&1 && echo "ok $f" || echo "MISSING $f"
done
