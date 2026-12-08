# #283 report: `type` on a date or time field's ref starts at the field's first shown part

## What changed
- `type` on an `<input type=date|time|month|week|datetime-local>` presses inside the field's first shown part (Month
  in an en-US date field, Hours in a time field), not at a random point 20-80% across the whole box. Chrome sends
  typed keys to the part a click lands on, so on main a click on Day or Year started the date there (`02/16/2029` set
  `162029-01-02`) and abx printed `ok`. The part is the first `role=spinbutton` element in the input's user-agent
  shadow tree, read with `DOM.describeNode` (depth -1, pierce), that `STYLE_JS` does not call hidden. With none shown,
  `type` clicks the field as before. Code: `abx/abx/page.py` (`Tab.first_part`, `DATE_FIELD_JS`, `_spinbuttons`),
  `abx/abx/cli.py` (`cmd_type`, 3 lines). Fix commits `e38c3137`, `fe603298` (rf1: skip hidden parts).
- `skills/browser/SKILL.md` (Date fields): `type` starts at the first part. When the page lays the field's own calendar
  button over it, `type` says `not clickable (covered by button "Show … picker …")` and `click` refuses the button as
  `(hidden)`. The bullet gives a keyboard route instead: Tab into the first part, ArrowUp/ArrowDown per part, check
  with `snapshot --all` (`229735a8`, review finding R1).
- Docs: `DESIGN-abx.md` (type; allowlist note), `TELLS.md` B13, `DECISIONS.md`. No new CDP method. `DOM.describeNode`
  has been allowlisted since #9.
- Tests first: `1cdfdd9a` (`abx/tests/test_type.py`, plus `t_abx.py` checks 190 and 191 on
  `stealth-check/www/dates.html`). rf1 added two unit cases before its fix (`880e3fe8`, `b18d4c88`).

## Rounds
- **r1 verifier V1 (blocking), fixed in rf1.** With `::-webkit-datetime-edit-month-field{display:none}`, the r1 fix
  pressed the hidden Month part and refused `not clickable (hidden)`, where main set `2029-01-16`. After rf1 the
  branch sets it 3 of 3 (`rf1-coder/edge/branch/edge.txt`). r2 verifier confirmed (`r2-verifier/main-vs-branch.txt`).
- **r1 review R1 (should-fix), fixed in rvf1.** A date field covered by its own stretched calendar button now gets a
  refusal instead of a silent `ok`, and SKILL.md says what to do. The recipe set the wanted date 6 of 6 on two local
  pages, one written by the verifier (`rvf1-verifier/recheck.txt`).
- **r2 review: pass**, three nits, deferred to #313.

## Proof (Done-when)
| Done-when | result | evidence |
|---|---|---|
| `abx type <date field ref> "01/15/2028" --clear` sets the right value across at least 5 runs | pass | `r2-verifier/integration.txt` line 151: check PASS, 5 of 5 dates; SUMMARY 191 PASS, 0 FAIL |
| Typing into the Month part still sets the full date | pass | `r2-verifier/integration.txt` line 152: PASS with and without `--clear` |
| On main the same check fails | pass | `r2-verifier/main-vs-branch.txt`: main 3/5 right (each wrong run `ok`), branch 5/5 |
| Main does no better than the branch on any case | pass | `r2-verifier/main-vs-branch.txt`: 15 edge cases x 3 loads, none where main wins |
| Unit suite after `git merge origin/main` (already up to date at `ce0d3197`), macOS | pass | `rebased-tests.txt`: 724 passed, exit 0 |
| Test lines changed after the tests commit are ruled | pass | `gk-tests-untouched.txt`: net 43 added, 0 removed; `b18d4c88` changed 2 lines `880e3fe8` added, ruled accepted in `DECISIONS.md` by the r2 verifier |

`abx/` and `stealth-check/` are unchanged since `8044f652`, where `r2-verifier/integration.txt` ran
(`rvf1-verifier/fix-wave-diff.txt`). Gates for every round: `gates.txt`.

## Unproven or not exercised
- Focus checks (launch restore, no steal, new-tab restore) were not exercised. The screen was locked at every
  integration run (`r2-verifier/screen-state-integration.txt`, `com.apple.loginwindow`). The diff touches no launch or
  focus code.
- The rvf1 docs-only wave ran no new `t_abx.py` or main-vs-branch run. No browser code changed in it.
- Untested: a non-en-US Chrome (other part order).

## Deferred
- #313 (Follow-up to #283): RV1 (the covered-field recipe assumes a text field before the date), R2-1 (the SKILL
  sentence overpromises for month and datetime-local), r1 R2/V2, R3, R4 (readability).
- #311: `type` on month and datetime-local never reaches the later parts and prints ok. Pre-existing on main.
- #312: `type` prints ok on a date field whose every part the page hides. Pre-existing on main.

## Decisions made without you
- Click the first shown part rather than the issue's fallback (refuse the field's ref): `DECISIONS.md`, #283 entry.
- On a covered date field, give a keyboard recipe rather than "click the calendar button", which abx refuses as
  hidden (rvf1 coder; measured in `rvf1-verifier/recheck.txt`).
- Merged with the nits above open, recorded in `DECISIONS.md` ("#283 merged with open nits deferred to #313").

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

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-283-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py (launch restore, no steal, new-tab restore)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 8044f652 (cd abx && uv run pytest -q): 724 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at 8044f652: 191 PASS, 0 FAIL, 5 not exercised (focus, screen locked), exit 0; #283 checks (lines 151-152) PASS | pass | `r2-verifier/integration.txt` |
| tests-untouched: git diff 1cdfdd9a HEAD on abx/tests + t_abx.py is 43 added, 0 removed; no merge commits. Per commit, b18d4c88 changes 2 lines 880e3fe8 added after the tests commit: ruled accepted in DECISIONS.md (r2 verifier ruling) with a mutant run showing the test got stricter (box-click mutant caught 15/20 before, 20/20 after) | pass | `r2-verifier/tests-untouched.txt` |
| issue proof: t_abx check `type <Date "Tee date" ref> MM/DD/YYYY --clear` sets 5/5 dates on fresh loads; Month part ref sets the full date with and without --clear; repro.py rerun on the branch 5/5 | pass | `r2-verifier/integration.txt` |
| main vs branch, same reproductions back to back: issue repro main 3/5 right (2 wrong, each ok) vs branch 5/5; 15 edge cases x 3 loads (12 from r1 + 3 new for the fix wave's skip-hidden rule): branch right as often as main or more in every case, including V1's Nomonth (main 1/3, branch 3/3) and visibility:hidden Month (main 1/3, branch 3/3); probe rows show no detection flag on either side (6 loads each) | pass | `r2-verifier/main-vs-branch.txt` |
| focus/frontmost checks of t_abx.py (launch restore, no steal, new-tab restore) | not-exercised | screen-state-integration.txt: frontmost com.apple.loginwindow (screen locked); integration.txt NOT-EXERCISED lines 4, 203, 208-210. The fix wave touches no launch or focus code. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-283-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py (launch restore, no steal, new-tab restore)"], "blocking": 0, "should_fix": 1, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at f57081f1 (cd abx && uv run pytest -q): 724 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched: git diff 1cdfdd9a HEAD on abx/tests + t_abx.py adds 43 lines, removes or changes none; no merge commits; per commit, b18d4c88 changes 2 lines 880e3fe8 added after the tests commit, ruled accepted in DECISIONS.md by the r2 verifier | pass | `r1-review/tests-untouched.txt` |
| issue proof (opened the raw file): t_abx.py check 190 sets 5/5 dates from the Date ref with --clear, each ok; check 191 the Month part ref sets the full date with and without --clear; 191 PASS 0 FAIL at 8044f652, and HEAD differs from 8044f652 outside evidence only in DECISIONS.md (code-since-verified.txt) | pass | `r1-review/../r2-verifier/integration.txt` |
| main vs branch (opened the raw file): issue repro main 3/5 right with each wrong run printing ok, branch 5/5; 15 edge cases x 3 loads, no case where main is right more often than the branch | pass | `r1-review/../r2-verifier/main-vs-branch.txt` |
| focus/frontmost checks of t_abx.py (launch restore, no steal, new-tab restore) | not-exercised | reviewer ran no integration run; every integration run on this branch had the screen locked (../r2-verifier/screen-state-integration.txt: com.apple.loginwindow). The diff touches no launch or focus code. |

Findings:
- **R1** (should-fix) This PR changes what `type` says on a date field whose page stretches the calendar button over the whole box (a common recipe: ::-webkit-calendar-picker-indicator absolutely positioned at 100% x 100%, opacity 0). Main pressed the box, typed nothing and printed `ok`. The branch now refuses `not clickable (covered by button "Show date picker Show date picker")` with no close ref. That refusal is the honest outcome, but the only SKILL text for a `covered by` error (SKILL.md:52-56) says it is usually a popup or banner to close, so an agent following the skill looks for something to close and never reaches the date. The date-field bullet does not mention this case. — ../r2-verifier/edge/branch/edge.txt:62-64 (`abx type e2 02/16/2029 --clear` -> exit 1, `error: not clickable (covered by button "Show date picker Show date picker")`); main on the same page: ../r1-verifier/main-vs-branch.txt:12 (`ok`, value unchanged); page ../r1-verifier/edge/www/edge.html:5-7,12

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-283-review-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) with the SKILL.md edit: 724 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| tests-untouched: this wave changes no file under abx/tests or stealth-check/t_abx.py; the branch's test diff from 1cdfdd9a stays 43 added, 0 removed (test_type.py) | pass | `rvf1-coder/tests-untouched.txt` |
| integration t_abx.py | not-exercised | docs-only wave: abx/ and stealth-check/ are byte-identical to 8044f652, where r2-verifier ran t_abx.py 191 PASS 0 FAIL (code-since-integration.txt; ../r2-verifier/integration.txt) |

### rvf1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-283-review-fix-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration t_abx.py", "main-vs-branch regression run", "native calendar popup / focus checks"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1 fixed: the new SKILL.md Date fields text, followed literally (type -> covered-by error, click the button -> (hidden), click the text field before, press Tab, ArrowUp/ArrowDown per part with Tab between, snapshot --all), sets the wanted date 6/6: 3/3 on an independent page (www/trip.html, 2028-03-10 -> 2029-05-12) and 3/3 on the coder's stretch.html (2027-01-02 -> 2030-12-07, Month wraps 1 -> 12); the error text and the (hidden) refusal match what the text tells the agent to expect in 6/6; the text field before is unchanged 6/6 | pass | `rvf1-verifier/recheck.txt` |
| unit suite at 4c553f91 (cd abx && uv run pytest -q): 724 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| fix wave scope: 50f8fb70..HEAD changes skills/browser/SKILL.md (+7 -2) and rvf1-coder evidence only; abx/ and stealth-check/ are byte-identical to 8044f652, where r2-verifier ran t_abx.py | pass | `rvf1-verifier/fix-wave-diff.txt` |
| tests-untouched: 1cdfdd9a..HEAD is 43 added, 0 removed or changed lines (abx/tests/test_type.py); this wave touches no test file | pass | `rvf1-verifier/tests-untouched.txt` |
| integration t_abx.py | not-exercised | docs-only wave, browser behaviour unchanged: abx/ and stealth-check/ have no diff since 8044f652 (fix-wave-diff.txt), where ../r2-verifier/integration.txt is the run |
| main-vs-branch regression run | not-exercised | docs-only wave: no code changed since ../r2-verifier/main-vs-branch.txt and ../r2-verifier/edge/ (fix-wave-diff.txt) |
| native calendar popup / focus checks | not-exercised | screen locked (screen-state.txt: com.apple.loginwindow); the recipe uses keys only, so it does not depend on the popup |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "issue-283-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD e244d33f (cd abx && uv run pytest -q): 724 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests-untouched: no merge commits since 1cdfdd9a; net diff 43 added, 0 removed (test_type.py); per commit, b18d4c88 changes 2 lines that 880e3fe8 added after the tests commit, ruled accepted in DECISIONS.md by the r2 verifier; the review fix wave (50f8fb70..HEAD) touches skills/browser/SKILL.md only outside evidence | pass | `r2-review/tests-untouched.txt` |
| issue proof (opened the raw file): t_abx.py check 190 sets 5/5 dates from the Date ref with --clear, each ok; check 191 the Month part ref sets the full date with and without --clear; SUMMARY 191 PASS 0 FAIL at 8044f652, and abx/ and stealth-check/ are unchanged since then (tests-untouched.txt, last block) | pass | `r2-review/../r2-verifier/integration.txt` |
| main vs branch (opened the raw file): issue repro main 3/5 right with each wrong run ok, branch 5/5; 15 edge cases x 3 loads, no case where main is right more often than the branch | pass | `r2-review/../r2-verifier/main-vs-branch.txt` |
| focus/frontmost checks of t_abx.py | not-exercised | reviewer ran no integration run; every integration run on this branch had the screen locked (../r2-verifier/screen-state-integration.txt: com.apple.loginwindow). The diff touches no launch or focus code. |
