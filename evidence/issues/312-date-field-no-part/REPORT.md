# #312 `type` refuses a date or time field whose page hides every part

The round 1 coder wrote this report. The code is at `82d1f02b`; the next commit (`24d7486d`) changes one test
docstring. The merge base is `72bf2f98`, which is `origin/main`.

## What changed

`abx type` on a shown date or time `<input>` whose page hides every part now exits 1 with
`error: cannot type into <ref> (date or time field shows no part)` and sends no mouse or key input. On main it
clicked the field's box, no part took focus, the keys changed nothing, and abx printed `ok`.

- `Tab.first_part` (`abx/abx/page.py`) returns `None` when the field has `role=spinbutton` parts, `STYLE_JS` calls
  every one hidden, and the field itself is shown. `cmd_type` (`abx/abx/cli.py`) turns `None` into the refusal before
  the click.
- Two cases keep main's path. A field the page hides as a whole goes on to the click's `not clickable (hidden)`. A
  field whose user-agent tree lists no part keeps the click on its box.
- `skills/browser/SKILL.md` lists the refusal with the other `cannot type into` reasons and in the Date fields
  recipe. `DESIGN-abx.md` and `DECISIONS.md` describe it.
- Tests: 5 unit cases in `abx/tests/test_type.py`, and integration check 258 on a new local page,
  `stealth-check/www/hiddendate.html`.

## Proof

- **Red.** The tests commit (`d9a47551`) adds 13 lines to `test_type.py`, 29 to `t_abx.py` and the 11-line page,
  and removes none. At that commit the 4 new unit cases fail with `DID NOT RAISE Fail`: main clicks the box and types
  (`r1-coder/red.txt`).
- **Main vs branch on the issue's page.** `r1-coder/repro/main-vs-branch.txt` summarises 3 fresh loads per field on
  `r1-coder/repro/www/hidden-parts.html`. Main printed `ok`, saw 1 mousedown and 13 or 14 keydowns, and kept the
  value for the fields hidden with `::-webkit-datetime-edit{display:none}` (date and time), with
  `visibility:hidden`, and with Month, Day and Year each `display:none`. The branch exits 1 with the refusal for each,
  the page sees no mousedown and no keydown, and the value stays. On main and on the branch, a shown date field
  sets 2029-02-16 with `ok`, and a date field with `opacity:0` gets `not clickable (hidden)`.
- **Integration.** At `82d1f02b` (lane A, screen locked): 256 PASS, 0 FAIL, 11 focus checks not exercised. Check
  258 types into the date and time fields of `hiddendate.html`: both exit 1 with the refusal, the probe counts no
  new mousemove, no mousedown and no key, and `snapshot --all` still shows 2027-01-02 and 10:05
  (`r1-coder/integration/integration.txt` line 183). The date-field checks 190 and 191 pass (lines 181-182).
- **A hidden field keeps its message.** `r1-coder/red-hidden-field.txt` runs the hidden-field unit case on main
  (pass), on the branch before the field check (fails: `cannot type into e7 (date or time field shows no part)`),
  and after it (pass).

## Changed behaviour

A field whose parts the page makes transparent (`::-webkit-datetime-edit{opacity:0}`, the `Clear date` rows) is
refused too. The transparent parts still take a click: main set the typed date in 1 of 3 runs and `162029-01-02`
in 2 of 3, printing `ok` each time. `DECISIONS.md` records the choice.

## Unproven

- The integration run had a locked screen (`r1-coder/integration/screen-state.txt`), so its focus checks are
  not exercised.
- No real site ran the refusal.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (11 lines NOT-EXERCISED)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 82d1f02b: 1016 passed, exit 0 | pass | `r1-coder/unit.txt` |
| test_type.py at 24d7486d (a docstring-only change after the full suite): 43 passed | pass | `r1-coder/unit-test_type-head.txt` |
| integration t_abx.py, lane A (CDP 9335, web 8771) at 82d1f02b, screen locked: 256 PASS, 0 FAIL, 11 not exercised (all 11 lock-forced focus or frontmost checks), exit 0 | pass | `r1-coder/integration/integration.txt` |
| focus and frontmost checks of the integration run (11 lines NOT-EXERCISED) | not-exercised | screen locked: integration/screen-state.txt shows com.apple.loginwindow frontmost |
| issue proof, integration check 258 (integration.txt line 183): on hiddendate.html `type` into the Date and the InputTime field, both with ::-webkit-datetime-edit display:none, exits 1 with `error: cannot type into <ref> (date or time field shows no part)`; mousemoves equal before and after, no mousedown, no key; snapshot --all shows 2027-01-02 and 10:05 | pass | `r1-coder/integration/integration.txt` |
| date-field checks 190 and 191 (#283) still pass (integration.txt lines 181-182) | pass | `r1-coder/integration/integration.txt` |
| main vs branch, 3 fresh loads per field on repro/www/hidden-parts.html: main prints ok and keeps the value for Noedit date, Noedit time, Noparts date and Unseen date (1 mousedown, 13-14 keydowns each); the branch refuses each with 0 mousedown and 0 keydown and the value kept; Shown date sets 2029-02-16 with ok and Gone date (opacity 0 input) gets `not clickable (hidden)` on both; Clear date (opacity 0 parts): main ok with 2029-02-16 once and 162029-01-02 twice, branch refuses | pass | `r1-coder/repro/main-vs-branch.txt` |
| red: at the tests commit d9a47551 the 4 no-part unit cases fail with DID NOT RAISE Fail; the rest pass (1011) | pass | `r1-coder/red.txt` |
| hidden-field case: passes on main 72bf2f98, fails at d010a2b2 (message `cannot type into e7 (date or time field shows no part)`), passes at the field check | pass | `r1-coder/red-hidden-field.txt` |
| tests-untouched: git diff d9a47551 -- abx/tests stealth-check/t_abx.py at 24d7486d adds 11 lines to test_type.py (the hidden-field case) and removes or changes none | pass | `r1-coder/tests-untouched.txt` |
