# #412 `type` into a number field presses its text area, so the spin arrows never step the value first

Sections follow the rounds in order. The tables under Checks come from each round's `verdict.json`, printed by
`report.py`.

## What changed

`abx type` and `abx click` on a number or search field now press inside the field's text area. On main the press
went to a random point from 20 to 80 percent of the input's box. Chrome draws a number field's spin arrows inside
that box, so the press could land on the up arrow. The empty field then stepped to 1 before any key, `type` appended
150, and abx printed `ok` over a field that read 1150.

- `Tab.thumb` becomes `Tab.aim` (`abx/abx/page.py`). On a range it still returns the thumb (#346). On any other
  `<input>` (`INPUT_JS`) it reads the user-agent shadow tree with `DOM.describeNode` (depth -1, pierce) and returns
  the DIV with id `editing-view-port`, which shows the text. Chrome 159 draws a number field's arrows beside that
  DIV, at the right end of the box and at the left end in a right-to-left field, and a search field's clear button
  (`r1-coder/describe-fields.txt`). A press on the arrows steps an empty field to 1, and a press on the clear button
  empties the field (`r1-coder/press-buttons.txt`). A field without that DIV, such as a plain text field, keeps its
  own box.
- `click_node` draws its point from that box, so `click`, `type` and `hover` all aim at the text area. Every guard
  and hit test still judges the input.
- No CDP method is added; `DOM.describeNode` was already on the allowlist.
- `check_shop` in `stealth-check/t_abx.py` types the Maximum price without `--clear` again, as the issue's comment
  asks. The new `check_number_field` runs on `stealth-check/www/numberfield.html`.
- Docs: `DESIGN-abx.md`, `TELLS.md` C3 and `DECISIONS.md`.

## Proof

- **Red on main.** The tests commit `34d1b37c` adds `abx/tests/test_number_click.py`. On main's `page.py`, 41 of its
  125 cases fail, 39 with a press on a spin arrow and 2 on the clear button (`r1-coder/red.txt`). The #412
  integration checks fail on main's abx: in the final form of the check, 4 of the 6 `type` commands of 2 left `12`,
  and presses landed outside the text area (`r1-coder/red-integration-2.txt`; the first form, `red-integration.txt`,
  left `1150` in 3 of 12).
- **The issue's own case.** With the click point forced to the right tenth of where abx aims, `type <Maximum price>
  150` on `shop/index.html` left 1150 on main and 150 on the branch, 3 of 3 loads each (`r1-coder/main-vs-branch.txt`):
  `main shop/index.html [Maximum price] force=0.9,0.3 load=1: type e943 150 -> exit 0 line1=ok | after: - spinbutton
  "Maximum price" = "1150"`. The same run on the right-to-left Price field, forced to 0.25, gave 1150 on main and 150
  on the branch (`main-vs-branch-rtl.txt`).
- **Green on the branch.** The full integration run at `d0dea68e` gives `SUMMARY: 310 PASS, 0 FAIL, 20 not
  exercised, 1621 INFO; exit 0` (`r1-coder/integration.txt`; the line numbers are the full file's). Both #412
  checks pass (lines 201 and 202), as do the shop journey without `--clear` (line 216), the #346 range checks (lines
  198 to 200) and `PASS probe: no scroll without wheel (C7/C11) — []` (line 285). The full unit suite passes, 1382 tests (`r1-coder/unit.txt`).
- **The first full run.** At `db3ddad7` the run failed only `probe: no scroll without wheel (C7/C11)`, on
  numberfield.html (`r1-coder/integration-first.txt`). "150" and "boots socks" are wider than the 2em number fields'
  and the 4em search field's text areas (`r1-coder/text-widths.txt`, `describe-fields.txt`), so Chrome scrolled each
  field's text. Commit `d0dea68e` types 2 into the 2em fields and widens the search field to 7em; the probe then
  counts no such scroll on the page (`r1-coder/branch-number-check.txt`).
- **Tests after the tests commit.** Nothing under `abx/tests` changes. `d0dea68e` changes the first #412 check's name
  and `fields` list in `stealth-check/t_abx.py` and `#find`'s width in `www/numberfield.html`
  (`r1-coder/tests-untouched.txt`). The tests commit itself changes one existing line, the `--clear` in `check_shop`.
  `DECISIONS.md` (#412 entry) lists both for the r1 verifier's ruling.

## Verifier, round 1

The r1 verifier reran every check at `1a04ae0c` and tried to break the fix on local pages. Its own scripts and pages
are in `r1-verifier/` (`drive.py`, `force.py`, `v412*.html`).

- **Unit and integration.** 1382 unit tests pass (`r1-verifier/unit.txt`). The full integration run gives
  `SUMMARY: 310 PASS, 0 FAIL, 20 not exercised, 1621 INFO; exit 0` (`r1-verifier/integration.txt`); the 20 are the
  locked screen's.
- **The issue's case, main against the branch.** With the press forced to (0.9, 0.3) of the box abx aims at:
  `main shop/index.html [Maximum price] force=0.9,0.3 load=0: type e30 150 -> exit 0 line1='ok' … value='1150'`,
  3 of 3, and `branch … value='150'`, 3 of 3 (`r1-verifier/main-vs-branch.txt`).
- **The x sweep.** Main left 1150 at 0.75 and 0.8 of the input's width. The branch left 150 at every fraction from
  0.0 to 0.8 of the text area, the whole range `click_point` draws from. At 0.99 of the text area, past that range,
  it pressed the up arrow once (`r1-verifier/sweep.txt`).
- **Red on main.** The refitted #412 checks fail on main's abx code: Price read `12` in load 2, and 5 of 12 presses
  lay outside the text area (`r1-verifier/red-number-check-main.txt`). `test_number_click.py` gives
  `41 failed, 84 passed` on main's `page.py` (`r1-verifier/unit-red-main.txt`).
- **Paths the tests miss.** On 16 more cases the branch never did worse than main (`r1-verifier/extra-paths.txt`).
  Main printed `ok` over a wrong value on a CSS right-to-left field, a 30 px font field, a padded field and number
  fields in a same-origin and a cross-origin iframe (`1150` each), and over an empty datalist field after typing
  `ap`. The branch typed each one right.
- **Tells.** No CDP method is added and `test_allowlist.py` is unchanged. Every probe-wide check passes, among them
  "no untrusted input", "every mousedown preceded by >=10 moves" and "no scroll without wheel (C7/C11)".
- **Test changes.** The `--clear` dropped from `check_shop` and the refit in `d0dea68e` are ruled accepted in
  `DECISIONS.md`.
- **Should-fix V412-1.** A number field 10 px wide has a text area of no width, and the branch still presses an
  arrow: `type 7` printed `ok` and left 17 in 6 of 12 loads, with the same x in every load. Main left 17 in 5 of 12.
- **Nit V412-N1.** When a container clips away a number field's text area and shows only its arrows, the branch
  exits 1 with `covered by label`. The error is right; the reason names the label instead of the clipping.

## Coder fix wave rf1

The fix wave answers the r1 verifier's should-fix (V412-1). Evidence is in `rf1-coder/`.

- **The defect.** A number field 10 px wide on `v412.html` keeps a text area 0 px wide, and its arrows start at the
  same x (`rf1-coder/describe-tiny.txt`): `DIV 1748 ['id', 'editing-view-port']  [116.8, 320.6, 0.0, 15.5]` and
  `DIV 1749 ['pseudo', '-webkit-inner-spin-button', 'id', 'spin']  [116.8, 320.6, 15.0, 15.5]`. At the r1 head every
  press stepped the field before any key, and `type 7` printed `ok` over 17 in 6 of 12 loads and 07 in 6
  (`rf1-coder/repro-before.txt`).
- **The fix.** `Tab.aim` takes `press` from `click_node`. For a press on an `<input>` whose text area has no width it
  raises `NotClickable("no room for text beside its buttons")` before any input. A hover still moves over the field,
  and a range's thumb is aimed at as before. The tests commit `974c95a2` adds four tests, with added lines only; the
  two refusal tests fail on the r1 code (`rf1-coder/red.txt`: `6 failed, 6 passed`). The unit suite passes, 1394
  tests (`rf1-coder/unit.txt`).
- **Real Chrome, branch.** `branch v412.html [Tiny number] force=None load=0: type e1841 7 -> exit 1 line1='error:
  not clickable (no room for text beside its buttons)' 0.3s | after: value=None | LOG || LOG`: 15 of 15 for `type`
  and 3 of 3 for `click`, with no event in the page's log. `hover` prints `ok` in 3 of 3. The 18 px field, whose
  text area is 3 px wide, takes `type 7` in 3 of 3, and the shop's Maximum price leaves 150 in 9 of 9
  (`rf1-coder/repro-after-branch.txt`).
- **Real Chrome, main.** `type 7` on the same field printed `ok` in 12 of 12, each after `input tiny type=none`
  before any key, and left 17 in 7 loads and 07 in 5. `click` stepped it to 1 or 0 in 3 of 3
  (`rf1-coder/repro-after-main.txt`).
- **Ranges.** A range whose thumb is 0 by 0 px keeps 30 after `click` on main and on the branch, 3 of 3 each
  (`rf1-coder/range-zero-thumb.txt`). A refusal for every aimed part with no size would have refused that click.
- **Not run.** The full `t_abx.py` run was left to the r2 verifier, which ran it at `b7321c81` (below).

## Verifier, round 2

The r2 verifier rechecked the fix wave at `b7321c81`; the fix itself is `d1f142c4`. Evidence is in `r2-verifier/`.

- **Unit and integration.** 1394 unit tests pass (`r2-verifier/unit.txt`). The full `t_abx.py` run gives `SUMMARY:
  310 PASS, 0 FAIL, 20 not exercised, 1621 INFO; exit 0` (`r2-verifier/integration.txt`); the 20 are the locked
  screen's. Both #412 checks pass (lines 201 and 202 of the full file), as does the shop journey without `--clear`
  (line 216).
- **The 10 px field (V412-1).** On real Chrome 159 the branch refuses `type <Tiny number> 7` in 15 of 15 loads and
  `click` in 3 of 3, with `error: not clickable (no room for text beside its buttons)` and no mousedown, focus or
  input event on the page. `hover` prints `ok` in 3 of 3. The 18 px field, whose text area is 3 px wide, takes
  `type 7` in 3 of 3 (`r2-verifier/repro-branch.txt`).
- **Main against the branch.** On the 10 px field main printed `ok` over 17 or 07 in 15 of 15 loads, each after an
  arrow stepped the value before any key. With the press forced to (0.9, 0.3), the shop's Maximum price read 1150 on
  main and 150 on the branch, 3 of 3 each (`r2-verifier/repro-main.txt`, `repro-branch.txt`).
- **Tests.** The fix wave adds 55 test lines and changes none (`r2-verifier/tests-untouched.txt`). They fail 6 of 137
  on the r1 code (`r2-verifier/red-r1-code.txt`).
- **Nit R2V-N1.** The refusal also covers a search field 14 px wide that holds a value: the branch refuses `type
  <Narrow search> x` in 3 of 3 loads and keeps `boots`.

## Review, round 1

The r1 reviewer read the whole diff at `d85359c7` and reported no blocking finding (`r1-review/verdict.json`). The
unit suite passes, 1394 tests (`r1-review/unit.txt`), and `DECISIONS.md` rules on every test line changed after the
tests commit (`r1-review/tests-diff.txt`).

- **Should-fix RV412-1.** `text_areas` in `t_abx.py` repeated `thumb_boxes` with only the shadow-tree id changed.
- **Should-fix RV412-2.** This report and the PR body still listed the full `t_abx.py` run at the fix wave as not
  exercised after the r2 verifier ran it.
- **Nits.** `Tab.aim` asks the page two questions on every node that is not a range (RV412-N1). One sentence under
  What changed in the PR body describes Chrome (RV412-N2).

## Coder fix wave rvf1

The fix wave answers the r1 review's two should-fix findings. Evidence is in `rvf1-coder/`.

- **One helper.** `shadow_boxes(url_part, part_id)` replaces `thumb_boxes` and `text_areas` in `t_abx.py` (commit
  `48d5fac2`). `check_range_thumb` passes `"thumb"`, and `check_number_field` passes `"editing-view-port"`.
  `abx/tests/test_it_proxy.py` called `thumb_boxes` by name, so its test now calls `t.shadow_boxes("probe.html",
  "thumb")` with the same assertions. The old line fails on the new `t_abx.py` with `AttributeError: module
  't_abx_under_test' has no attribute 'thumb_boxes'` (`rvf1-coder/test-it-proxy.txt`).
- **Same boxes on real Chrome.** The two old helpers, from `1093bc28`, and `shadow_boxes` return equal boxes on two
  loads each of `rangethumb.html` and `numberfield.html`: `SUMMARY: 8 of 8 pairs equal` (`rvf1-coder/equiv.txt`).
  The two checks that call the helper pass alone: `SUMMARY: 5 PASS, 0 FAIL, 0 not exercised, 2 INFO; exit 0`
  (`rvf1-coder/only-checks.txt`). The unit suite passes, 1394 tests (`rvf1-coder/unit.txt`).
- **Changed test lines.** The helper's definition, `text_areas` (from the tests commit), the two calls and lines 90
  and 91 of `test_it_proxy.py` change (`rvf1-coder/tests-diff.txt`). `DECISIONS.md` lists them for the next
  verifier's ruling.
- **This report.** The stale not-exercised line about the fix wave's full `t_abx.py` run is gone, the three sections
  above are new, and `report.py` regenerated the tables. The PR body's Verification cites
  `r2-verifier/integration.txt`, and its sentence about Chrome moved from What changed to Why
  (`rvf1-coder/report-check.txt`).
- **Not run.** The full `t_abx.py` run and the ruling on the changed test lines are the next verifier's.

## Verifier, round 3

The rvf1 verifier rechecked the r1 review's two findings at `ed677ad6`. Evidence is in `rvf1-verifier/`.

- **RV412-1 fixed.** With docstrings removed, `shadow_boxes` has the same syntax tree as `thumb_boxes` and as
  `text_areas` after renaming their locals and replacing the id literal with `part_id`: "SUMMARY: both identical". A
  negative control that keeps the `"thumb"` literal prints "SUMMARY: DIFFERENT" (`rvf1-verifier/helper-identity.txt`).
- **RV412-2 fixed.** The tables below match `report.py`, the stale not-exercised line is gone, and the PR body links
  `r2-verifier/integration.txt` (`rvf1-verifier/report-check.txt`, `pr-body-check.txt`).
- **Unit and integration.** 1394 unit tests pass (`rvf1-verifier/unit.txt`). The full `t_abx.py` run gives "SUMMARY:
  310 PASS, 0 FAIL, 20 not exercised, 1621 INFO; exit 0" (`rvf1-verifier/integration.txt`). The 20 are from the
  locked screen. The three #346 range checks and the two #412 checks call `shadow_boxes` and pass.
- **Changed test lines.** `DECISIONS.md` rules them accepted ("Ruling: the #412 fix wave rvf1 merges `thumb_boxes`
  and `text_areas` into `shadow_boxes`").

## Review, round 2

The r2 reviewer read the whole diff at `83dd9a9f` and reported no blocking or should-fix finding
(`r2-review/verdict.json`). The unit suite passes, 1394 tests (`r2-review/unit.txt`). Every test line changed after
the tests commit is ruled in `DECISIONS.md` (`r2-review/tests-diff.txt`). The shipped code has not changed since
`b7321c81`, where the forced press left 1150 on main and 150 on the branch, 3 of 3 each (`r2-review/scope.txt`). On
Chrome 159, text, email and password fields have no `editing-view-port`, so they keep their whole box
(`r2-review/plain-text-tree.txt`).

- **Nits.** The unit fake answers abx's page question by its JS text (RV2-N1). One PR-body phrase about `hover` was
  vague (RV2-N2); the PR body now says `hover` still moves over the field.

## Gatekeeper

Evidence is in `gatekeeper/`.

- **Gates.** `gate.py` passes every verdict; the last verifier (`rvf1-verifier`) and the last reviewer (`r2-review`)
  gate `pass` with no blocking finding and no failed check (`gatekeeper/gates.txt`).
- **Spot checks.** `rvf1-verifier/helper-identity.txt` prints "SUMMARY: both identical" and, for its negative
  control, "SUMMARY: DIFFERENT". The raw `rvf1-verifier/integration.txt` ends "SUMMARY: 310 PASS, 0 FAIL, 20 not
  exercised, 1621 INFO; exit 0", with both #412 checks on lines 201 and 202 and the shop journey on line 216.
  `r2-review/scope.txt` quotes `main shop/index.html [Maximum price] force=0.9,0.3 load=0: type e3055 150 -> exit 0
  line1='ok' 2.3s | after: value='1150'` and `branch … load=0: type e3049 150 -> exit 0 line1='ok' 2.1s | after:
  value='150'`.
- **Test changes.** The branch has no merge commit. `d0dea68e` and `48d5fac2` change test lines, and the tests
  commit changes `check_shop`'s `--clear` line; `DECISIONS.md` rules each one accepted (lines 6185 and 6255).
  `974c95a2` adds lines only. `test_allowlist.py` matches `origin/main` (`gatekeeper/tests-diff.txt`).
- **After `git merge origin/main`.** Git printed "Already up to date." (`origin/main` `1c372381` is in the branch).
  The unit suite passes, "1394 passed in 57.16s" (`gatekeeper/rebased-tests.txt`).

## Deferred

Nothing. All three should-fix findings (V412-1, RV412-1, RV412-2) are fixed and re-verified, and the only
not-exercised item is the focus checks the locked screen forces.

A defect main already has, found by the rf1 coder, is filed as #492: `click` on a range whose thumb has no size sets
the slider to 0 and prints `ok`, on main and on this branch alike (`rf1-coder/range-zero-thumb.txt`).

## Decisions made without you

- The integration check reaches the arrows through abx's own random point on 2em fields, and checks that each press
  lies inside the text area. The issue asked for a check with a forced click point; forcing it replaces
  `human.click_point` inside abx, which a refactor could turn into a no-op. The forced run is kept as evidence.
- The fix aims at the text area of every `<input>` that has one, so a search field's clear button is covered too.
- A press on a field whose text area has no width is refused. Pressing the field's border and padding beside the
  arrows was considered and not built (`DECISIONS.md`, "A press on a field whose text area has no width is refused").
- `abx/tests/test_it_proxy.py` calls the merged helper by its new name, `shadow_boxes`. Keeping `thumb_boxes` as a
  second name for it was considered and not done (`DECISIONS.md`, "The #412 checks read a range's thumb and a
  field's text area with one helper").
- The r1 verifier proposed a follow-up issue for V412-1. The gatekeeper did not file it, because fix wave rf1
  fixed V412-1 and the r2 verifier proved the fix (`r2-verifier/repro-branch.txt`).

## Not exercised

- Focus and frontmost checks: the screen was locked during every run (`r1-coder/screen-state.txt`,
  `com.apple.loginwindow`); `t_abx.py` reports 20 NOT-EXERCISED lines, each `screen locked`.

## Nits

- The unit test's search layout is the 4em Find field of the tests commit; the page's field is 7em since `d0dea68e`.
- Two lines of `test_number_click.py` run to 123 characters.
- abx refuses to click or type into a field whose text area has no width (RF412-N1). Main typed into it after
  stepping it with an arrow, leaving 17 or 07 (`rf1-coder/repro-after-main.txt`).
- The refusal also covers a search field 14 px wide that holds a value (R2V-N1). Main printed `ok` there in 3 of 3
  loads: it appended in 2 and left `x` after a press on the clear button in 1 (`r2-verifier/repro-main.txt`).
- `Tab.aim` runs `RANGE_JS` and then `INPUT_JS` on every node that is not a range. One script that returns the part
  id would remove `INPUT_JS` (RV412-N1).
- The two checks' `inside()` helpers differ only in the key they read, `"thumb"` or `"area"` (RVF1-N1).
- When a container clips away a number field's text area and shows only its arrows, the branch's refusal names
  the label, `covered by label`, instead of the clipping (V412-N1).
- The unit fake in `test_number_click.py` answers abx's page question by the text of `INPUT_JS`, so a refactor
  that keeps every press in place would fail it (RV2-N1).

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration: focus and frontmost checks in that run"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at d0dea68e: cd abx && uv run pytest -q -n 12 (1382 passed) | pass | `r1-coder/unit.txt` |
| integration: full stealth-check/t_abx.py at d0dea68e, CDP 9335, web 8771 (310 PASS, 0 FAIL, 20 not exercised, exit 0) | pass | `r1-coder/integration.txt` |
| integration: focus and frontmost checks in that run | not-exercised | screen locked: screen-state.txt shows frontmost com.apple.loginwindow; integration.txt has 20 NOT-EXERCISED lines, each 'screen locked' |
| tests diff after the tests commit 34d1b37c saved: abx/tests unchanged; d0dea68e changes check_number_field's first check name and fields list and www/numberfield.html (#find 4em -> 7em), listed in DECISIONS.md for the r1 verifier's ruling; no merge commits | pass | `r1-coder/tests-untouched.txt` |
| issue's proof: type <Maximum price> 150 on shop/index.html with the click point forced to (0.9, 0.3): main 1150 in 3 of 3 loads, branch 150 in 3 of 3 | pass | `r1-coder/main-vs-branch.txt` |
| issue's proof: both #412 checks pass on the branch (d0dea68e) with no scroll without wheel on numberfield.html, and fail on main's abx with the same checks | pass | `r1-coder/branch-number-check.txt` |
| main-vs-branch regression run: right-to-left Price forced to (0.25, 0.3): main 1150 in 3 of 3, branch 150 in 3 of 3 | pass | `r1-coder/main-vs-branch-rtl.txt` |
| new unit tests red on main's page.py at the tests commit: 41 of 125 fail, each with a press on a spin arrow (39) or the clear button (2) | pass | `r1-coder/red.txt` |

Nits:
- **C412-N1** The test's search layout is the 4em Find field as the tests commit laid it out (describe-fields.txt); the page's Find field is 7em since d0dea68e. The geometry is still a real Chrome 159 layout of a search field. — describe-fields.txt (input 2595, box 53.3 px wide); text-widths.txt (find 93.3281px)
- **C412-N2** Two lines of the tests commit run to 123 characters; the file's neighbours mostly stop at 120. — awk 'length > 120' over the file

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration: focus and frontmost checks in that run"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 1a04ae0c: cd abx && uv run pytest -q -n 12 (1382 passed, exit 0) | pass | `r1-verifier/unit.txt` |
| integration: full stealth-check/t_abx.py at 1a04ae0c, CDP 9335, web 8771 (310 PASS, 0 FAIL, 20 not exercised, exit 0); both #412 checks, the shop journey without --clear, and every probe-wide check pass | pass | `r1-verifier/integration.txt` |
| integration: focus and frontmost checks in that run | not-exercised | screen locked: screen-state.txt shows frontmost com.apple.loginwindow; the run's 20 not-exercised lines each say screen locked |
| tests-untouched diff after the tests commit 34d1b37c: abx/tests unchanged, test_allowlist.py unchanged against main, no merge commits; d0dea68e's changed lines in check_number_field and numberfield.html and the tests commit's --clear line in check_shop ruled accepted in DECISIONS.md | pass | `r1-verifier/tests-untouched.txt` |
| issue's proof: type <Maximum price> 150 on shop/index.html with the click point forced to (0.9, 0.3) of the aimed box: main 1150 in 3 of 3 loads with ok, branch 150 in 3 of 3; with abx's own point 150 in 6 of 6 on both | pass | `r1-verifier/main-vs-branch.txt` |
| issue's proof: the #412 t_abx.py checks fail on main's abx code (Price read 12 in load 2; 5 of 12 presses outside the text area) and pass on the branch | pass | `r1-verifier/red-number-check-main.txt` |
| issue's proof: test_number_click.py fails on main's page.py (41 of 125) and passes on the branch | pass | `r1-verifier/unit-red-main.txt` |
| main-vs-branch regression run: forced x sweep 0.0-0.99 on the shop field (main 1150 at 0.75 and 0.8, branch 150 at every fraction abx can draw), and 16 extra cases (no-spin, CSS rtl, clipped, large font, padded, same-origin and cross-origin iframe number fields, datalist, password, email, search, hover, click, arrows-only, 10 px and 18 px fields): the branch never does worse than main | pass | `r1-verifier/extra-paths.txt` |

Findings:
- **V412-1** (should-fix) A number field narrower than its spin arrows (width:10px, so editing-view-port has no width) still gets its press on an arrow: `type <Tiny number> 7` printed ok and left 17 in 6 of 12 loads on the branch, and the x of the press was the same in every load. Main left 17 in 5 of 12 loads on the same reproduction, so the branch does no worse (not class a). The field shows no digit at all, so no real page is likely to have it; it is the issue's defect on a layout the fix does not reach. Classed should-fix, not blocking: main has it at the same rate, and DECISIONS precedent files defects main already has outside the PR. — extra-paths.txt (tiny and tiny12 blocks: branch 'force=None load=0: type e6213 7 -> exit 0 line1='ok' ... value='17' | LOG down tiny fx=0.179 ... input tiny type=none val="1"'; counts main 5x17/7x7, branch 6x17/6x7)

Nits:
- **V412-N1** On a number field whose container clips away its text area and shows only the arrows, the branch exits 1 with `error: not clickable (covered by label)` (main printed ok and left 17 or 07). The error is right, but its reason names the label when the text area is clipped by its container. — extra-paths.txt (spinonly block)

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["integration: full stealth-check/t_abx.py at the fix"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at the fix commit d1f142c4 with this round's doc edits: cd abx && uv run pytest -q -n 12 (1394 passed, exit 0) | pass | `rf1-coder/unit.txt` |
| this round's added tests fail on the r1 code and pass on the fix: the click and type refusal tests fail (6 of 12, 'DID NOT RAISE'), the hover and 3 px text area tests pass on both; test_number_click.py 137 passed after the fix (unit.txt) | pass | `rf1-coder/red.txt` |
| tests-untouched diff for this round, 6469c55e..HEAD: abx/tests/test_number_click.py 55 lines added, 0 removed or changed, stealth-check/t_abx.py untouched, no merge commits | pass | `rf1-coder/tests-untouched.txt` |
| issue's proof, branch side, at d1f142c4: type <Maximum price> 150 on shop/index.html leaves 150 with ok, 3 of 3 with the point forced to (0.9, 0.3) and 6 of 6 with abx's own point | pass | `rf1-coder/repro-after-branch.txt` |
| main-vs-branch regression run on the 10 px field (V412-1), branch file repro-after-branch.txt: main's type 7 pressed an arrow before any key in 12 of 12 and printed ok over 17 (7) or 07 (5), main's click stepped it to 1 or 0 in 3 of 3; the branch's type exits 1 in 15 of 15 and its click in 3 of 3 with 'error: not clickable (no room for text beside its buttons)' and no event on the page; hover prints ok in 3 of 3 on both; the 18 px field (3 px text area) takes type 7 in 3 of 3 | pass | `rf1-coder/repro-after-main.txt` |
| main-vs-branch regression run on ranges whose thumb has no size: the same results on both, a 0x0 thumb keeps 30 in 3 of 3 and an unsized appearance:none thumb goes to 0 in 3 of 3 (a defect main already has) | pass | `rf1-coder/range-zero-thumb.txt` |
| integration: full stealth-check/t_abx.py at the fix | not-exercised | the kickoff leaves the full t_abx.py run to the verifier after this round; screen locked at this round's start (screen-state.txt, com.apple.loginwindow) |

Nits:
- **RF412-N1** The fix refuses the press: abx can no longer click or type into a field whose text area has no width. On main the same type printed ok over 17 or 07 in every load (repro-after-main.txt). The field's border and padding (4 px on the left, 3 px above and below) would take a press that steps nothing; DECISIONS.md records why that path was not built and how to undo. — describe-tiny.txt

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["integration: focus and frontmost checks in that run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at b7321c81: cd abx && uv run pytest -q -n 12 (1394 passed, exit 0) | pass | `r2-verifier/unit.txt` |
| integration: full stealth-check/t_abx.py at b7321c81, CDP 9335, web 8771 (310 PASS, 0 FAIL, 20 not exercised, exit 0); both #412 numberfield.html checks and the shop journey without --clear pass | pass | `r2-verifier/integration.txt` |
| integration: focus and frontmost checks in that run | not-exercised | screen locked: screen-state.txt shows frontmost com.apple.loginwindow (loadavg.txt 5.92 6.77 7.28); all 20 not-exercised lines say screen locked |
| tests-untouched for the fix wave 6469c55e..HEAD: test_number_click.py 55 lines added, 0 removed or changed; t_abx.py untouched; no merge commits since the tests commit 34d1b37c; test_allowlist.py unchanged against origin/main. No ruling needed | pass | `r2-verifier/tests-untouched.txt` |
| V412-1 fixed on real Chrome 159 (v412.html, 10 px number field): branch `type <Tiny number> 7` exits 1 with 'error: not clickable (no room for text beside its buttons)' in 15 of 15 loads, `click` in 3 of 3, with no mousedown, focus or input event on the page; `hover` ok 3 of 3; the 18 px field (3 px text area) takes `type 7` as 7 in 3 of 3 | pass | `r2-verifier/repro-branch.txt` |
| fix wave's added tests fail before the fix: HEAD's test_number_click.py on the r1 code (6469c55e) fails 6 (5 click refusal seeds and the type refusal, DID NOT RAISE), 131 pass | pass | `r2-verifier/red-r1-code.txt` |
| issue's proof: `type <Maximum price> 150` on shop/index.html with the point forced to (0.9, 0.3) of the aimed box: main 1150 with ok in 3 of 3 (repro-main.txt), branch 150 in 3 of 3; abx's own point 150 in 6 of 6 on both | pass | `r2-verifier/repro-branch.txt` |
| main-vs-branch regression run, same driver and pages, fresh throwaway Chromes (main 9340, branch 9341): Tiny number type (main ok over 17 or 07 in 15 of 15, the arrow stepped the value before any key; branch refuses 15 of 15), click (main ok and stepped to 1, 3 of 3; branch refuses), hover (ok on both), Tiny2 18 px (main 17 in 2 of 3; branch 7 in 3 of 3), shop forced and unforced, and four new narrow fields on v412r2.html (narrow search with a value, 6 px no-spin number, 10 px number holding 5, 6 px text field). The branch is never worse except as nit R2V-N1 records | pass | `r2-verifier/repro-main.txt` |

Nits:
- **R2V-N1** The refusal also covers a search field 14 px wide that holds a value: the branch refuses `type <Narrow search> x` in 3 of 3 loads, value kept 'boots', no event. Main printed ok in 3 of 3: twice its press landed left of the clear button and it appended ('bootsx'), once it pressed the clear button and left 'x' with ok (an empty-before-type input event, class (b) on main). Not class (a): main's run of this reproduction includes a silent wrong result, and the branch's refusal is honest and is the recorded decision (DECISIONS.md, 'A press on a field whose text area has no width is refused'; RF412-N1). The DESIGN and SKILL.md text ('a field too narrow to show any text beside the buttons') covers it. Pressing the padding beside the buttons would recover main's good loads. — repro-main.txt and repro-branch.txt, r2edge blocks: main 'type e4791 x -> exit 0 line1='ok' ... value='x' | LOG down nsrch fx=0.323 ... input nsrch type=none val=""'; branch 'type e4794 x -> exit 1 line1='error: not clickable (no room for text beside its buttons)' ... value='boots' | LOG'

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 2, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at d85359c7: cd abx && uv run pytest -q -n 12 (1394 passed, exit 0) | pass | `r1-review/unit.txt` |
| tests-untouched at d85359c7: test_allowlist.py unchanged against origin/main 1c372381; no merge commits after the tests commit 34d1b37c; removed test lines after it are only d0dea68e's refit of check_number_field and numberfield.html, and the one removed line against main is check_shop's --clear, both ruled accepted in DECISIONS.md (r1 verifier ruling); 974c95a2 adds lines only | pass | `r1-review/tests-diff.txt` |

Findings:
- **RV412-1** (should-fix) text_areas is thumb_boxes with the shadow-tree id changed from "thumb" to "editing-view-port" and two local names renamed; the diff of the two bodies differs only in the docstring, the generator's name and that id string. 28 added lines that a reader must compare by eye to see they do the same thing, and a later fix to one (e.g. the StopIteration when the tab is missing) will not reach the other. — tests-diff.txt, section 'diff of text_areas against thumb_boxes': '<         if host and attrs.get("id") == "thumb":' vs '>         if host and attrs.get("id") == "editing-view-port":', the other hunks are names only
- **RV412-2** (should-fix) REPORT.md still lists 'The full t_abx.py run at the fix wave's commit d1f142c4: the next verifier runs it' under Not exercised and has no r2 verifier section, and the PR body's Verification cites only the full t_abx.py run at 1a04ae0c, which predates the refusal code in d1f142c4. The r2 verifier ran it at b7321c81 (310 PASS, 0 FAIL, 20 not exercised, both #412 checks and the shop journey PASS). A reader of either sees the shipped code as not integration-tested when it was. — REPORT.md:122 '- The full `t_abx.py` run at the fix wave's commit `d1f142c4`: the next verifier runs it.'; r2-verifier/integration.txt line 1 '# r2 verifier: full t_abx.py at b7321c8155fa…' and 'SUMMARY: 310 PASS, 0 FAIL, 20 not exercised, 1621 INFO; exit 0'

Nits:
- **RV412-N1** Tab.aim asks the page two questions (RANGE_JS, then INPUT_JS) on every node that is not a range, so every click on a link or button now pays one more Runtime.callFunctionOn (the cost DECISIONS.md names), and the refusal's scope is spelled as part != "thumb". One JS returning the part id ('thumb', 'editing-view-port' or '') would delete INPUT_JS, the elif, and make the guard read part == "editing-view-port". Left as a nit: the unit fakes answer by the JS text (test_number_click.py:38 'INPUT_JS: True', test_range_click.py:51), so the change rewrites test lines and needs a ruling, which costs more than the round trip. — page.py:1061 'if await self.call(backend_id, RANGE_JS):', :1063 'elif await self.call(backend_id, INPUT_JS):', :1069 'if press and part != "thumb" and aimed != backend_id …'
- **RV412-N2** 'Chrome 159 draws a number field's arrows (left end when right-to-left) and a search field's clear button beside it.' describes Chrome, not a change; it belongs under Why. — gh pr view 491 body

### rvf1-coder — coder round 3

gate: `{"gate": "pass", "stage": "06-code", "round": 3, "role": "coder", "failed_checks": [], "not_exercised": ["ruling on this round's changed test lines", "integration: full stealth-check/t_abx.py at this round's commit"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on this round's code (run on the working tree that became 48d5fac2): cd abx && uv run pytest -q -n 12 (1394 passed, exit 0) | pass | `rvf1-coder/unit.txt` |
| tests diff for this round, 1093bc28..48d5fac2: 37 removed or changed lines, in t_abx.py (thumb_boxes becomes shadow_boxes, text_areas removed, the calls in check_range_thumb and check_number_field) and test_it_proxy.py lines 90 and 91 (the test's name and its call); test_allowlist.py unchanged against origin/main; no merge commits since the tests commit 34d1b37c; DECISIONS.md lists every changed line for the next verifier's ruling | pass | `rvf1-coder/tests-diff.txt` |
| ruling on this round's changed test lines | not-exercised | a coder never rules; DECISIONS.md, 'The #412 checks read a range's thumb and a field's text area with one helper', lists the lines for the next verifier |
| main-vs-branch regression run for RV412-1: HEAD 1093bc28's thumb_boxes and text_areas against this round's shadow_boxes on one throwaway Chrome (CDP 9341, server.py on 8790), two loads each of rangethumb.html and numberfield.html, both part ids on both pages: 8 of 8 pairs equal, exit 0 | pass | `rvf1-coder/equiv.txt` |
| integration, the two checks that call shadow_boxes: t_abx.py --only check_range_thumb,check_number_field on this round's code, CDP 9335, web 8771 (5 PASS, 0 FAIL, 0 not exercised, exit 0) | pass | `rvf1-coder/only-checks.txt` |
| integration: full stealth-check/t_abx.py at this round's commit | not-exercised | the kickoff leaves the full t_abx.py run to the verifier after this round; screen locked at this round's start (screen-state.txt, com.apple.loginwindow; loadavg.txt) |

Nits:
- **RVF1-N1** The two checks' inside() helpers differ only in the key they read, r["thumb"] against r["area"]. Merging them changes more existing test lines, so this round leaves them. — t_abx.py: '(x, y, tr), (bx, by, bw, bh) = (r["downs"] or [[None] * 3])[0], r["thumb"] or [0, 0, 0, 0]' in check_range_thumb; the same line with r["area"] in check_number_field

### rvf1-verifier — verifier round 3

gate: `{"gate": "pass", "stage": "06-verify", "round": 3, "role": "verifier", "failed_checks": [], "not_exercised": ["integration: focus and frontmost checks in that run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| RV412-1 fixed: shadow_boxes at ed677ad6 has the same syntax tree as thumb_boxes and as text_areas at 1093bc28 after renaming locals and replacing the id literal with part_id (both identical; a negative control that keeps the 'thumb' literal reports DIFFERENT); no reference to thumb_boxes or text_areas is left in abx/, stealth-check/, skills/ or the design docs; both call sites pass their id | pass | `rvf1-verifier/helper-identity.txt` |
| RV412-2 fixed: REPORT.md tables from '### r1-coder' on equal report.py's output; the stale 'next verifier runs it' line is gone from Not exercised (it survives only inside the quoted RV412-2 finding); REPORT.md has Verifier round 2, Review round 1 and Coder fix wave rvf1 sections | pass | `rvf1-verifier/report-check.txt` |
| RV412-2 fixed, PR body: PR 491 at ed677ad6, ready (not draft), 40 lines, headings Why/What changed/Scope/Tradeoffs/Blast Radius/Verification; Verification cites the full t_abx.py run at b7321c81 with a link to r2-verifier/integration.txt and links REPORT.md; it no longer cites 1a04ae0c | pass | `rvf1-verifier/pr-body-check.txt` |
| unit suite at ed677ad6: cd abx && uv run pytest -q -n 12 (1394 passed, exit 0) | pass | `rvf1-verifier/unit.txt` |
| integration: full stealth-check/t_abx.py at ed677ad6, CDP 9335, web 8771 (310 PASS, 0 FAIL, 20 not exercised, exit 0); the three #346 range checks and the two #412 numberfield.html checks, both calling shadow_boxes, pass (lines 198-202), as does the shop journey (216-219) | pass | `rvf1-verifier/integration.txt` |
| integration: focus and frontmost checks in that run | not-exercised | screen locked: screen-state.txt shows frontmost com.apple.loginwindow (loadavg.txt 5.31 5.18 5.42); all 20 NOT-EXERCISED lines in integration.txt say screen locked |
| tests-untouched for the fix wave 1093bc28..ed677ad6: t_abx.py 12 added / 40 removed and test_it_proxy.py lines 90-91 changed, all the helper merge; no merge commits since the tests commit 34d1b37c; test_allowlist.py unchanged against origin/main. Ruled accepted in DECISIONS.md, 'Ruling: the #412 fix wave rvf1 merges thumb_boxes and text_areas into shadow_boxes' | pass | `rvf1-verifier/tests-diff.txt` |
| main-vs-branch regression run still applies: the fix wave changes no file under abx/abx, skills/, DESIGN-abx.md or TELLS.md since b7321c81, where r2-verifier/repro-main.txt and repro-branch.txt ran it; the branch is 0 behind origin/main | pass | `rvf1-verifier/scope.txt` |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 83dd9a9f: cd abx && uv run pytest -q -n 12 (1394 passed, exit 0) | pass | `r2-review/unit.txt` |
| tests-untouched at 83dd9a9f: no merge commits after the tests commit 34d1b37c; test_allowlist.py unchanged against origin/main; removed or changed test lines after the tests commit are d0dea68e (11) and 48d5fac2 (37), and against main the thumb_boxes/test_it_proxy rename and check_shop's --clear; each is ruled accepted in DECISIONS.md (the two '## Ruling: the #412' entries, lines 6185 and 6255) | pass | `r2-review/tests-diff.txt` |
| issue's proof still applies at the head: no file under abx/abx, skills/, DESIGN-abx.md, TELLS.md or stealth-check/www changed since b7321c81, where the forced (0.9, 0.3) `type <Maximum price> 150` left 1150 on main and 150 on the branch, 3 of 3 each; the full t_abx.py at ed677ad6 (only evidence and DECISIONS.md changed since) passes both #412 checks and the shop journey without --clear, 310 PASS 0 FAIL; branch 0 behind origin/main | pass | `r2-review/scope.txt` |

Nits:
- **RV2-N1** FieldCDP answers the page question by abx's own JS source text: `INPUT_JS = getattr(page, "INPUT_JS", None)` and `self.answers = {INPUT_JS: True, ...}`. A refactor that keeps every press where it is, such as RV412-N1's single JS returning the part id, makes the fake answer '' and every case in the file fail. The getattr fallback was for the red run before the constant existed and is now dead. Same convention as test_range_click.py's RANGE_JS answer, so this is not new to this PR. — test_number_click.py:146 'INPUT_JS = getattr(page, "INPUT_JS", None)'; :168 'self.answers = {INPUT_JS: True, page.SCROLLER_JS: None, ...}'; FieldCDP.send returns self.answers.get(functionDeclaration, "")
- **RV2-N2** '`hover` still goes (fix wave rf1)' does not say what hover does. DESIGN-abx.md and DECISIONS.md say it: hover still moves over the field. — gh pr view 491 body: '`not clickable (no room for text beside its buttons)` before any input; `hover` still goes (fix wave rf1).'

### gatekeeper — gatekeeper round 1

gate: `{"gate": "pass", "stage": "issue-412-gatekeeper", "round": 1, "role": "gatekeeper", "failed_checks": [], "not_exercised": ["focus and frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite after git merge origin/main ('Already up to date.': origin/main 1c372381 is in HEAD f323db40): cd abx && uv run pytest -q -n 12, 1394 passed, exit 0 | pass | `gatekeeper/rebased-tests.txt` |
| tests-untouched at HEAD f323db40: no merge commit after the tests commit 34d1b37c; d0dea68e (10 removed) and 48d5fac2 (37 removed) are ruled accepted in DECISIONS.md (lines 6185 and 6255), as is the tests commit's check_shop --clear line; 974c95a2 adds lines only; test_allowlist.py unchanged against origin/main | pass | `gatekeeper/tests-diff.txt` |
| issue's proof (spot-checked): type <Maximum price> 150 with the press forced to (0.9, 0.3) leaves 1150 with ok on main and 150 on the branch, 3 of 3 each; abx/abx, skills/, DESIGN-abx.md, TELLS.md and stealth-check/www unchanged since b7321c81 where it ran | pass | `gatekeeper/../r2-review/scope.txt` |
| integration at ed677ad6 (spot-checked raw file): SUMMARY 310 PASS, 0 FAIL, 20 not exercised, exit 0; both #412 checks (lines 201, 202) and the shop journey without --clear (line 216) PASS; only evidence and DECISIONS.md changed since | pass | `gatekeeper/../rvf1-verifier/integration.txt` |
| focus and frontmost checks in t_abx.py | not-exercised | ../rvf1-verifier/screen-state.txt: com.apple.loginwindow (screen locked) before the last integration run; the diff touches neither abx/abx/chrome.py nor abx/abx/cli.py |
