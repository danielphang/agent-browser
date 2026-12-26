# #312 `type` refuses a date or time field whose page hides every part

The gatekeeper wrote this report from the round 1 coder, verifier and reviewer verdicts and their raw files. The
code is at `82d1f02b`. The later commits change one test docstring (`24d7486d`) and add evidence. `origin/main` is
`72bf2f98`, the merge base, so `git merge origin/main` changed nothing.

## What changed

`abx type` on a shown date or time `<input>` whose page hides every part now exits 1 with
`error: cannot type into <ref> (date or time field shows no part)` and sends no mouse or key input. On main it
clicked the field's box, no part took focus, the keys changed nothing, and abx printed `ok`.

- `Tab.first_part` (`abx/abx/page.py`) returns `None` when the field has `role=spinbutton` parts, `STYLE_JS` calls
  every one hidden, and the field itself is shown. `cmd_type` (`abx/abx/cli.py`) turns `None` into the refusal before
  the click.
- A field the page hides as a whole still gets the click's `not clickable (hidden)`. A field whose user-agent tree
  lists no part keeps the click on its box.
- `skills/browser/SKILL.md` lists the refusal with the other `cannot type into` reasons and in the Date fields
  recipe. `DESIGN-abx.md` and `DECISIONS.md` describe it.
- Tests: 5 unit cases in `abx/tests/test_type.py`, and integration check 258 on a new local page,
  `stealth-check/www/hiddendate.html`.

## Proof

- **The issue's case.** Integration check 258 types into the date and time fields of `hiddendate.html`, both with
  `::-webkit-datetime-edit{display:none}`. Both exit 1 with the refusal, the probe counts no new mousemove, no
  mousedown and no key, and `snapshot --all` still shows 2027-01-02 and 10:05. The coder's run and the verifier's
  run both pass it (`r1-coder/integration/integration.txt` and `r1-verifier/integration/integration.txt`, 256 PASS,
  0 FAIL each).
- **Main vs branch.** The verifier re-ran 3 fresh loads per field on 17 fields (`r1-verifier/main-vs-branch.txt`).
  Where main printed `ok` and kept the old value, the branch exits 1 with the refusal and the page sees no event:
  date, time, month, week and datetime-local fields, a field 1600 px down and a field in an iframe. Where main set
  the date, the branch sets it too. The reviewer's fields that hide their parts until focus show the branch no
  worse than main (`r1-review/focus/focus-main.txt`, `focus-branch.txt`).
- **Unit suite.** 1016 passed after `git merge origin/main` at `f5130a16` (`rebased-tests.txt`).
- **Test changes.** Against the tests commit `d9a47551`, the branch adds 11 test lines and changes 2 docstring lines
  of a case it added. The verifier ruled those 2 lines in `DECISIONS.md`. The branch has no merge commit
  (`tests-untouched.txt`).
- **Gates.** All three verdicts gate `pass` (`gates.txt`). The gatekeeper opened `r1-verifier/main-vs-branch.txt`,
  line 183 of `r1-verifier/integration/integration.txt` and `r1-review/focus/focus-branch.txt`; each says what its
  verdict claims.

## Unproven and not exercised

- The screen was locked for every integration run (`r1-coder/integration/screen-state.txt`,
  `r1-verifier/integration/screen-state.txt`), so the 11 focus and frontmost checks were not exercised. The diff
  does not touch Chrome launch or focus code.
- No real site ran the refusal.

## Deferred

- A field whose parts are only transparent (opacity 0.1 or less) is refused, though its parts still take a click
  (review nit R1-N1). Main set the right date in 1 of 3 runs and `162029-01-02` in 2 of 3, printing `ok` each time.
  Follow-up issue #413 asks `type` to click the first part of such a field and read the value back.

## Decisions made without the user

- The opacity-only case is refused with the rest. `DECISIONS.md` (#312 entry, Changed behaviour) records it.
- The verifier accepted the 2 changed docstring lines of `test_hidden_date_field_is_refused_as_hidden`
  (`DECISIONS.md`, #312 r1 verifier ruling).

## Gatekeeper checks

| check | result | evidence file |
|---|---|---|
| full unit suite after `git merge origin/main` (Already up to date) at f5130a16: 1016 passed, exit 0 | pass | `rebased-tests.txt` |
| tests-untouched: branch commits since d9a47551 add 11 test lines and change 2 docstring lines, ruled in DECISIONS.md; no merge commits | pass | `tests-untouched.txt` |
| gate.py on all three verdicts: pass, pass, pass | pass | `gates.txt` |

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

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (11 NOT-EXERCISED lines, each `screen locked (frontmost=loginwindow)`)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 3eb7e9ec: 1016 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at 3eb7e9ec, lane A (CDP 9335, web 8771, ABX_IT_BASE=$TMPDIR/abx-it-312v), screen locked, load 3.83: 256 PASS, 0 FAIL, 11 not exercised, exit 0 | pass | `r1-verifier/integration/integration.txt` |
| focus and frontmost checks of the integration run (11 NOT-EXERCISED lines, each `screen locked (frontmost=loginwindow)`) | not-exercised | screen locked: integration/screen-state.txt shows com.apple.loginwindow frontmost |
| issue proof, integration check 258 (integration.txt line 183): hiddendate.html Trip date and Trip time each exit 1 `cannot type into <ref> (date or time field shows no part)`, no mousemove, mousedown or key, values stay 2027-01-02 and 10:05 | pass | `r1-verifier/integration/integration.txt` |
| issue proof, the issue's own reproduction re-run by the verifier (coder's repro.py, hidden-parts.html, 3 fresh loads): on main Noedit date/time, Noparts date and Unseen date print ok with 1 mousedown and 13-14 keydowns and keep the value; on the branch each exits 1 with the refusal, 0 events, value kept | pass | `r1-verifier/main-vs-branch.txt` |
| main vs branch regression, 3 fresh loads per field on 17 fields (issue-repro and edge pages): the branch matches main where main worked (Shown date, Ink date with transparent text color, Zerow date with a 0-width datetime-edit, Readonly date, Gone date); refuses with 0 events where main printed ok and kept the value (Wrap date, Noedit month, week and datetime-local, Far date 1600 px down, Framed date in an iframe); refuses Clear date and Faint date (parts at opacity <= 0.1) where main printed ok and set 162029-01-02 in 2 of 3 runs each | pass | `r1-verifier/main-vs-branch.txt` |
| tests-untouched: against tests commit d9a47551 the tests diff adds 11 lines and removes none; commit 24d7486d changes 2 docstring lines of a case added after the tests commit, ruled in DECISIONS.md by this verifier; no merge commits; test_allowlist.py untouched; no CDP method string added in abx/abx | pass | `r1-verifier/tests-untouched.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 52f8341f: 1016 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched: against tests commit d9a47551 the tests diff adds 11 lines to test_type.py and removes none; no merge commits; test_allowlist.py untouched; no CDP method string added in abx/abx | pass | `r1-review/tests-untouched.txt` |
| issue proof (opened, not re-run): integration check 258 at 82d1f02b, line 183: Trip date and Trip time each exit 1 `cannot type into <ref> (date or time field shows no part)`, mousemoves 0 before and after, no mousedown, no key, values 2027-01-02 and 10:05 | pass | `r1-review/../r1-coder/integration/integration.txt` |
| main vs branch on fields whose page hides the parts only while unfocused (focus/www/focus.html, 3 fresh loads each, CDP 9343, web 8783, screen locked; no focus check involved): display:none until focus, main ok and value kept 3/3, branch refuses 3/3 with no event; visibility:hidden until focus, main `nothing typed (focus is on body)` 3/3, branch refuses 3/3 with no event; opacity:0 until focus, main ok with 2029-02-16 1/3 and 162029-01-02 2/3, branch refuses 3/3 (the recorded Clear date choice); an empty required field with opacity:0 parts while invalid, main ok with nothing set 3/3, branch refuses 3/3. The branch is no worse than main on any of them | pass | `r1-review/focus/focus-branch.txt` |
