# #311 `type` on month and datetime-local fields

The round 1 coder wrote this report at `a25b2849` (tests commit `5959cddf`, base `319c655c`, which is `origin/main`).

## What changed

`abx type <field ref> <text>` on a native date or time input now moves to the next part where the text has a
separator, and fails when a part does not show what was typed into it.

- Chrome leaves a date or time part by itself only once the part is full. A month field's Month part is a named part
  (`March`) and never moves on; a datetime-local Year moves on after six digits. Separator keys (`/`, ` `, `,`, `:`)
  move nothing. ArrowRight and Tab each move to the next part, and ArrowRight on the last part leaves focus there
  (`r1-coder/probe/steps1.txt`, `r1-coder/probe/steps2.txt`). So on main `"03/2028"` left the year and
  `"02/16/2029 10:30 AM"` set `202910-02-16T03:00`, each with `ok`.
- `abx/abx/cli.py` `type_parts`: before each letter or digit, `type` reads which part has focus (`PARTS_JS`, run on the
  input's first part in the abx isolated world). At a separator, if the part that took the last letter or digit still
  has focus, it presses ArrowRight. After the last key, each part must show what it took: the number its digits make,
  or a name its letters begin. Otherwise `type` exits 1 with `the <part> part of <ref> shows "…" after "…" was typed
  into it`. A text with more parts than the field exits 1 before the extra parts are typed
  (`<ref> has no part after <part> for "…"`), and so does a field where no part has focus
  (`no part of <ref> has focus (typed "…")`).
- `abx/abx/page.py`: `Tab.first_part` splits into `date_parts` (the spinbutton parts) and `first_part(node, parts)`.
- `skills/browser/SKILL.md` Date fields: separate the parts, with both example texts; `type` exits 1 on a part that does
  not show what was typed or on a text with too many parts. `DECISIONS.md` records the choice of ArrowRight and the
  read-back.
- Tests: `abx/tests/test_type.py` gets a fake of Chrome's parts (`ChromeParts`) and 5 tests (17 cases);
  `stealth-check/t_abx.py` gets checks 254 and 255; `stealth-check/www/dates.html` gets a datetime-local field
  (`Tee when`).

## Proof

- **Red.** At the tests commit alone, 14 of the 17 new unit cases fail and 1014 tests pass (`r1-coder/red.txt`).
  The other 3 new cases check that a text whose parts fill themselves gets only its own keys, as on main. The fake
  reproduces main's real-Chrome values: Year `202910`, Hours 3, Minutes 0 for the datetime-local text.
- **The issue's texts.** On the issue's own page, `"03/2028"`, `"3/2028"` and `"March 2028"` set 2028-03, and
  `"02/16/2029 10:30 AM"`, `"02/16/2029, 10:30 AM"` and `"2/16/2029 10:30 PM"` set the named value, each 3 of 3 with
  `ok`; main set none of them (`r1-coder/probe/main-vs-branch.txt`). In the integration run, check 254 does the same on
  `dates.html` and check 255 shows `"021620291030AM"` exits 1 with no `ok` (`r1-coder/integration/integration.txt`).
- **Main vs branch.** Over 20 cases, main is never right more often than the branch. Two cases are wrong on both:
  `Noedit date` (every part hidden, #312) and `Nohour time` (Hours hidden, text `"10:30 PM"`). Main prints `ok` with a
  wrong or unchanged value there; the branch exits 1.

## Unproven or not exercised

- The screen was locked for every run, so the integration run's focus and frontmost checks are not exercised.
- Check 63 (#34 wait-popup) failed once in the full integration run. It runs no `type`, and it fails at the same rate
  on main: 1 of 8 repeats on each (`r1-coder/flake34/flakes.txt`). An open issue tracks it (#149), and the flake
  issue (#340) has this run's data.
- `type` into one part's own spinbutton ref keeps main's behaviour (`r1-coder/probe/partref-branch.txt`).
- The read-back knows nothing of the locale's part order. Only en-US Chrome was run.

## Test change for the verifier to rule

The tests commit changes the time case of `test_date_or_time_field_is_pressed_in_its_first_part_then_typed` to type
`"01:15 PM"` where it typed `"01/15/2028"` (`r1-coder/tests-commit-diff.txt`). In real Chrome that date in a time
field sets 13:15 and main prints `ok`; the branch exits 1 because AM/PM cannot show "2028"
(`r1-coder/probe/time-date-main.txt`, `time-date-branch.txt`).

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at a25b2849: 1028 passed (the tests commit 5959cddf alone: 14 failed, all new #311 tests, 1014 passed; red.txt) | pass | `r1-coder/unit.txt` |
| integration t_abx.py at a25b2849 (CDP 9335, web 8781), screen locked: 252 PASS, 1 FAIL, 11 not exercised. The FAIL is check 63 (#34 wait-popup, a known flake tracked in #149, which runs no `type`): in repeats the branch passed 7 of 8 and main's tree 7 of 8 (flake34/flakes.txt); reported on #340 | pass | `r1-coder/integration/integration.txt` |
| issue proof in t_abx.py, check 254: on dates.html `type <Season ref> "03/2028" --clear` sets 2028-03 and `type <Tee when ref> "02/16/2029 10:30 AM" --clear` sets 2029-02-16T10:30, each `ok`, 3 of 3 fresh loads | pass | `r1-coder/integration/integration.txt` |
| issue proof in t_abx.py, check 255: `type <Tee when ref> "021620291030AM" --clear` exits 1 with `error: the Minutes part of e2688 shows "00" after "0AM" was typed into it` and no `ok` | pass | `r1-coder/integration/integration.txt` |
| issue proof on the issue's own page (#283 edge.html): Season 03/2028, 3/2028 and March 2028 set 2028-03; Local when 02/16/2029 10:30 AM, 02/16/2029, 10:30 AM and 2/16/2029 10:30 PM set the named value; each 3 of 3, `ok` | pass | `r1-coder/probe/regress-branch.txt` |
| main-vs-branch regression, 20 cases x 3 fresh loads on edge.html, edge-r2.html and dates.html: main is never right more often than the branch; main is right 0 of 3 on 13 cases where the branch is right 3 of 3 (11) or both 0 of 3 (Noedit date, Nohour time: main prints ok with a wrong value, the branch exits 1) | pass | `r1-coder/probe/main-vs-branch.txt` |
| tests untouched after the tests commit: `git diff 5959cddf -- abx/tests stealth-check/t_abx.py` is empty | pass | `r1-coder/tests-untouched.txt` |
| focus and frontmost checks in the integration run | not-exercised | screen locked (integration/screen-state.txt: com.apple.loginwindow); t_abx.py records them as NOT-EXERCISED |
