# #283 report: `type` on a date or time field's ref starts at the field's first part

## What changed
- `type` on an `<input type=date|time|month|week|datetime-local>` presses inside the field's first part (Month in an
  en-US date field, Hours in a time field), not at a random point 20-80% across the whole box. Chrome sends typed keys
  to the part a click lands on, so on main a click on Day or Year started the date there (`02/16/2029` set
  `162029-01-02`) and abx printed `ok`. The first part is the first `role=spinbutton` element in the input's
  user-agent shadow tree, read with `DOM.describeNode` (depth -1, pierce). `abx/abx/page.py` `Tab.first_part`,
  `DATE_FIELD_JS`, `_spinbuttons`; `abx/abx/cli.py` `cmd_type`. Fix commit `e38c3137`.
- Docs: `skills/browser/SKILL.md` (date fields), `DESIGN-abx.md` (type; allowlist note), `TELLS.md` B13,
  `DECISIONS.md`. No new CDP method. `DOM.describeNode` has been allowlisted since #9.
- Tests first: `1cdfdd9a` (`abx/tests/test_type.py`, plus `t_abx.py` checks 190 and 191 on
  `stealth-check/www/dates.html`). It adds lines only, and no test line changed after it (`r1-coder/tests-diff.txt`).

## Proof (Done-when)
| Done-when | evidence |
|---|---|
| `abx type <date field ref> "01/15/2028" --clear` leaves the right value across at least 5 runs | `r1-coder/integration.txt` and `integration-run2.txt`: check 190 PASS, 5 of 5 dates each run |
| Typing into the Month part still sets the full date | same files: check 191 PASS, with and without `--clear` |
| On main the same check fails | `r1-coder/main-vs-branch.txt`: on main 2 of 5 runs set the wrong date (`162029-01-02`, `192032-01-02`) and print `ok`. The branch sets all 5 |
| Unit: the press lands in the first part; on main it does not | `r1-coder/red.txt` (4 failed on main), `r1-coder/unit.txt` (722 passed), `r1-coder/mutants.txt` |

## Unproven or not exercised
- Focus checks were not exercised because the screen was locked at both integration runs
  (`r1-coder/screen-state.txt`, `com.apple.loginwindow`). The diff touches no launch or focus code.
- Integration run 1 had one FAIL: the #164 V1 check with open issue #209's signature (the previous command's keyup
  falls in the key window). It passed in run 2 (`r1-coder/flakes.txt`).
- Untested: a non-en-US Chrome (other part order), and a page that hides the first part with CSS (C2, inferred).
- No reviewer or verifier has looked at this yet. This is the coder's round.

## Decisions made without you
- Click the first part, not the issue's fallback (refuse the field's ref): `DECISIONS.md`, #283 entry.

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
