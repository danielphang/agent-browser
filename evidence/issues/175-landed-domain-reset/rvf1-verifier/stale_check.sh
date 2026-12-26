#!/bin/sh
# Re-check RV1: stale phrases from r1-review/stale-report.txt must be gone from REPORT.md and the PR body,
# and the correct facts must be present. Run from the worktree root.
D=evidence/issues/175-landed-domain-reset
B=$D/rvf1-verifier/pr-body.txt   # gh pr view 193 --json body --jq .body, saved at this head
# The stale-phrase scan covers REPORT.md's prose (above '## Gates'). The Gates section is report.py's verbatim copy
# of each round's verdict.json: earlier rounds' rows say what was true at that round (e.g. rf2-coder's
# not-exercised rows) and RV1's own claim quotes the stale phrases; report-tables.txt checks that section separately.
P=$D/rvf1-verifier/report-prose.txt
sed '/^## Gates/,$d' $D/REPORT.md > $P
fail=0
for pat in "re-verify and reviewer rounds pending" "not rerun at rf2" "next verifier owns" "Needs a ruling" \
           "need the next verifier" "for the next verifier" "added lines only" "rounds pending"; do
  for f in $P $B; do
    if grep -nF "$pat" "$f" >/dev/null; then echo "STALE in $f: '$pat'"; grep -nF "$pat" "$f"; fail=1; fi
  done
done
echo "--- presence checks"
check() { if grep -nF "$2" "$1" >/dev/null; then echo "ok   $1 has '$2'"; else echo "MISS $1 lacks '$2'"; fail=1; fi; }
check $D/REPORT.md "### r3-verifier — verifier round 3"
check $D/REPORT.md "r3-verifier/e2e-main.txt"
check $D/REPORT.md "r3-verifier/e2e-branch.txt"
check $D/REPORT.md "r3-verifier/redirect-main.txt"
check $D/REPORT.md "r3-verifier/newtab-branch.txt"
check $D/REPORT.md "093d37a adds the Done-when cases to \`test_pace.py\` and changes the \`Pacer.response\` row"
check $B "093d37a adds the Done-when cases and changes the CONTRACT.md \`Pacer.response\` row"
check $B "r3-verifier/e2e-branch.txt"
check $B "r3-verifier/redirect-*.txt"
check $B "REPORT.md](https://github.com/danielphang/agent-browser/blob/issue/175-landed-domain-reset/evidence/issues/175-landed-domain-reset/REPORT.md)"
echo "--- PR body line count (content lines, trailing jq newline excluded)"
python3 -c "import sys;b=open(sys.argv[1]).read().rstrip('\n');n=b.count('\n')+1;print(n,'lines', 'ok (<=40)' if n<=40 else 'OVER 40')" $B
echo "--- PR body headings in order"
grep -n '^## ' $B
echo "stale-check exit: $fail"
exit $fail
