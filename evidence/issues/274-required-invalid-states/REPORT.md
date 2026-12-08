# #274 Snapshot marks required and invalid fields

## What changed
- `abx/abx/page.py`: `STATES` gains `"required"` and `"invalid"`, before `"focused"`. Chrome already sends both on
  the AX nodes `snapshot` reads; abx dropped them. `_extra` prints only True, `"true"` and `"mixed"`, so
  `invalid: "false"` (Chrome's default) prints nothing. Chrome sends `aria-invalid="spelling"` and `"grammar"` as
  `invalid: "true"`, so those fields print `(invalid)` too (`rf1-coder/v1-ax-raw.txt`).
- `abx/tests/CONTRACT.md`: the `format_snapshot` row lists `required, invalid` before `focused` (fix wave rf1, V2).
  It is a changed line under `abx/tests`, so the next verifier rules it in `DECISIONS.md`.
- `skills/browser/SKILL.md` and `DESIGN-abx.md` list both states. SKILL.md adds what to do when a submit prints `ok`
  with the same `url=`: look for `(invalid)` fields and empty `(required)` ones, fix them, submit again.
- Tests (commit 4f572f5c, additions only): two `test_snapshot.py` cases and t_abx check 176 on the new
  `stealth-check/www/required.html`.

## Proof it works
On `required.html` (empty required Name, required Email holding `abc`, optional Phone, unticked required box), a
click on Book prints `ok` with the same `url=`, and the page logs `Refused: name email agree`. That log shows Chrome
refused the submit, so the click did land. The next snapshot shows (`r1-coder/integration-2.txt`, check 176):

```
- textbox "Name" (required, focused) [e…]
- textbox "Email" = "abc" (required, invalid) [e…]
- textbox "Phone" [e…]
- checkbox "I agree" (invalid) [e…]
```

On main the same steps print no state on these lines apart from `(focused)` on Name (`r1-verifier/repro-main.txt`).
The unit tests are red on main for that reason (`r1-coder/red.txt`).

Chrome keeps `invalid: "false"` on an empty required text field even after it refuses the submit. It also gives a
required checkbox no `required` property (`r1-coder/ax-probe.txt`). The SKILL.md sentence therefore names both
markers.

## Unproven or not exercised
- Focus checks: the screen was locked (`r1-coder/screen-state*.txt`, `r1-verifier/screen-state.txt`,
  `rf1-coder/screen-state.txt`). The diff touches no launch or focus code.
- The `abx/tests/CONTRACT.md` line changed in fix wave rf1 awaits the next verifier's ruling in `DECISIONS.md`.
- Integration run 1 failed only the #34 wait-popup check, the known flake #149. Run 2 at the same code passed it.

## Checks
### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit 4f572f5c with main's page.py, the two new snapshot tests fail because the lines lack (required)/(invalid), 689 others pass | pass | `r1-coder/red.txt` |
| unit suite on the branch at eb8291d5 (691 passed) | pass | `r1-coder/unit.txt` |
| issue proof (unit): AX nodes with required true, invalid "true", "false" and "spelling" print (required) and (invalid) on the first two lines only; Email prints = "abc" (required, invalid, focused) | pass | `r1-coder/unit.txt` |
| integration t_abx.py at eb8291d5 (run 2): 176 PASS, 0 FAIL, 5 not exercised (screen lock only), exit 0. Run 1 (integration.txt, same code, docs then uncommitted) was 175 PASS / 1 FAIL: only the #34 wait-popup check, the known flake #149, which this diff does not touch | pass | `r1-coder/integration-2.txt` |
| issue proof (integration, check 176): on www/required.html a click on Book prints ok with url= unchanged, the page logs `Refused: name email agree`, and the next snapshot prints `- textbox "Name" (required, focused)`, `- textbox "Email" = "abc" (required, invalid)`, `- checkbox "I agree" (invalid)` and `- textbox "Phone" [` (PASS in both runs) | pass | `r1-coder/integration-2.txt` |
| issue proof (fixtures): no node in ax_fields/ax_roles/ax_dates.json has required set or invalid other than "false", and their four fixture tests pass untouched | pass | `r1-coder/fixtures-scan.txt` |
| tests-untouched: git diff 4f572f5c -- abx/tests stealth-check/t_abx.py is empty; the tests commit itself only adds lines (69 added, 0 removed) | pass | `r1-coder/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt and screen-state-2.txt show com.apple.loginwindow; integration-2.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |
| main-vs-branch regression run | not-exercised | left to the verifier. The coder ran the branch only. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore)"], "blocking": 0, "should_fix": 2, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at 3f17c22c: 691 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py on the branch at 3f17c22c: 176 PASS, 0 FAIL, 5 not exercised (screen lock only), exit 0 | pass | `r1-verifier/integration-branch.txt` |
| tests-untouched: no commits touch abx/tests or t_abx.py after tests commit 4f572f5c, no merge commits, and the whole branch diff on those paths has 0 removed lines (49 added); no ruling needed | pass | `r1-verifier/tests-untouched.txt` |
| issue proof (unit): required true / invalid "true" / invalid "false" print (required) and (invalid) on the first two lines only; order before focused | pass | `r1-verifier/proof-unit.txt` |
| issue proof (integration): after a click on Book that Chrome refuses (url unchanged, page logs `Refused: name email agree`), the snapshot prints Name (required, focused), Email = "abc" (required, invalid), I agree (invalid), Phone unmarked: t_abx check 176 PASS and the verifier's own repro on the branch (t_abx check 176 is line 113 of integration-branch.txt) | pass | `r1-verifier/repro-branch.txt` |
| issue proof (fixtures): format_snapshot of ax_dates/ax_fields/ax_roles.json is byte-identical on main ce6ca774 and the branch (78 lines each) | pass | `r1-verifier/fixtures-main-vs-branch.txt` |
| main-vs-branch regression run: same abx steps (open, snapshot, click submit, snapshot) on required.html and the hunt page; the branch output equals main's once the two new state words are removed; main never prints a marker the branch lacks (raw runs: repro-main.txt, repro-branch.txt) | pass | `r1-verifier/main-vs-branch.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt and screen-state-repro.txt show com.apple.loginwindow; integration-branch.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |

Findings:
- **V1** (should-fix) The claim that Chrome's "spelling" and "grammar" stay silent is false in real Chrome. Chrome 158 reports aria-invalid=spelling as invalid "true", so the branch prints `- textbox "Notes" = "teh" (invalid)`. The unit test's `invalid: "spelling"` node is a shape Chrome does not send, so it passes without testing real behaviour. The cost is small, because aria-invalid=spelling is rare, but DESIGN-abx.md and the PR state something the raw output contradicts. — ax-raw-hunt.txt: `textbox 'Notes' invalid='true' required=False` for <input aria-invalid=spelling> (hunt.html); repro-branch.txt: `- textbox "Notes" = "teh" (invalid) [e42]`
- **V2** (should-fix) The contract still lists the states as checked, selected, pressed, expanded, disabled, readonly, focused. The code now also prints required and invalid, so the contract no longer says what format_snapshot does. #164 fixed the same drift for readonly in a review fix wave and ruled it in DECISIONS.md. — contract-states.txt

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["main-vs-branch regression run", "focus checks (launch frontmost restore, focus steal, new-tab focus restore)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 4187786c (fix wave rf1): 691 passed | pass | `rf1-coder/unit.txt` |
| integration t_abx.py at 4283f3c7: 176 PASS, 0 FAIL, 5 not exercised (screen lock only), exit 0. HEAD 4187786c differs from it by one DESIGN-abx.md line (fixwave-diff.txt); abx/abx, stealth-check and skills are unchanged since 3f17c22c | pass | `rf1-coder/integration.txt` |
| issue proof (integration, check 176): after a click on Book that Chrome refuses (page logs `Refused: name email agree`), the snapshot prints `- textbox "Name" (required, focused)`, `- textbox "Email" = "abc" (required, invalid)`, `- checkbox "I agree" (invalid)` and `- textbox "Phone"` unmarked (line 113) | pass | `rf1-coder/integration.txt` |
| tests-untouched diff since tests commit 4f572f5c at HEAD 4187786c: no merge commits; stealth-check/t_abx.py unchanged; one changed line, abx/tests/CONTRACT.md:50 (4283f3c7, V2: the words `required, invalid,` added to the format_snapshot states list), which awaits the next verifier's ruling in DECISIONS.md | pass | `rf1-coder/tests-diff.txt` |
| main-vs-branch regression run | not-exercised | the fix wave changes no code: fixwave-diff.txt shows abx/abx, stealth-check and skills unchanged since 3f17c22c, where the r1 verifier's main-vs-branch run passed (r1-verifier/main-vs-branch.txt). The next verifier owns the regression run. |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before the integration run; integration.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |
