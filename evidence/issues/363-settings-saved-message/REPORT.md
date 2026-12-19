# #363 Settings journey: switches, a Save button and a "Saved" message that goes away after 3 s

Written by the round 1 coder at `731b4e3b`. Later rounds update it.

## What changed

The integration run now drives a settings change on a local page, and SKILL.md tells an agent when to check the
confirmation.

- `stealth-check/www/settings.html` holds three switches: a checkbox input with `role=switch` ("Email me weekly"),
  a button with `role=switch` and `aria-checked` ("Product news"), and a styled `<div role=switch>` ("Security
  alerts") whose knob is a child `<span>`. Save waits 400 ms, writes the saved settings to `#saved`
  (`Stored settings: weekly=on news=off alerts=off`) and shows "Saved" in a `role=status` element for 3 s.
- `stealth-check/t_abx.py` gets `check_settings` with two checks (233 and 234). It runs after the range checks and
  before the probe-wide checks, so those cover the settings pages too. Each of the 9 journey runs loads the page
  afresh, so a "Saved" from an earlier run cannot answer its wait.
- `skills/browser/SKILL.md` gets a page pattern: confirm a save with `abx wait --text "Saved"` as the next command
  after the click on Save, because a page may remove the message a few seconds later.
- `DECISIONS.md` records why the div switch draws its knob with a child element.
- No file under `abx/` changes (`r1-coder/abx-vs-main.txt`).

## Proof

- **Red.** The tests commit (`25ff6544`) adds 42 lines to `t_abx.py` and removes none. Run alone with no fixture in
  the tree, both checks fail (`r1-coder/red.txt`).
- **Green.** With the fixture, both checks pass, run alone (`r1-coder/green-check.txt`) and in the full run
  (`r1-coder/integration.txt` lines 175-176). For each switch on 3 of 3 fresh loads, the snapshot marks it
  `(checked)` after the click, `wait --text "Saved"` prints `ok` in 0.11-0.13 s, and `text` shows the change in
  `#saved`. With no click on Save, `wait --text "Saved" --timeout 3` exits 1 with `error: timeout`.
- **The check catches a missed message.** With the message shown for 300 ms, check 233 fails: 9 of 9 waits time out
  after 15 s while `#saved` shows the change (`r1-coder/mutation.txt`, `r1-coder/mutation-300ms.diff`).
- **The message goes away.** In a timing run, `text` still shows "Saved" 2.24 s after the click on Save returns and
  no longer shows it at 2.94 s (`r1-coder/fixture-timing.txt`).
- **Full integration run** at `731b4e3b`: 232 PASS, 0 FAIL, 11 not exercised, exit 0. The probe-wide checks read all
  10 settings loads (`r1-coder/integration.txt`).
- Unit suite: 915 passed (`r1-coder/unit.txt`). No test line changed after the tests commit
  (`r1-coder/tests-untouched.txt`).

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
  (`r1-coder/screen-state.txt`). The diff touches no launch, focus or prerender code.
- No main-vs-branch run: main and the branch run the same abx code, and the new checks need the new fixture.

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
