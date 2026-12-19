# #363 Settings journey: switches, a Save button and a "Saved" message that goes away after 3 s

Written by the round 1 coder at `731b4e3b` and updated by the fix-wave coder after the merge with `origin/main`
(`62d3fe72`). Later rounds update it.

## What changed

The integration run now drives a settings change on a local page, and SKILL.md tells an agent when to check the
confirmation.

- `stealth-check/www/settings.html` holds three switches: a checkbox input with `role=switch` ("Email me weekly"),
  a button with `role=switch` and `aria-checked` ("Product news"), and a styled `<div role=switch>` ("Security
  alerts") whose knob is a child `<span>`. Save waits 400 ms, writes the saved settings to `#saved`
  (`Stored settings: weekly=on news=off alerts=off`) and shows "Saved" in a `role=status` element for 3 s.
- `stealth-check/t_abx.py` gets `check_settings` with two checks (235 and 236). It runs after the range checks and
  before the probe-wide checks, so those cover the settings pages too. Each of the 9 journey runs loads the page
  afresh, so a "Saved" from an earlier run cannot answer its wait.
- `skills/browser/SKILL.md` gets a page pattern: confirm a save with `abx wait --text "Saved"` as the next command
  after the click on Save, because a page may remove the message a few seconds later.
- `DECISIONS.md` records why the div switch draws its knob with a child element.
- No file under `abx/` changes (`rf1-coder/abx-vs-main.txt`).
- The merge with `origin/main` keeps main's two pacing checks (#44) at 233 and 234, so the settings checks report
  235 and 236. Before the renumbering, `test_it_check_ids.py` failed with `assert {233: 2, 234: 2} == {}`
  (`rf1-coder/red-check-ids.txt`); after it, the test passes (`rf1-coder/green-check-ids.txt`).

## Proof

- **Red.** The tests commit (`25ff6544`) adds 42 lines to `t_abx.py` and removes none. Run alone with no fixture in
  the tree, both checks fail (`r1-coder/red.txt`).
- **Green.** With the fixture, both checks pass, run alone (`r1-coder/green-check.txt`) and in the full run
  (`r1-coder/integration.txt` lines 175-176). For each switch on 3 of 3 fresh loads, the snapshot marks it
  `(checked)` after the click, `wait --text "Saved"` prints `ok` in 0.11-0.13 s, and `text` shows the change in
  `#saved`. With no click on Save, `wait --text "Saved" --timeout 3` exits 1 with `error: timeout`.
- **The check catches a missed message.** With the message shown for 300 ms, the journey check fails: 9 of 9 waits
  time out after 15 s while `#saved` shows the change (`r1-coder/mutation.txt`, `r1-coder/mutation-300ms.diff`).
- **The message goes away.** On the committed fixture, `text` last shows "Saved" 1.66-2.85 s after the click on Save
  returns and no longer shows it at 2.23-3.44 s, 9 of 9 runs (`r1-verifier/proof-branch.txt`).
  `r1-coder/fixture-timing.txt` ran on the `::after` draft of the fixture.
- **Why the wait takes about 0.1 s.** The click on Save takes 2.17-2.35 s, so "Saved" is already on the page when it
  returns, and `wait --text "Saved"` finds it on its first read (`r1-verifier/proof-branch.txt`).
- **Full integration run** at `62d3fe72`, after the merge with `origin/main`: 234 PASS, 0 FAIL, 11 not exercised,
  exit 0. The settings checks pass (lines 176-177), and the probe-wide checks B5, A11 and B3 read all 10 settings
  loads (`rf1-coder/integration.txt`).
- **Main and the branch.** With main's abx on the branch fixture, the same reproduction gives the same results
  (`r1-verifier/main-vs-branch.txt`).
- Unit suite at `62d3fe72`: 919 passed (`rf1-coder/rebased-tests.txt`). The branch's own commits change no test line
  after the tests commit. The merge's conflict resolution changes two: the settings checks' `ALL_CHECKS[233]` and
  `[234]` become `[235]` and `[236]` (`rf1-coder/tests-untouched.txt`), for the next verifier to rule.

## Found along the way

A div switch whose knob is drawn with `::after` hits an open bug (#124). On that draft of the fixture, `abx click`
on the switch exited 1 with `error: CDPError: TypeError: Cannot read properties of undefined (reading
'toLowerCase')` in 2 of 6 fresh loads, when the random click point fell on the knob
(`r1-coder/after-knob/after-knob.txt`). Main runs the same abx code. A fix changes the click guard, so it stays in
its own issue; `DECISIONS.md` says how to put the `::after` knob back once it lands.

## Decisions made without you

- The div switch draws its knob with a child `<span>`, as above.
- "3 of 3 fresh loads, once per switch kind" runs as 3 fresh loads per switch, 9 in all.

## Unproven or not exercised

- `wait --gone` after the message goes away: skipped, because `wait --gone` (#348) is still open.
- The 11 focus, frontmost and prerender checks of the integration run: the screen was locked
  (`rf1-coder/screen-state.txt`). The diff touches no launch, focus or prerender code.

## Gates

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["issue proof, wait --gone returns after the message is removed", "main-vs-branch regression run", "focus checks (launch frontmost restore, focus steal, 7 new-tab focus restores, the abx tabs frontmost check) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite: 915 passed, at tests commit 25ff6544 with the fixture and docs of 731b4e3b uncommitted on top; abx/ has no diff against origin/main | pass | `r1-coder/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at 731b4e3b, screen locked: 232 PASS, 0 FAIL, 11 not exercised, exit 0 | pass | `r1-coder/integration.txt` |
| issue proof, journey (check 233): for each switch (checkbox input, button, div, each role=switch) on 3 of 3 fresh loads, click it, snapshot marks it (checked), click Save, wait --text "Saved" prints ok in 0.12-0.13 s, and text shows the change in #saved | pass | `r1-coder/integration.txt` |
| issue proof, no Save (check 234): after a click on a switch and none on Save, wait --text "Saved" --timeout 3 exits 1 with `error: timeout` | pass | `r1-coder/integration.txt` |
| issue proof, probe-wide gates: A1, B1, C1, B2, B5, C7/C11, C2, C10, A4, A11 and B3 pass with all 10 settings.html loads among the pages they read | pass | `r1-coder/integration.txt` |
| issue proof, SKILL.md: a page pattern tells the agent to confirm a save by its message with `abx wait --text "Saved"` as the next command after the click on Save | pass | `r1-coder/code-and-docs-diff.txt` |
| issue proof, wait --gone returns after the message is removed | not-exercised | wait --gone (#348) is still open (gh issue view 348: OPEN), and the issue says to skip this part until it lands |
| tests-untouched: `git diff 25ff6544 -- abx/tests stealth-check/t_abx.py` is empty; the tests commit removes or changes 0 test lines; no merge commits | pass | `r1-coder/tests-untouched.txt` |
| main-vs-branch regression run | not-exercised | the branch changes no file under abx/ (abx-vs-main.txt: 0 diff lines), so main and the branch run the same abx; the branch's full integration run runs every check main has, and the 2 new checks need the new fixture |
| focus checks (launch frontmost restore, focus steal, 7 new-tab focus restores, the abx tabs frontmost check) and the #233 prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 11 NOT-EXERCISED. The diff touches no launch, focus or prerender code |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["issue proof, wait --gone returns after the message is removed", "focus checks (launch frontmost restore, focus steal, 7 new-tab focus restores, the abx tabs frontmost check) and the #233 prerender check"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD bf98e47c: 915 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at HEAD bf98e47c, lane A2 (CDP 9350, web 8871), screen locked: 232 PASS, 0 FAIL, 11 not exercised, exit 0; checks 233 and 234 pass (lines 176-177) | pass | `r1-verifier/integration.txt` |
| issue proof, journey, own reproduction (proof.py journey, CDP 9351, web 8881): for each switch kind on 3 of 3 fresh loads, click it, snapshot shows it unmarked before and (checked) after, click Save, wait --text "Saved" prints ok in 0.11-0.15 s, text shows `Stored settings:` with only that switch on, and "Saved" is gone from text 2.23-3.44 s after the click on Save returns: 9 of 9 | pass | `r1-verifier/proof-branch.txt` |
| issue proof, no Save, own reproduction (proof.py nosave): after a click on each switch kind and none on Save, wait --text "Saved" --timeout 3 exits 1 with `error: timeout` in 3.26-3.29 s and #saved is unchanged: 3 of 3 | pass | `r1-verifier/proof-branch.txt` |
| issue proof, probe-wide gates: A1, B1, C1, B2, B5, C7/C11, C2, C10, A4, A11, B3 pass in the full run; B5, A11 and B3 list all 10 settings.html loads | pass | `r1-verifier/integration.txt` |
| issue proof, SKILL.md: the new page pattern says to confirm a save by its message with `abx wait --text "Saved"` as the next command after the click on Save | pass | `r1-verifier/skill-md-diff.txt` |
| issue proof, wait --gone returns after the message is removed | not-exercised | wait --gone (#348) is still open (gh issue view 348: OPEN); the issue says to skip this part until it lands |
| tests-untouched: the tests commit 25ff6544 adds 42 lines to t_abx.py and removes 0; no test line touched after it; no merge commits; the branch changes nothing under abx/ (three-dot diff) | pass | `r1-verifier/tests-untouched.txt` |
| main-vs-branch: the same reproduction (proof.py all_) with main's abx at origin/main 7b34b0c6 against the branch fixture: main 9/9, 3/3, 15/15; branch 9/9, 3/3, 15/15; main does better on nothing | pass | `r1-verifier/main-vs-branch.txt` |
| focus checks (launch frontmost restore, focus steal, 7 new-tab focus restores, the abx tabs frontmost check) and the #233 prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 11 NOT-EXERCISED. The diff touches no launch, focus or prerender code |

Findings:
- **V363-1** (should-fix) origin/main moved after the branch was cut: #44 (7b34b0c6) appended two pacing checks to ALL_CHECKS at the same place and reports them as ALL_CHECKS[233] and [234], and added abx/tests/test_it_check_ids.py, which fails when two call sites report one check. The PR is CONFLICTING (ALL_CHECKS list in t_abx.py, and DECISIONS.md). A merge that keeps both sides' list entries without renumbering leaves 233 and 234 each reported twice, and the unit test fails with `assert {233: 2, 234: 2} == {}`. The merge rule's unit gate (rebased-tests.txt) would fail, and the settings results would print under the pacing check names. — trial-merge.txt, trial-merge-check-ids.txt

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["issue proof, wait --gone returns after the message is removed", "tests-untouched: the branch's own commits after tests commit 25ff6544 change no test line; the merge 62d3fe72 resolves t_abx.py by keeping both ALL_CHECKS pairs (main's first) and changes two test lines, check_settings ALL_CHECKS[233] -> [235] and [234] -> [236]", "main-vs-branch regression run", "focus checks (launch frontmost restore, focus steal, 7 new-tab focus restores, the abx tabs frontmost check) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at merge commit 62d3fe72 (origin/main 7b34b0c6 merged into 788857b9): 919 passed, exit 0 | pass | `rf1-coder/rebased-tests.txt` |
| integration t_abx.py at 62d3fe72, lane A2 (CDP 9350, web 8871), screen locked: 234 PASS, 0 FAIL, 11 not exercised, exit 0; main's pacing checks pass (lines 137-138) | pass | `rf1-coder/integration.txt` |
| issue proof, journey (check 235, line 176): for each switch (checkbox input, button, div, each role=switch) on 3 of 3 fresh loads, click it, snapshot marks it (checked), click Save, wait --text "Saved" prints ok in 0.12-0.14 s, and text shows the change in #saved | pass | `rf1-coder/integration.txt` |
| issue proof, no Save (check 236, line 177): after a click on a switch and none on Save, wait --text "Saved" --timeout 3 exits 1 with `error: timeout` | pass | `rf1-coder/integration.txt` |
| issue proof, probe-wide gates: B5, A11 and B3 pass and each reads all 10 settings.html loads (lines 209, 215, 216) | pass | `rf1-coder/integration.txt` |
| issue proof, wait --gone returns after the message is removed | not-exercised | wait --gone (#348) is still open (gh issue view 348: OPEN); the issue says to skip this part until it lands |
| tests-untouched: the branch's own commits after tests commit 25ff6544 change no test line; the merge 62d3fe72 resolves t_abx.py by keeping both ALL_CHECKS pairs (main's first) and changes two test lines, check_settings ALL_CHECKS[233] -> [235] and [234] -> [236] | not-exercised | the two changed lines in the merge's conflict resolution (tests-untouched.txt) await this round's verifier's ruling in DECISIONS.md; a coder does not rule its own test change |
| main-vs-branch regression run | not-exercised | not rerun this wave: abx-vs-main.txt shows no file under abx/ differs from origin/main 7b34b0c6, the abx that r1-verifier/main-vs-branch.txt already ran against the branch fixture with the same results |
| focus checks (launch frontmost restore, focus steal, 7 new-tab focus restores, the abx tabs frontmost check) and the #233 prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 11 NOT-EXERCISED. The diff touches no launch, focus or prerender code |
