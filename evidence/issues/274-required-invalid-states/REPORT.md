# #274 Snapshot marks required and invalid fields

## What changed
- `abx/abx/page.py`: `STATES` gains `"required"` and `"invalid"`, before `"focused"`. Chrome already sends both on
  the AX nodes `snapshot` reads; abx dropped them. `_extra` prints only True, `"true"` and `"mixed"`, so
  `invalid: "false"` (Chrome's default), `"spelling"` and `"grammar"` print nothing.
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

On main these lines would carry no state apart from `(focused)` on Name. This is inferred from the raw AX in
`r1-coder/ax-probe.txt` and main's `STATES`; the verifier's main run measures it. The unit tests are red on main for
that reason (`r1-coder/red.txt`).

Chrome keeps `invalid: "false"` on an empty required text field even after it refuses the submit. It also gives a
required checkbox no `required` property (`r1-coder/ax-probe.txt`). The SKILL.md sentence therefore names both
markers.

## Unproven or not exercised
- Focus checks: the screen was locked (`r1-coder/screen-state*.txt`). The diff touches no launch or focus code.
- Main-vs-branch regression run: left to the verifier.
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
