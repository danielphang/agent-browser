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

## Decisions made without you

- The integration check reaches the arrows through abx's own random point on 2em fields, and checks that each press
  lies inside the text area. The issue asked for a check with a forced click point; forcing it replaces
  `human.click_point` inside abx, which a refactor could turn into a no-op. The forced run is kept as evidence.
- The fix aims at the text area of every `<input>` that has one, so a search field's clear button is covered too.

## Not exercised

- Focus and frontmost checks: the screen was locked during every run (`r1-coder/screen-state.txt`,
  `com.apple.loginwindow`); `t_abx.py` reports 20 NOT-EXERCISED lines, each `screen locked`.

## Nits

- The unit test's search layout is the 4em Find field of the tests commit; the page's field is 7em since `d0dea68e`.
- Two lines of `test_number_click.py` run to 123 characters.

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
