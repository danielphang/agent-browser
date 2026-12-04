# Issue #81 — evidence report

**Outcome: left open (draft).** Not merged: the merge rule does not hold. See "Why not merged" and `POSTMORTEM.md`.

## What changed
- `stealth-check/t_abx.py`: on a locked screen (frontmost before launch = `com.apple.loginwindow`) the focus/front-app
  checks print `NOT-EXERCISED` instead of `FAIL … NOT EXERCISED`; `check()` still returns False for them (never a
  pass). New `exit_code()` returns 1 only on a FAIL. New `summary()` adds the not-exercised count to the SUMMARY line.
- `README.md`: documents the new status and summary line.
- New unit tests `abx/tests/test_it_status.py` (tests commit c05f23d; red run `r1-coder/red.txt`, 7 failed for the
  right reason).

## Proof so far
- Locked-screen integration run (coder, lane A): three `NOT-EXERCISED` lines (integration.txt lines 4, 55, 57),
  zero `^FAIL` lines, `SUMMARY: 49 PASS, 0 FAIL, 3 not exercised, 35 INFO; exit 0`, `[exit 0]` —
  `r1-coder/integration.txt`, `r1-coder/screen-state.txt`. Spot-checked by the gatekeeper.
- Real FAIL still exits 1: unit tests, `r1-coder/unit.txt`, `r1-review/unit.txt` (202 passed on 63215b3).
- Code review r1: gate pass, 3 nits (`r1-review/verdict.json`).

## Unproven / not-exercised
- No verifier round exists. The only integration proof is the coder's own run (principle 3: nobody checks their own work).
- Unlocked integration run unchanged: not exercised (screen locked); unit coverage only.
- Main-vs-branch regression run: not exercised.
- The 3 focus checks were not exercised on any code (locked screen).

## Why not merged
- **Blocking (Severity e):** `stealth-check/t_abx.py` lines changed after tests commit c05f23d
  (`r1-coder/test-diff.txt`) and `DECISIONS.md` has no ruling on them. The test-change rule says the round's verifier
  rules; there was no verifier, and unruled at the gatekeeper means blocking. The gatekeeper did not rule it in the
  verifier's place.
- Merge rule (1) cannot be evaluated for the verifier: no verifier `verdict.json` (`r1-gatekeeper/gates.txt`,
  "verifier verdicts found: 0"), and the loop cap was reported as reached.

## Next step
One verifier round (lane A): rule the t_abx.py change in `DECISIONS.md` (it is the implementation of #81, which the
reviewer and gatekeeper read as not weakening any check), re-run the locked/unlocked integration run and the
main-vs-branch regression, then the merge rule. Open nits R1–R3 from `r1-review/verdict.json` can then go to one
follow-up issue.

## Decisions made without you
- Status label `NOT-EXERCISED` (hyphenated, matches the verdict schema).
- Proposed, not applied (skill-change path): in `dev-skills/devel-workflow/SKILL.md` (Project rules, locked screen),
  replace the sentence about lock-forced `FAIL … NOT EXERCISED` lines and their exit 1 with: "`t_abx.py` prints
  lock-forced focus checks as `NOT-EXERCISED` and counts them on its SUMMARY line; they do not set exit 1 — record
  them as `not-exercised`, never `pass`."
- Gatekeeper left the PR as a draft rather than ruling the test change itself (conservative option).

## Gates
`r1-gatekeeper/gates.txt`

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-81-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["issue proof, unlocked integration run unchanged (0 not exercised)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: abx/tests/test_it_status.py red on the tests commit c05f23d (7 failed: FAIL != NOT-EXERCISED, no exit_code/summary) | pass | `r1-coder/red.txt` |
| full unit suite green (cd abx && uv run pytest -q): 202 passed | pass | `r1-coder/unit.txt` |
| issue proof, locked screen: t_abx.py exits 0 with 'SUMMARY: 49 PASS, 0 FAIL, 3 not exercised, 35 INFO; exit 0' | pass | `r1-coder/integration.txt` |
| issue proof, real FAIL still exits 1 alongside NOT-EXERCISED (unit: test_real_fail_still_exits_1_alongside_not_exercised, test_locked_screen_does_not_hide_a_real_failure) | pass | `r1-coder/unit.txt` |
| issue proof, unlocked integration run unchanged (0 not exercised) | not-exercised | screen-state.txt: frontmost bundleID=com.apple.loginwindow (screen locked); covered only by unit test_unlocked_focus_check_unchanged / test_unlocked_summary_reports_zero_not_exercised |
| tests-untouched diff since tests commit: abx/tests unchanged; stealth-check/t_abx.py changed (it is the subject of the issue: check() status, exit_code(), summary(), docstring) - needs the verifier's ruling in DECISIONS.md | pass | `r1-coder/test-diff.txt` |
| main-vs-branch regression run | not-exercised | Left to the verifier (one integration lane at a time); branch run only in integration.txt |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-81-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["issue proof, locked-screen integration run exits 0 with '3 not exercised' (reviewer did not re-run; lane A only, one at a time)", "issue proof, unlocked run unchanged", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on PR head 63215b3 (cd abx && uv run pytest -q): 202 passed | pass | `r1-review/unit.txt` |
| tests-untouched diff: abx/tests unchanged since tests commit c05f23d (t_abx.py change is the issue's subject; ruling is the verifier's, see nit R3) | pass | `r1-review/tests-untouched.txt` |
| issue proof, locked-screen integration run exits 0 with '3 not exercised' (reviewer did not re-run; lane A only, one at a time) | not-exercised | Reviewer is not lane A. Opened ../r1-coder/integration.txt: lines 3,55,57 are the 3 NOT-EXERCISED lines, no ^FAIL lines, line 91 'SUMMARY: 49 PASS, 0 FAIL, 3 not exercised, 35 INFO; exit 0', line 92 '[exit 0]'; grep counts 49 PASS / 36 INFO lines (one INFO is the bare print at t_abx.py:403, not a check), consistent with the summary. |
| issue proof, unlocked run unchanged | not-exercised | Screen locked per ../r1-coder/screen-state.txt (com.apple.loginwindow); unit-only coverage (test_unlocked_focus_check_unchanged, test_unlocked_summary_reports_zero_not_exercised). |
| main-vs-branch regression run | not-exercised | Not run by reviewer (integration lane A only); verifier's job this round. |
