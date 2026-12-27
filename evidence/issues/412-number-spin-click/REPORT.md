# #412 `type` into a number field presses its text area, so the spin arrows never step the value first

Written by the round 1 coder at the branch head. The checks come from `r1-coder/verdict.json`; the verifier and
reviewer rounds follow.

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
- **Not run.** The full `t_abx.py` run is the next verifier's.

## Decisions made without you

- The integration check reaches the arrows through abx's own random point on 2em fields, and checks that each press
  lies inside the text area. The issue asked for a check with a forced click point; forcing it replaces
  `human.click_point` inside abx, which a refactor could turn into a no-op. The forced run is kept as evidence.
- The fix aims at the text area of every `<input>` that has one, so a search field's clear button is covered too.
- A press on a field whose text area has no width is refused. Pressing the field's border and padding beside the
  arrows was considered and not built (`DECISIONS.md`, "A press on a field whose text area has no width is refused").

## Not exercised

- Focus and frontmost checks: the screen was locked during every run (`r1-coder/screen-state.txt`,
  `com.apple.loginwindow`); `t_abx.py` reports 20 NOT-EXERCISED lines, each `screen locked`.
- The full `t_abx.py` run at the fix wave's commit `d1f142c4`: the next verifier runs it.

## Nits

- The unit test's search layout is the 4em Find field of the tests commit; the page's field is 7em since `d0dea68e`.
- Two lines of `test_number_click.py` run to 123 characters.
- abx refuses to click or type into a field whose text area has no width (RF412-N1). Main typed into it after
  stepping it with an arrow, leaving 17 or 07 (`rf1-coder/repro-after-main.txt`).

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
