# #311 `type` on month and datetime-local fields

The round 1 coder wrote this report at `a25b2849` (tests commit `5959cddf`, base `319c655c`, which is `origin/main`).
The fix-wave coders added their sections at `54a0fb8b`, after `deb7a843` and at `15813bb0`. In loop 6 the c2 coder
merged `origin/main` (`aa8e74bc`) at `dd4dee20` and fixed the 24-hour time regression (R311-r2-1) at `15813bb0`. The
gatekeeper rewrote the status, the test changes, the nits, the deferred items and the decisions at `0ca3bab7`, added
the section on the last verifier and review rounds, and regenerated the checks tables.

## Status: ready to merge

The last verifier round (`r4-verifier/verdict.json`) and the last code review (`r1-review2/verdict.json`) both pass,
with no open blocking or should-fix finding and no failed check (`r4-gatekeeper/gates.txt`). Every test change is
ruled in `DECISIONS.md`. `origin/main` (`aa8e74bc`) is already merged, and the unit suite passes after
`git merge origin/main` (`r4-gatekeeper/rebased-tests.txt`):

```
$ git merge origin/main  -> Already up to date. (origin/main aa8e74bc, HEAD 0ca3bab7)
1257 passed in 62.69s (0:01:02)
exit=0
```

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
- Tests: in round 1, `abx/tests/test_type.py` gets a fake of Chrome's parts (`ChromeParts`) and 5 tests (17 cases),
  and `stealth-check/t_abx.py` gets checks 254 and 255, which pass their names as text after the merge of main (c2
  section); `stealth-check/www/dates.html` gets a datetime-local field
  (`Tee when`).

## Proof

- **Red.** At the tests commit alone, 14 of the 17 new unit cases fail and 1014 tests pass (`r1-coder/red.txt`).
  The other 3 new cases check that a text whose parts fill themselves gets only its own keys, as on main. The fake
  reproduces main's real-Chrome values: Year `202910`, Hours 3, Minutes 0 for the datetime-local text.
- **The issue's texts.** On the issue's own page, `"03/2028"`, `"3/2028"` and `"March 2028"` set 2028-03, and
  `"02/16/2029 10:30 AM"`, `"02/16/2029, 10:30 AM"` and `"2/16/2029 10:30 PM"` set the named value, each 3 of 3 with
  `ok`; main set none of them (`r1-coder/probe/main-vs-branch.txt`). In the round 1 integration run, check 254 does the same on
  `dates.html` and check 255 shows `"021620291030AM"` exits 1 with no `ok` (`r1-coder/integration/integration.txt`).
- **Main vs branch.** Over 20 cases, main is never right more often than the branch. Two cases are wrong on both:
  `Noedit date` (every part hidden, #312) and `Nohour time` (Hours hidden, text `"10:30 PM"`). Main prints `ok` with a
  wrong or unchanged value there; the branch exits 1.


## Fix wave after the r1 verifier (rf1)

The verifier found three texts that main sets with `ok` and the branch failed, and two texts that leave the field
with no value while `type` prints `ok` (`r1-verifier/verdict.json`, findings V311-1 and V311-2). The fix-wave coder
reproduced all five at `9ab39307` (`rf1-coder/probe/repro-branch.txt`).

- Chrome drops a letter typed into a number part. At `9ab39307` the `W` of `"W05 2028"` counted as typed into the
  Week part, so the read-back failed; the `Week` of `"Week 05, 2028"` made `type` press ArrowRight, and 05 went into
  the Year. The `m` of `"10:30 a.m."` made `type` press ArrowRight from AM/PM, the last part. `type` now moves on at a
  separator only from a part that kept the last character: a digit, or a letter while the part shows a name. A
  letter after a separator stays in a part that shows a name. The read-back compares a number part with the digits
  after any letters it dropped. `type` reads the parts after each letter or digit, where r1 read them before.
- Letters typed into a number part still fail unless digits follow them in that part. `"021620291030AM"` exits 1 as
  at r1 (check 255), and so does `"10:30 PM"` into a time field with seconds, where the PM lands in Seconds and main
  prints `ok` with 10:30:09.
- After the parts check, `type` reads the input's `validity.badInput` (`BAD_INPUT_JS`, in the abx world) and exits 1
  with `<ref> has no value after "…" (a part is empty, or the parts name no real date)`. Chrome answers true for
  `"02/31/2029"` and for an empty AM/PM part, and false for a real date (`rf1-coder/probe/badinput-branch.txt`). A
  text with no letter or digit skips that read, so `type <ref> "" --clear` prints `ok` as on main.
- `skills/browser/SKILL.md` names the no-value error. `DECISIONS.md` records the change.
- Tests: 11 added cases in `abx/tests/test_type.py` (a week kind for the fake, and a fake of `validity.badInput`).
  At the tests commit alone the 7 finding texts fail with the errors the branch gave in real Chrome
  (`rf1-coder/red.txt`).

Proof: over the verifier's 24 cases and 5 more, 3 fresh loads each, main is never right more often than the branch
(`rf1-coder/probe/main-vs-branch.txt`). The three V311-1 texts set 2028-W05 and 10:30 with `ok` 3 of 3, and the two
V311-2 texts exit 1 3 of 3. Unit suite: 1039 passed. Integration at `54a0fb8b`, screen locked: 253 PASS, 0 FAIL,
11 not exercised (`rf1-coder/integration/integration.txt`). Every key event the probe page got was trusted, and the
medians of key dwell and flight are within 7 ms of main's (`rf1-coder/probe/keygaps.txt`).

## A date field with every part hidden (#312)

Main fixed the hidden-parts issue first (#312, PR #411): `type` refuses a date or time field whose page hides every
part with `error: cannot type into <ref> (date or time field shows no part)` before any input. The merge keeps that
refusal, so this PR no longer closes that issue, and on such a field `type` exits 1 with main's error. The branch's
own error, `no part of <ref> has focus (typed "")`, stays for a press that leaves no part focused, a state the unit
test `test_field_whose_press_leaves_no_part_focused_fails_before_any_key` covers. Before the merge, at
`deb7a843`, the branch exited 1 on the Noedit date field 3 of 3 where origin/main `72bf2f98` printed `ok`
(`rvf1-coder/probe/noedit-main-vs-branch.txt`).

## Second verifier round and second review

The second verifier re-checked the fix wave's findings at `80e6c3ef` and passed it (`r2-verifier/verdict.json`).
Unit suite: 1039 passed. Integration, screen locked: 253 PASS, 0 FAIL, 11 not exercised
(`r2-verifier/integration/integration.txt`). Over 44 cases, 3 fresh loads each, main is right more often than the
branch on one: `"10:30 AM EST"` into a time field sets 10:30 on both, and the branch exits 1 with an error that
blames the AM/PM part (`r2-verifier/probe/main-vs-branch.txt`). The verifier filed that as a nit; a follow-up issue
asks for a message that names the missing part (#409).

The second code review read the whole diff at `fc75826e` and ran 9 more texts against main (`r2-review/verdict.json`).
It found the 24-hour time regression above and two nits. Seven of the 9 texts match or beat main. `"March 2028"` and
`"02/16/2029 09:05"` now set their value, and `"Feb 16, 2029"` exits 1 where main set 0029-12-20 with `ok`. No new
CDP method: `Runtime.callFunctionOn` and `DOM.describeNode` are on the allowlist.

## Merge of main and fix wave after the second review (c2)

- **Merge.** The merge commit (`dd4dee20`) brings in `origin/main` at `aa8e74bc`. `abx/abx/cli.py`,
  `abx/abx/page.py`, `stealth-check/t_abx.py` and `DECISIONS.md` conflicted; each side's change is kept.
  `Tab.first_part(node, parts)` returns None for a field whose parts are all hidden, as main's did, and `type` asks
  main's mention-chip question (#228) around `type_parts` as around `type_text`. The two #311 integration checks pass
  their names as text, since main's wizard checks (#362) took `ALL_CHECKS[254]` and `[255]`.
- **R311-r2-1.** Chrome 158 takes "13" in a 12-hour Hours part as 1 and sets AM/PM to PM, and "0" or "00" as 12 with
  AM/PM left as it was (`c2-coder/probe/repro-branch.txt`, `repro-pm-branch.txt`). The read-back now takes an Hours
  part as the number it shows or as the 24-hour hour it shows with AM/PM: 1 PM is 13, 12 AM is 0. From a PM time,
  `"00:30"` sets 12:30, so the branch still exits 1 there, where main prints `ok`.
- **Nits fixed in the same lines.** The read-back's conditional is an if/else (R311-2). The read-back names a part's
  value `value`, and `now` names only the focused part's index (R311-r2-2). SKILL.md's 157-character line is wrapped
  (R311-3). Main's SKILL.md text names the hidden-parts error (C311-rvf1-1).
- **Tests.** The tests commit (`2ab5436e`) adds 49 lines to `abx/tests/test_type.py` and changes none:
  `ChromeParts` plays Chrome's 12-hour Hours for a number outside 1-12, 6 texts that set their value, 3 that must
  still exit 1, and a press that leaves no part focused. At that commit alone 6 cases fail, each with the branch's
  real-Chrome error (`c2-coder/red.txt`: `6 failed, 1251 passed`).

Proof, at `15813bb0` in a throwaway Chrome on `c2-coder/probe/www/v311.html`, 16 texts, 3 fresh loads each, against
origin/main `aa8e74bc` (`c2-coder/probe/main-vs-branch.txt`):

```
Vtime  '13:15'                13:15              3/3   3/3    0 ok -> 13:15 || 0 ok -> 13:15
Vtime  '00:30'                00:30              3/3   3/3    0 ok -> 00:30 || 0 ok -> 00:30
Vtime  '0:30'                 00:30              0/3   3/3    0 ok -> 03:00 || 0 ok -> 00:30
Vwhen  '02/16/2029 13:15'     2029-02-16T13:15   0/3   3/3    0 ok -> 202913-02-16T15:05 || 0 ok -> 2029-02-16T13:15
Vpm    '00:30'                00:30              0/3   0/3    0 ok -> 12:30 || 1 error: the Hours part of e7567 shows "12" after "00" was typed into it -> 12:30; …
cases where main is right more often than the branch: []
```

Main is never right more often than the branch. Both trees print `ok` with 00:30 for `"12:30"` from 07:05, since a
text with no AM/PM keeps the field's AM/PM. Unit suite at `15813bb0`: 1257 passed (`c2-coder/unit.txt`).
Integration at `15813bb0`, screen locked: 308 PASS, 0 FAIL, 20 not exercised. The two #311 checks pass, and so do
main's checks for the hidden-parts field (#312) and the mention chip (#228) (`c2-coder/integration/integration.txt`).


## Last verifier round and second code review (r4, r1-review2)

The r4 verifier re-checked the 24-hour time fix at `624209da`, whose code equals `15813bb0`, and passed it
(`r4-verifier/verdict.json`). In a throwaway Chrome, 28 texts with 3 fresh loads each ran against `origin/main`
`aa8e74bc` (`r4-verifier/probe/main-vs-branch.txt`, in the raw folder):

```
Vtime  '13:15'                13:15              3/3   3/3    0 ok -> 13:15 || 0 ok -> 13:15
Vtime  '00:30'                00:30              3/3   3/3    0 ok -> 00:30 || 0 ok -> 00:30
Vwhen  '02/16/2029 10:30 AM'  2029-02-16T10:30   0/3   3/3    0 ok -> 202910-02-16T03:00 || 0 ok -> 2029-02-16T10:30
Vmonth '03/2028'              2028-03            0/3   3/3    0 ok -> 2027-03 || 0 ok -> 2028-03
cases where main is right more often than the branch: []
```

All 4356 logged key events were trusted on both trees. The integration run at `624209da` ends
`SUMMARY: 308 PASS, 0 FAIL, 20 not exercised, 1591 INFO; exit 0`, and both #311 checks pass
(`r4-verifier/integration/integration.txt`, lines 192-193):

```
PASS type: on dates.html `type <Season ref> "03/2028" --clear` sets the month field to 2028-03 and `type <Tee when ref> "02/16/2029 10:30 AM" --clear` sets the datetime-local field to 2029-02-16T10:30, each printing ok, 3 of 3 fresh loads (#311)
PASS type: `type <Tee when ref> "021620291030AM" --clear`, with no separator after the year, exits 1 with an `error:` line naming a part and no `ok` (#311)
```

The second code review read the whole diff at `02266b26` and found no blocking or should-fix finding
(`r1-review2/verdict.json`). The diff adds no CDP method: `PARTS_JS` and `BAD_INPUT_JS` run through
`Runtime.callFunctionOn`, and `DOM.describeNode` moves from `first_part` to `date_parts`
(`r1-review2/cdp-methods.txt`).

## Unproven or not exercised

- The screen was locked for every integration run (`r4-verifier/integration/screen-state.txt`:
  `com.apple.loginwindow`), so the 20 focus and frontmost checks are not exercised. The diff changes no launch or
  focus code.
- `type` into one part's own spinbutton ref keeps main's behaviour (`r1-coder/probe/partref-branch.txt`). An open
  issue tracks it (#408).
- The read-back knows nothing of the locale's part order. Only en-US Chrome was run.
- Check 63 (#34 wait-popup) failed once in the round 1 integration run. It runs no `type`, and it fails at the same
  rate on main: 1 of 8 repeats on each (`r1-coder/flake34/flakes.txt`). Open issues track it (#149, #340).

## Test changes

After the tests commit `5959cddf`, the branch's own commits add 105 test lines and remove or change none
(`r4-gatekeeper/tests-untouched.txt`: `removed or changed: 0`, `added: 105`). Two changes are ruled accepted in
`DECISIONS.md`:

- The tests commit changes the time case of the #283 press test to type `"01:15 PM"` where it typed `"01/15/2028"`.
  The r1 verifier ruled it.
- The merge `dd4dee20` changes three test lines in its conflict resolution: the hidden-parts test expects main's #312
  error, and `check_month_datetime_field` passes its two check names as text where it read `ALL_CHECKS[254]` and
  `[255]`. The r4 verifier ruled them.

## Nits

- `NUMBER_PARTS["Week"]` is set far from the other ranges in the test fake (R311-4). Fixing it would change a test
  line.
- The gap after ArrowRight is shorter than a drawn flight, which TELLS.md C6 does not count as a tell (R311-r2-3).
- The hidden-parts test's docstring still says main prints `ok` (R311-c2-1).
- A time with no AM/PM keeps the field's AM/PM, so `"12:30"` from 07:05 sets 00:30 with `ok` on both trees
  (R311-c2-2).
- The read-back applies the 12-hour reading to every Hours part, where the docstring says "An Hours part with AM/PM".
  On a 24-hour Hours part a dropped key could read back as set. Not reproduced: en-US Chrome shows 12-hour time
  fields (R311-r4-1).
- A branch-added test asserts the same refusal as main's #312 test and adds no coverage (R311-rv2-1).
- This report and the PR body still left the merge's test lines for a verifier to rule (R311-rv2-2). This rewrite
  fixes both.

## Deferred

No should-fix finding is open, so no follow-up issue is filed. Two problems outside this PR's scope have their own
issues: typing into a part's own ref (#408) and the AM/PM error message (#409).

## Decisions made without you

- ArrowRight moves between parts, because on the last part it leaves focus in the field. Tab would leave the field.
- The issue's fallback, refusing month and datetime-local fields, was considered and not used: the field's ref is
  the one an agent finds by label.
- `type <ref> "" --clear` skips the value check and prints `ok`, as on main.
- A 24-hour hour typed into a 12-hour time field reads back from its Hours and AM/PM parts together, so `"00:30"`
  from a PM time, which sets 12:30, exits 1.
- The merge of main keeps main's #312 refusal of a field whose page hides every part, so this PR no longer closes
  #312.
- The gatekeeper merges with the focus checks not exercised, since a locked screen forced them.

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

Nits:
- **C311-1** The tests commit changes 4 lines of the #283 test test_date_or_time_field_is_pressed_in_its_first_part_then_typed: its time case now types "01:15 PM" where it typed "01/15/2028". In real Chrome that date typed into a time field sets 13:15 and main prints ok; the branch exits 1 (the AM/PM part cannot show "2028"). Needs the r1 verifier's ruling in DECISIONS.md (a draft entry is there). — tests-commit-diff.txt; probe/time-date-main.txt; probe/time-date-branch.txt
- **C311-2** `type` into one part's own spinbutton ref of a month or datetime-local field keeps main's behaviour: `type <Local when Month ref> "02/16/2029 10:30 AM" --clear` sets 202910-02-16T03:00 and `type <Season Month ref> "03/2028" --clear` leaves the year, each printing ok. Out of scope (INTENT.md); proposed as a follow-up issue. — probe/partref-branch.txt
- **C311-3** Check 63 (#34 wait-popup) fails about 1 run in 8 on both main and the branch under load (tracked in #149); it failed once in this branch's full integration run. — flake34/flakes.txt

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": ["main-vs-branch regression, 24 cases x 3 fresh loads: main is right more often than the branch on 3 cases (Vweek \"W05 2028\" 3/3 vs 0/3, Vweek \"Week 05, 2028\" 3/3 vs 0/3, Vtime \"10:30 a.m.\" 3/3 vs 0/3); see V311-1"], "not_exercised": ["focus and frontmost checks in the integration run"], "blocking": 1, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at f2fefa35: 1028 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at f2fefa35 (CDP 9343, web 8781), screen locked: 252 PASS, 1 FAIL, 11 not exercised. The FAIL is the #34 wait-popup check (runs no `type`); repeated 3 times with the same check function on the same ports it failed 0 of 3, so it is a flake, reported on #340 with lane and load averages | pass | `r1-verifier/integration/integration.txt` |
| #34 wait-popup check repeats after the integration FAIL: 0 of 3 failed (load 12.45, 23.16, 20.44) | pass | `r1-verifier/flake34/repeat-1.txt` |
| focus and frontmost checks in the integration run | not-exercised | screen locked: integration/screen-state.txt is com.apple.loginwindow; t_abx.py records them as NOT EXERCISED |
| tests untouched after the tests commit: git diff 5959cddf HEAD -- abx/tests stealth-check/t_abx.py is empty; the tests commit's 4 changed lines of a #283 test are ruled in DECISIONS.md | pass | `r1-verifier/tests-untouched.txt` |
| issue's proof, own probe (throwaway Chrome, local pages): `type <Season ref> "03/2028" --clear` sets 2028-03 and `type <Tee when ref> "02/16/2029 10:30 AM" --clear` sets 2029-02-16T10:30, each `ok`, 3 of 3 fresh loads; main 0 of 3 (2027-03, 202910-02-16T03:00); also in an iframe, without --clear, and for 9 other month/datetime-local/date/time texts, each 3 of 3 | pass | `r1-verifier/probe/main-vs-branch.txt` |
| issue's proof in t_abx.py checks 254 and 255 (month and datetime-local set with ok 3 of 3; "021620291030AM" exits 1 with an error line and no ok) | pass | `r1-verifier/integration/integration.txt` |
| main-vs-branch regression, 24 cases x 3 fresh loads: main is right more often than the branch on 3 cases (Vweek "W05 2028" 3/3 vs 0/3, Vweek "Week 05, 2028" 3/3 vs 0/3, Vtime "10:30 a.m." 3/3 vs 0/3); see V311-1 | fail | `r1-verifier/probe/main-vs-branch.txt` |

Findings:
- **V311-1** (blocking) Letters that a number part ignores, and the dots of a dotted AM/PM, break `type` where main sets the right value with `ok`. On a week field (value 2027-W02), `"W05 2028" --clear` sets 2028-W05 on both, but the branch then exits 1 (`the Week part of … shows "05" after "W05" was typed into it`): the read-back compares "W05" with 5. `"Week 05, 2028"` (the label Chrome draws) makes the branch press ArrowRight after "Week " so 05 goes into Year, then exit 1 (`has no part after Year for "2028"`) with the field left empty; main sets 2028-W05. On a time field, `"10:30 a.m." --clear` sets 10:30 on both, but the branch presses ArrowRight after "a." and exits 1 (`has no part after AM/PM for "m."`). An agent gets `error:` for a value that was set, or loses the value main would have set. — probe/main-vs-branch.txt (rows Vweek W05 2028, Vweek Week 05, 2028, Vtime 10:30 a.m.); raw transcripts probe/main.txt, probe/branch.txt, probe/main-extra.txt, probe/branch-extra.txt
- **V311-2** (should-fix) A text whose parts each show what was typed but whose field has no value still prints `ok`. `type <date ref> "02/31/2029" --clear` leaves the value empty with `ok`, and `"02/16/2029 10:30"` into an empty datetime-local field (AM/PM never typed) leaves it empty with `ok`, 3 of 3 each. Main does the same, so this is not a regression; the issue asks to read the value back and fail when it does not match. — probe/main-vs-branch.txt (rows Vdate 02/31/2029, Vempty 02/16/2029 10:30); probe/branch.txt

### rf1-coder — coder (fix wave 1 after the r1 verifier; folder rf1-coder) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (fix wave 1 after the r1 verifier; folder rf1-coder)", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run, and the prerender check's frontmost part"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 54a0fb8b: 1039 passed. The rf1 tests commit 4ace0550 alone: 7 failed (the 5 V311-1 texts and the 2 V311-2 texts, each with the error the branch gave in real Chrome), 58 passed in test_type.py (red.txt) | pass | `rf1-coder/unit.txt` |
| integration t_abx.py at 54a0fb8b (CDP 9343, web 8781), screen locked: 253 PASS, 0 FAIL, 11 not exercised, exit 0 | pass | `rf1-coder/integration/integration.txt` |
| focus and frontmost checks in the integration run, and the prerender check's frontmost part | not-exercised | screen locked: integration/screen-state.txt is com.apple.loginwindow; t_abx.py records 11 checks as NOT-EXERCISED (screen locked) |
| issue proof in t_abx.py: check 254 (Season "03/2028" sets 2028-03 and Tee when "02/16/2029 10:30 AM" sets 2029-02-16T10:30, each ok, 3 of 3) and check 255 ("021620291030AM" exits 1 with `the Minutes part of … shows "00" after "0AM"` and no ok) | pass | `rf1-coder/integration/integration.txt` |
| tests untouched after the tests commit 5959cddf: abx/tests/test_type.py has 76 added lines and 0 removed or changed; no merge commit | pass | `rf1-coder/tests-untouched.txt` |
| main-vs-branch regression, the verifier's 24 cases plus 5 more, 3 fresh loads each (main = 319c655c's abx copy): main is right more often than the branch on none. The finding texts W05 2028, Week 05, 2028 and 10:30 a.m. go from 0/3 to 3/3 with ok and the named value; 02/31/2029 and the empty field's 02/16/2029 10:30 exit 1 (`has no value after …`) 3/3 where main printed ok with an empty value | pass | `rf1-coder/probe/main-vs-branch.txt` |

Nits:
- **C311-rf1-1** The suggested fix (a letter on a number part neither joins `took` nor sets `last`) would turn two exit-1 texts into `ok` with a wrong value: "021620291030AM" (the issue's proof, check 255; the A and M land in Minutes) and "10:30 PM" into a time field with seconds (the PM lands in Seconds; main prints ok with 10:30:09). The fix keeps every letter in `took` and lets the read-back skip only letters that digits follow in the same part. Both texts exit 1 at 54a0fb8b. — probe/main-vs-branch.txt (rows Vwhen 021620291030AM, Vsecs 10:30 PM); integration/integration.txt check 255

### r2-verifier — verifier (narrowed: the rf1 fix wave's findings V311-1 and V311-2, its diff, and a main-vs-branch regression run) round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier (narrowed: the rf1 fix wave's findings V311-1 and V311-2, its diff, and a main-vs-branch regression run)", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 80e6c3ef: 1039 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at 80e6c3ef (CDP 9343, web 8781, load 4.90 at start), screen locked: 253 PASS, 0 FAIL, 11 not exercised, exit 0 | pass | `r2-verifier/integration/integration.txt` |
| focus and frontmost checks in the integration run | not-exercised | screen locked: integration/screen-state.txt is com.apple.loginwindow; t_abx.py records 11 checks as not exercised |
| issue's proof in t_abx.py: Season "03/2028" sets 2028-03 and Tee when "02/16/2029 10:30 AM" sets 2029-02-16T10:30, each ok, 3 of 3 fresh loads; "021620291030AM" exits 1 with `error: the Minutes part of … shows "00" after "0AM"` and no ok | pass | `r2-verifier/integration/integration.txt` |
| tests untouched after the tests commit 5959cddf: abx/tests/test_type.py +76 lines, 0 removed or changed; no merge commit; nothing to rule in DECISIONS.md | pass | `r2-verifier/tests-untouched.txt` |
| V311-1 re-check, own probe (throwaway Chrome CDP 9345, local pages), 3 fresh loads each: week "W05 2028", "Week 05, 2028", "W5 2028" set 2028-W05 with ok; time "10:30 a.m." sets 10:30 and "1:15 P.M." 13:15 with ok; the same texts on fields with no value (Eweek, Etime) also 3/3 | pass | `r2-verifier/probe/main-vs-branch.txt` |
| V311-2 re-check: "02/31/2029" into a filled and an empty date field, "02/28" into an empty date field, and "02/16/2029 10:30" into an empty datetime-local field each exit 1 with `has no value after …`, 3/3; real dates ("02/28/2029", "02/16/2029 10:30 AM" on the empty field) print ok with the value, 3/3 | pass | `r2-verifier/probe/main-vs-branch.txt` |
| main-vs-branch regression, 44 cases x 3 fresh loads (main = origin/main 72bf2f98, whose abx/abx equals the merge base): the branch is right 3/3 on 43; main is right more often on one, Vtime "10:30 AM EST" (main ok, branch exit 1, value 10:30 on both), ruled not a regression in the file (SKILL.md: exit 1 when the text has more parts than the field); see V311-r2-1 | pass | `r2-verifier/probe/main-vs-branch.txt` |
| tell hunt on the fix wave's key path: 3444 key events on the branch, 0 untrusted; key dwell median 95.9 ms vs main 95.7 ms, flight median 187.8 ms vs 191.3 ms; ArrowRight dwell median 86.3 ms (min 52.8) and the flights around it (median 168.9 ms and 94.2 ms, min 59.0) lie within the other keys' range; no new CDP method (allowlist test in the green unit suite) | pass | `r2-verifier/probe/keygaps.txt` |

Nits:
- **V311-r2-1** `type <time ref> "10:30 AM EST" --clear` sets 10:30 and exits 1 with `the AM/PM part of … shows "AM" after "AMEST" was typed into it`; main prints ok and drops EST. The exit 1 follows SKILL.md (a text with more parts than the field fails), but the message blames AM/PM where `has no part after AM/PM for "EST"` would name the cause. By the r1 code the same exit 1 predates the fix wave (inferred, not run). — probe/main-vs-branch.txt (row Vtime '10:30 AM EST' and the ruling under the table); probe/branch.txt, probe/main.txt

### r1-review — code reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at c8bf8d7e (PR head): 1039 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests untouched after the tests commit 5959cddf: 0 removed or changed lines in abx/tests and stealth-check/t_abx.py on the branch's own commits, no merge commit; the tests commit's own change to the #283 test is ruled accepted in DECISIONS.md (r1 verifier) | pass | `r1-review/tests-untouched.txt` |

Findings:
- **R311-1** (should-fix) The branch fixes #312 and leaves it open. A date field whose parts the page hides all now exits 1 (`no part of <ref> has focus (typed "")`) before any text key, where main printed ok with the date unchanged; that is #312's Done-when. The PR body never names #312 and #312 is OPEN, so a later burn-down would work it again. — issue-312-state.txt (#312 OPEN; PR body mentions 312 zero times); ../r1-coder/probe/main-vs-branch.txt line 19 (Noedit date: main `ok -> 2027-01-02`, branch `error: no part of e4157 has focus (typed "")`, 3 of 3); abx/tests/test_type.py:548 test_field_whose_parts_all_hidden_fails_before_any_key

Nits:
- **R311-2** The read-back condition `not (now is not None and int(now) == int(digits[1]) if digits else typed.isalpha() and ...)` is correct only because a conditional expression binds looser than `and`; a reader has to work out the grouping. PARTS_JS rows are also read by position (`part[2]`, `shown[last][0]`), so the reader must remember the [aria-label, aria-valuenow, aria-valuetext] order from page.py. — abx/abx/cli.py:773-774 and 748-749 at c8bf8d7e (r1-review/code-diff.txt)
- **R311-3** The reflowed Date fields paragraph leaves one 157-character line; the lines around it wrap at 120. — skills/browser/SKILL.md:70: `text left empty). Check the value with `snapshot --all`. On such a field, `not clickable (covered by button "Show … picker …")` means the page laid the`
- **R311-4** `NUMBER_PARTS["Week"] = (1, 53)` adds a key to a module dict defined about 150 lines earlier, at import time, so a reader of the ChromeParts fake does not see Week's range where the other parts' ranges are. — abx/tests/test_type.py:565 at c8bf8d7e

### rvf1-coder — coder (review fix wave 1; folder rvf1-coder) round 1

gate: `{"gate": "pass", "stage": "07-review-fix", "round": 1, "role": "coder (review fix wave 1; folder rvf1-coder)", "failed_checks": [], "not_exercised": ["integration t_abx.py at this wave's head"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at deb7a843 (PR head before this wave): 1039 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| tests untouched after the tests commit 5959cddf: 0 removed or changed lines in abx/tests and stealth-check/t_abx.py on the branch's own commits, no merge commit; this wave changes nothing outside evidence/ | pass | `rvf1-coder/tests-untouched.txt` |
| #312's proof at the PR head, real Chrome (throwaway profile, CDP 9341, local edge-r2.html), 3 fresh loads each: `type <Noedit date ref> "02/16/2029" --clear` on a date field whose parts the page hides exits 1 with `error: no part of <ref> has focus (typed "")` and no `ok` on the branch (deb7a843); origin/main 72bf2f98 prints `ok`. The value stays 2027-01-02 on both | pass | `rvf1-coder/probe/noedit-main-vs-branch.txt` |
| integration t_abx.py at this wave's head | not-exercised | This wave changes evidence and the PR body only (tests-untouched.txt, last command). The code at deb7a843 equals 80e6c3ef, where the r2 verifier ran t_abx.py: 253 PASS, 0 FAIL, 11 not exercised (../r2-verifier/integration/integration.txt). |

Nits:
- **C311-rvf1-1** The Date fields paragraph names the errors `type` gives for a part that shows something else, too many parts and no value, but not the one an agent gets on a field whose parts the page hides: `error: no part of <ref> has focus (typed "")`. Its `snapshot --all` lists no spinbutton under the field. #312 suggested the wording `cannot type into <ref> (date field shows no part)`. — probe/noedit-branch.txt (each type's error line and the snapshot after it); skills/browser/SKILL.md:62-70

### rvf1-verifier — verifier (narrowed: review finding R311-1 and a regression run; folder rvf1-verifier) round 1

gate: `{"gate": "pass", "stage": "07-review-fix-verify", "round": 1, "role": "verifier (narrowed: review finding R311-1 and a regression run; folder rvf1-verifier)", "failed_checks": [], "not_exercised": ["integration t_abx.py at this wave's head"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R311-1 fixed: PR 406 body says `Closes #311. Closes #312.` and GitHub lists both in closingIssuesReferences ([311, 312]); the body names #312 three times and is 35 lines; #312 is OPEN, as expected until the merge closes it | pass | `rvf1-verifier/pr-312-state.txt` |
| R311-1 fixed: REPORT.md has the section 'A date field with every part hidden (#312)' and the rvf1-coder checks row for #312's proof, linking rvf1-coder/probe/noedit-main-vs-branch.txt | pass | `rvf1-verifier/../REPORT.md` |
| #312's proof re-run by the verifier at the PR head 3fbb5a66, real Chrome (throwaway profile, CDP 9341, local edge-r2.html), 3 fresh loads each: the branch exits 1 with `error: no part of <ref> has focus (typed "")` 3/3; origin/main 72bf2f98 prints ok 3/3; the value stays 2027-01-02 on both | pass | `rvf1-verifier/probe/noedit-main-vs-branch.txt` |
| full unit suite at 3fbb5a66: 1039 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| tests untouched after the tests commit 5959cddf: 76 added lines, 0 removed or changed, in abx/tests and stealth-check/t_abx.py on the branch's own commits; no merge commit; this review fix wave changes nothing outside evidence/ | pass | `rvf1-verifier/tests-untouched.txt` |
| integration t_abx.py at this wave's head | not-exercised | No browser behaviour changed in this wave: git diff deb7a843..HEAD outside evidence/ is empty, and outside evidence/ the code differs from 80e6c3ef (where the r2 verifier ran t_abx.py: 253 PASS, 0 FAIL, 11 not exercised, ../r2-verifier/integration/integration.txt) in nothing (tests-untouched.txt). The kickoff asks for integration only if browser behaviour changed. |

### r2-review — code reviewer round 2

gate: `{"gate": "fail", "stage": "07-review", "round": 2, "role": "code reviewer", "failed_checks": ["main-vs-branch regression, the reviewer's 9 cases x 3 fresh loads (throwaway Chrome CDP 9347/9348, local v311.html; main = git archive origin/main 72bf2f98): main is right more often on 2 cases, Vtime \"13:15\" and \"00:30\" (main ok with the value 3/3, branch exit 1 with the same value 3/3); see R311-r2-1"], "not_exercised": ["integration t_abx.py at the PR head"], "blocking": 1, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at fc75826e (PR head): 1039 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests untouched after the tests commit 5959cddf: 76 added lines, 0 removed or changed, in abx/tests and stealth-check/t_abx.py on the branch's own commits; no merge commit; the tests commit's own change to the #283 test is ruled accepted in DECISIONS.md (r1 verifier) | pass | `r2-review/tests-untouched.txt` |
| main-vs-branch regression, the reviewer's 9 cases x 3 fresh loads (throwaway Chrome CDP 9347/9348, local v311.html; main = git archive origin/main 72bf2f98): main is right more often on 2 cases, Vtime "13:15" and "00:30" (main ok with the value 3/3, branch exit 1 with the same value 3/3); see R311-r2-1 | fail | `r2-review/probe/main-vs-branch.txt` |
| integration t_abx.py at the PR head | not-exercised | Not run by this review: the code outside evidence/ is unchanged since 80e6c3ef, where the r2 verifier ran it (../r2-verifier/integration/integration.txt: 253 PASS, 0 FAIL, 11 not exercised). Screen locked during this review's probe (probe/screen-state.txt). |

Findings:
- **R311-r2-1** (blocking) A 24-hour time into a 12-hour field now exits 1 although Chrome set the value. Chrome takes "13" in the Hours part as 01 with PM, and "00" as 12 with AM, so the field holds 13:15 or 00:30. The read-back compares the Hours part's aria-valuenow (1, 12) with the typed number (13, 0) and fails: `error: the Hours part of e47 shows "01" after "13" was typed into it`. Main prints ok with the same value, 3 of 3 each. The same false error hits a datetime-local field: "02/16/2029 13:15" sets 2029-02-16T13:15 and exits 1 (main sets 202913-02-16T15:05 there, so that row is no regression). An agent that writes times in 24-hour form gets `error:` for a value that was set, and may retry or give up. The unit fake caps a 12-hour Hours part at 12 (`min(int(typed), high)`), so no unit test can see this. — r2-review/probe/main-vs-branch.txt rows Vtime '13:15' and '00:30' (main 3/3, branch 0/3) and Vwhen '02/16/2029 13:15'; raw transcripts probe/branch.txt (first `$ abx type e47 13:15 --clear` block: exit 1, then snapshot `InputTime "Vtime" = "13:15"`) and probe/main.txt line 144 and 4815

Nits:
- **R311-r2-2** `now` names two things in type_parts: in the typing loop it is the index of the part that has focus (`now, shown = await el.call(...)`, `at = now`), and five lines later in the read-back loop it is a part's aria-valuenow (`name, now, said = shown[at]`). A reader tracing `now` meets both in one screen. — abx/abx/cli.py:766 `now, shown = await el.call(parts[0], PARTS_JS)`, :769 `at = now`, :771 `name, now, said = shown[at]`
- **R311-r2-3** The gap between ArrowRight's keyup and the next digit's keydown is Tab.keys' 50-120 ms chord gap plus one PARTS_JS round trip, not a drawn flight: median 94.2 ms (min 59.0) against 187.8 ms for other flights. A hand moving from the arrow keys back to the digits takes longer than one between neighbouring keys. TELLS.md C6 fires only at sd < 5 ms and chord keys already go out 50-120 ms apart, so this is not a tell by the project's rule. — ../r2-verifier/probe/keygaps.txt (`flight after ArrowRight n= 86 min= 59.0 median= 94.2`, `flight other n=1548 median= 187.8`); abx/abx/page.py:1114-1117 Tab.keys

### c2-coder — coder (loop 6 fix wave after the second review; folder c2-coder) round 3

gate: `{"gate": "pass", "stage": "06-code", "round": 3, "role": "coder (loop 6 fix wave after the second review; folder c2-coder)", "failed_checks": [], "not_exercised": ["the merge dd4dee20's conflict resolution changes 3 test lines (test_type.py's hidden-parts test expects main's #312 error; t_abx.py's two #311 checks pass their names as text), listed in tests-untouched.txt and DECISIONS.md", "focus and frontmost checks in the integration run"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 15813bb0 (merge of origin/main aa8e74bc, then the fix): 1257 passed, exit 0. At the tests commit 2ab5436e alone: 6 failed, all new R311-r2-1 cases, each with the branch's real-Chrome error, 1251 passed (red.txt) | pass | `c2-coder/unit.txt` |
| integration t_abx.py at 15813bb0 (CDP 9343, web 8771), screen locked: 308 PASS, 0 FAIL, 20 not exercised, exit 0; main's #312 hiddendate and #228 chip checks pass after the merge | pass | `c2-coder/integration/integration.txt` |
| issue proof in t_abx.py, the two #311 checks (names now passed as text): month 03/2028 and datetime-local 02/16/2029 10:30 AM set with ok 3 of 3; "021620291030AM" exits 1 with an error line and no ok | pass | `c2-coder/integration/integration.txt` |
| R311-r2-1 and main-vs-branch regression, 16 texts x 3 fresh loads on v311.html (throwaway Chrome CDP 9342/9341; main = git archive origin/main aa8e74bc): "13:15" and "00:30" print ok with their value 3/3 on both trees; main is never right more often than the branch | pass | `c2-coder/probe/main-vs-branch.txt` |
| tests untouched after the tests commit 5959cddf, the branch's own commits (git log -p --first-parent --no-merges): 125 lines added, 0 removed or changed | pass | `c2-coder/tests-untouched.txt` |
| the merge dd4dee20's conflict resolution changes 3 test lines (test_type.py's hidden-parts test expects main's #312 error; t_abx.py's two #311 checks pass their names as text), listed in tests-untouched.txt and DECISIONS.md | not-exercised | A coder does not rule test changes: the next verifier rules these lines in DECISIONS.md (entry of 2026-12-26, c2 coder). |
| focus and frontmost checks in the integration run | not-exercised | screen locked: integration/screen-state.txt is com.apple.loginwindow; t_abx.py records 20 checks as NOT-EXERCISED |

Nits:
- **R311-c2-1** The docstring still says main and #283 print ok on the Noedit date field. Main has refused that field since #411, and the test now expects main's error. Changing the docstring would change one more test line. — c2-coder/tests-untouched.txt section 2
- **R311-c2-2** A time with no AM/PM keeps the field's AM/PM for an hour from 1 to 12: "12:30" from 07:05 sets 00:30 and prints ok on both trees. A text with no AM/PM names no AM/PM part to read back. — c2-coder/probe/main-vs-branch.txt row Vtime '12:30'

### r4-verifier — verifier (loop 6, narrowed round after the c2 coder fix wave) round 4

gate: `{"gate": "pass", "stage": "06-verify", "round": 4, "role": "verifier (loop 6, narrowed round after the c2 coder fix wave)", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 624209da (PR head; code equal to 15813bb0): 1257 passed, exit 0 | pass | `r4-verifier/unit.txt` |
| integration t_abx.py at 624209da (CDP 9344, web 8781-8790), screen locked: 308 PASS, 0 FAIL, 20 not exercised, exit 0; load average 3.70 4.16 5.64 at start | pass | `r4-verifier/integration/integration.txt` |
| issue proof, the two #311 t_abx.py checks: month 03/2028 and datetime-local 02/16/2029 10:30 AM set with ok 3 of 3; 021620291030AM exits 1 with an error line naming a part and no ok | pass | `r4-verifier/integration/integration.txt` |
| R311-r2-1 re-check on real Chrome (v311.html, throwaway Chrome CDP 9342): Vtime "13:15" and "00:30" print ok and set 13:15 and 00:30, 3 of 3, as main does; datetime-local "02/16/2029 13:15" and "02/16/2029 00:30" set their value with ok 3 of 3 (main sets 202913-02-16T15:05 and 202900-02-16T03:00); "00:30" from a PM time (Chrome sets 12:30) still exits 1 | pass | `r4-verifier/probe/main-vs-branch.txt` |
| main-vs-branch regression, 28 texts x 3 fresh loads (the c2 coder's 16 plus 12 on the fix wave's read-back: 12-hour texts across noon and midnight, a time with seconds, fields with no value, the month field); main = git archive origin/main aa8e74bc on CDP 9341, branch = git archive 624209da on CDP 9342: main is right more often on no case; all 4356 logged key events trusted on both trees | pass | `r4-verifier/probe/main-vs-branch.txt` |
| tests untouched: the branch's own commits after the tests commit 5959cddf add lines only; the merge dd4dee20 changes three test lines (the hidden-parts test's expected error, two t_abx.py check names passed as text), ruled accepted in DECISIONS.md by this verifier; ast check shows the renamed checks equal ALL_CHECKS[254]/[255] at f7c3f146 and unchanged bodies | pass | `r4-verifier/tests-untouched.txt` |
| focus and frontmost checks in the integration run | not-exercised | screen locked: integration/screen-state.txt is com.apple.loginwindow; t_abx.py records 20 checks as NOT-EXERCISED |

Nits:
- **R311-r4-1** The docstring says the 12-hour reading applies to "An Hours part with AM/PM", but the code applies `% 12` to every Hours part. On a 24-hour Hours part (no AM/PM part, pm false) a typed 0 matches a part showing 12 and a typed 1 matches 13, so a key Chrome dropped there would read back as set. Not reproduced: en-US Chrome shows 12-hour time fields, and Chrome shows the typed hour on a 24-hour part unless a key is lost. — abx/abx/cli.py at 624209da, the `pm = any(...)` line and the `fits =` expression below it

### r1-review2 — code reviewer (loop 6, round 1 after the c2 fix wave and the r4 verifier; folder r1-review2) round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code reviewer (loop 6, round 1 after the c2 fix wave and the r4 verifier; folder r1-review2)", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at the PR head 02266b26 (code equal to 624209da): 1257 passed, exit 0 | pass | `r1-review2/unit.txt` |
| tests untouched: the branch's own commits after the tests commit 5959cddf remove or change no test line (0 removed, 105 added); the merge dd4dee20 changes three test lines, ruled accepted in DECISIONS.md by the r4 verifier | pass | `r1-review2/tests-untouched.txt` |
| issue proof: the two #311 t_abx.py checks pass in the r4 verifier's integration run at 624209da (code unchanged at the PR head): month 03/2028 -> 2028-03 and datetime-local 02/16/2029 10:30 AM -> 2029-02-16T10:30 with ok 3 of 3; 021620291030AM exits 1 with an error naming a part; main-vs-branch has no case where main is right more often | pass | `r1-review2/proof-excerpt.txt` |
| focus and frontmost checks in the integration run | not-exercised | this reviewer ran no integration; the r4 run it cites had a locked screen (proof-excerpt.txt: bundleID com.apple.loginwindow) |

Nits:
- **R311-rv2-1** Since the merge of main's #312, this branch-added test asserts the same refusal as main's test_date_or_time_field_that_shows_no_part_is_refused_before_any_input (abx/tests/test_type.py:387-397), on one of main's four cases (date, --clear), with a weaker second assertion (no typed text, where main's asserts no Input.* event at all) and a docstring that still says main prints ok (R311-c2-1). It adds no coverage. — duplicate-test.txt
- **R311-rv2-2** REPORT.md's status still reads "c2 fix wave done, for the verifier", its Test changes section and the PR body still leave the merge's three test lines "for the next verifier to rule", and the Checks tables stop at c2-coder. The r4 verifier has since ruled them accepted in DECISIONS.md and passed the round (r4-verifier/verdict.json). — stale-report.txt

### r4-gatekeeper — gatekeeper (loop 6, after the r4 verifier and the r1-review2 code review; folder r4-gatekeeper) round 4

gate: `{"gate": "pass", "stage": "09-gatekeeper", "round": 4, "role": "gatekeeper (loop 6, after the r4 verifier and the r1-review2 code review; folder r4-gatekeeper)", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite after `git merge origin/main` (Already up to date; origin/main aa8e74bc, HEAD 0ca3bab7, code equal to 624209da): 1257 passed, exit 0 | pass | `r4-gatekeeper/rebased-tests.txt` |
| tests untouched at 0ca3bab7: the branch's own commits after the tests commit 5959cddf remove or change 0 test lines and add 105; the one merge dd4dee20 changes three test lines, ruled accepted in DECISIONS.md by the r4 verifier; the tests commit's change to a #283 test is ruled accepted by the r1 verifier | pass | `r4-gatekeeper/tests-untouched.txt` |
