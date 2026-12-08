# #283 report: `type` on a date or time field's ref starts at the field's first shown part

## What changed
- `type` on an `<input type=date|time|month|week|datetime-local>` presses inside the field's first shown part (Month
  in an en-US date field, Hours in a time field), not at a random point 20-80% across the whole box. Chrome sends
  typed keys to the part a click lands on, so on main a click on Day or Year started the date there (`02/16/2029` set
  `162029-01-02`) and abx printed `ok`. The part is the first `role=spinbutton` element in the input's user-agent
  shadow tree, read with `DOM.describeNode` (depth -1, pierce), that `STYLE_JS` does not call hidden; with none shown,
  `type` clicks the field as before. `abx/abx/page.py` `Tab.first_part`, `DATE_FIELD_JS`, `_spinbuttons`;
  `abx/abx/cli.py` `cmd_type`. Fix commits `e38c3137`, `fe603298` (rf1: skip hidden parts).
- Docs: `skills/browser/SKILL.md` (date fields), `DESIGN-abx.md` (type; allowlist note), `TELLS.md` B13,
  `DECISIONS.md`. No new CDP method. `DOM.describeNode` has been allowlisted since #9.
- Tests first: `1cdfdd9a` (`abx/tests/test_type.py`, plus `t_abx.py` checks 190 and 191 on
  `stealth-check/www/dates.html`). rf1 adds two unit cases before its fix (`880e3fe8`, `b18d4c88`): a field whose
  Month part is hidden, and a field with no part. Every test change since `1cdfdd9a` adds lines only
  (`rf1-coder/tests-diff.txt`: 43 added, 0 removed).

## Fix waves
- **rf1 (r1 verifier V1, blocking).** With `::-webkit-datetime-edit-month-field{display:none}`, the r1 fix pressed the
  hidden Month part and refused `not clickable (hidden)` 3 of 3 times, where main set `2029-01-16` from `16/2029`.
  Reproduced before the fix (`rf1-coder/repro-before/edge.txt`). After: 3 of 3 `2029-01-16`
  (`rf1-coder/edge/branch/edge.txt`). Main got 2 of 3 in the same session (`rf1-coder/main-vs-branch.txt`).

## Proof (Done-when)
| Done-when | evidence |
|---|---|
| `abx type <date field ref> "01/15/2028" --clear` leaves the right value across at least 5 runs | `rf1-coder/integration.txt`: check 190 PASS, 5 of 5 dates; also `r1-coder/integration.txt`, `integration-run2.txt`, `r1-verifier/integration.txt` |
| Typing into the Month part still sets the full date | same files: check 191 PASS, with and without `--clear` |
| On main the same check fails | `r1-coder/main-vs-branch.txt` (main 2 of 5 wrong, each `ok`), `r1-verifier/main-vs-branch.txt` (main 4 of 5 wrong) |
| No case where main does better (rf1) | `rf1-coder/main-vs-branch.txt`: 12 edge cases, 3 loads each; the branch is right as often as main or more on every case |
| Unit: the press lands in the first shown part | `rf1-coder/red.txt` (hidden-part case fails before the fix), `rf1-coder/unit.txt`, `rf1-coder/mutants.txt` |

## Unproven or not exercised
- Focus checks were not exercised because the screen was locked at every integration run
  (`rf1-coder/screen-state.txt`, `com.apple.loginwindow`). The diff touches no launch or focus code.
- Untested: a non-en-US Chrome (other part order).
- `type=month` and `datetime-local`: no text tried reaches the later parts, on main or the branch (r1 verifier V3,
  pre-existing; proposed as a follow-up issue).

## Decisions made without you
- Click the first shown part, not the issue's fallback (refuse the field's ref): `DECISIONS.md`, #283 entry.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-283-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py (launch restore, no steal, new-tab restore)"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: 1cdfdd9a adds test_type.py's fake date and time field (parts with their own boxes, Chrome 158's describeNode shape) and two t_abx.py checks; at main's code the 4 new unit cases fail on the press position (outside the first part), the rest pass: 4 failed, 718 passed | pass | `r1-coder/red.txt` |
| full unit suite with the fix (content of e38c3137; cd abx && uv run pytest -q): 722 passed, exit 0 | pass | `r1-coder/unit.txt` |
| tests-untouched diff: git diff 1cdfdd9a -- abx/tests stealth-check/t_abx.py at e38c3137 is empty (the tests commit only adds lines: 73 in test_type.py, 37 in t_abx.py) | pass | `r1-coder/tests-diff.txt` |
| issue proof, integration t_abx.py at e38c3137 run 1: check 190 `type <Date "Tee date" ref> MM/DD/YYYY --clear` 5 of 5 dates set (2028-01-15 .. 2032-05-19), each `ok`; check 191 the Month part ref sets 2029-06-20 (--clear) and 2030-07-21 (no --clear) | pass | `r1-coder/integration.txt` |
| integration t_abx.py at e38c3137, run 1, all checks: 190 PASS, 5 not exercised (focus checks, screen locked), 1 FAIL = #164 V1 'a focusable icon ...' with open issue #209's signature (its key list starts with the previous command's keyup ('u','e','latefield') caught by keys_in's 300 ms lead pad; latefield2='late', every key of this command in latefield2). Run 2 (integration-run2.txt): 191 PASS, 0 FAIL, 5 not exercised (focus checks), exit 0, checks 190/191 PASS again; flakes.txt | pass | `r1-coder/flakes.txt` |
| main vs branch, same reproduction (throwaway Chrome :9346, dates.html, type <Date ref> MM/DD/YYYY --clear, 5 fresh loads): main ce0d3197 sets 162029-01-02 and 192032-01-02 for 02/16/2029 and 05/19/2032 and prints ok (2 of 5 wrong); branch sets all 5 dates. Branch better on 2 runs, equal on 3, worse on none | pass | `r1-coder/main-vs-branch.txt` |
| time field on the branch (not in the issue's proof): type <InputTime "Tee time" ref> "hh:mm AM|PM" --clear sets 21:30, 11:45, 15:20, 22:10, 06:55 in 5 of 5 runs | pass | `r1-coder/branch-repro-time.txt` |
| the unit test pins the behaviour: mutants (first_part picks the last spinbutton; the shadow-root walk skipped) each fail all 4 new cases; file restored | pass | `r1-coder/mutants.txt` |
| focus/frontmost checks of t_abx.py (launch restore, no steal, new-tab restore) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before every Chrome run; integration.txt NOT-EXERCISED lines. The diff touches no launch or focus code. |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-283-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py (launch restore, no steal, new-tab restore)"], "blocking": 1, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch (cd abx && uv run pytest -q): 722 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py on b86aa140: 191 PASS, 0 FAIL, 5 not exercised (focus, screen locked), exit 0; checks 190/191 (#283) PASS | pass | `r1-verifier/integration.txt` |
| tests-untouched: git diff 1cdfdd9a HEAD -- abx/tests stealth-check/t_abx.py is empty; the tests commit adds lines only (73 + 37, 0 removed), so no ruling is needed | pass | `r1-verifier/tests-untouched.txt` |
| issue proof: type <Date "Tee date" ref from snapshot --all> MM/DD/YYYY --clear on dates.html, 5 fresh loads, sets 5/5 dates (t_abx check 190; verifier rerun of repro.py); Month part ref with and without --clear sets the full date (check 191) | pass | `r1-verifier/branch-repro.txt` |
| main vs branch, issue reproduction (same repro.py, 5 loads each): main 1/5 right, 4 wrong dates each printed ok (152028-01-02 ...); branch 5/5. Edge pages: branch right in 24 of 24 date/time runs where main was right in 8 of 24; probe rows on a date/time page show no detection flag on either side (6 loads each) | pass | `r1-verifier/main-vs-branch.txt` |
| focus/frontmost checks of t_abx.py (launch restore, no steal, new-tab restore) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); integration.txt NOT-EXERCISED lines. The diff touches no launch or focus code. |

Findings:
- **V1** (blocking) first_part returns the first role=spinbutton in the shadow tree even when the page hides it. With the month part hidden by CSS (::-webkit-datetime-edit-month-field{display:none}), `type <Date ref> "16/2029" --clear` on the branch fails 3/3 with `not clickable (hidden)` and types nothing; main clicks the box and sets 2029-01-16 3/3. This was the coder's unreproduced C2 nit; it is now reproduced with both runs saved. The page is synthetic (a site hiding the first part is rare), but the rule is mechanical. — edge/branch/edge.txt and edge/main/edge.txt (Nomonth date rows); page edge/www/edge.html (.nomonth); summary main-vs-branch.txt

### rf1-coder — coder (rf1 fix wave after r1 verifier) round 2

gate: `{"gate": "pass", "stage": "issue-283-code", "round": 2, "role": "coder (rf1 fix wave after r1 verifier)", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py (launch restore, no steal, new-tab restore)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at b18d4c88 (cd abx && uv run pytest -q): 724 passed, exit 0. Before the fix the new hidden-first-part case fails with `not clickable (hidden)`, the same refusal V1 saw in Chrome (red.txt: 1 failed, 31 passed in test_type.py); three first_part mutants are caught 5 of 5 runs each (mutants.txt) | pass | `rf1-coder/unit.txt` |
| integration t_abx.py at fe603298 (b18d4c88 only adds unit-test lines): 191 PASS, 0 FAIL, 5 not exercised (focus checks, screen locked), exit 0 | pass | `rf1-coder/integration.txt` |
| tests-untouched: git diff 1cdfdd9a HEAD -- abx/tests stealth-check/t_abx.py adds 43 lines to test_type.py and removes or changes none, so no ruling is needed | pass | `rf1-coder/tests-diff.txt` |
| issue proof: t_abx.py check 190 `type <Date "Tee date" ref> MM/DD/YYYY --clear` on dates.html sets 5 of 5 dates (2028-01-15 .. 2032-05-19), each `ok`; check 191 the Month part ref sets 2029-06-20 (--clear) and 2030-07-21 | pass | `rf1-coder/integration.txt` |
| main vs branch on the r1 verifier's 12 edge cases, 3 fresh loads each, same session: Nomonth date (V1) main 2/3 right, branch 3/3 (before this fix the branch refused 3/3, repro-before/edge.txt); the branch is right as often as main or more on every case; probe rows on edgeprobe.html show no detection flag on either side (6 loads each, edge/*/probe-summary.txt) | pass | `rf1-coder/main-vs-branch.txt` |
| focus/frontmost checks of t_abx.py (launch restore, no steal, new-tab restore) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before every Chrome run; integration.txt NOT-EXERCISED lines. The diff touches no launch or focus code. |
