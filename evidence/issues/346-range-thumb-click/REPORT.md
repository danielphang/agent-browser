# #346 `click` on a native range input presses its thumb, so the value stays

State at the end of fix wave 1 (coder, after the round 1 verifier): PR open, waiting for the round 2 verifier and
the reviewer.

## What changed

`abx click` on a native `<input type=range>` now presses inside the range's thumb, so the range takes focus and
keeps its value. On main the press went to a random point in the inner 60 % of the input's box, which lies on the
track, and Chrome moved the thumb to it: the click set a value nobody asked for.

`Tab.thumb` (`abx/abx/page.py`) finds the thumb the way `first_part` finds a date field's parts. A function run in
abx's isolated world (`RANGE_JS`) asks whether the node is a range input. If it is, `DOM.describeNode` (depth -1,
pierce) reads the input's user-agent shadow tree, where Chrome 158 draws the thumb as a DIV with id `thumb`
(`r1-coder/describe-range.txt`). `click_node` takes only the press point from the thumb: from the part of the
thumb's box inside the input's box (`_overlap`), or from the whole thumb box when the two share no area. A custom
thumb can overflow its range, and an `overflow:hidden` box around the range can crop that part (fix wave 1). The
hidden, inert and disabled guards, both hit tests and the name of a cover still judge the input, as on main. The
`_spinbuttons` walker became `_parts(node, name, value)`, which both lookups share. No CDP method is added.

Docs: `skills/browser/SKILL.md` (the `click` entry), `DESIGN-abx.md` (the click point and the `DOM.describeNode`
allowlist note), `TELLS.md` C3 and `DECISIONS.md`.

## Proof

- **Red on main, unit.** The tests commit `37b7043c` adds `abx/tests/test_range_click.py`. Its fake Chrome lays out
  ranges as Chrome 158 does. Four tests check that the press lands inside the thumb's box: a thumb at the low end, at
  the high end, at the far end of a vertical range, and a 44 px custom thumb that overflows its 12 px input. All four
  fail on main (`r1-coder/red.txt`). A fifth test pins that a range under a cookie dialog is refused with the
  dialog's name and close ref, and nothing is pressed. It passes on main and on the branch.
- **Red on main, integration.** `t_abx.py` checks 219 to 221 (`check_range_thumb`, in the tests commit) use
  `stealth-check/www/rangethumb.html`: five ranges on a 0-1000 scale, at 0, 500 and 1000, a vertical one at 250 and
  a 44 px custom thumb at 750, with 5 fresh loads. `r1-coder/run_range_check.py` loads t_abx.py and runs that check
  alone. With main's abx, the value changed in 23 of 25 clicks and each click printed `ok`
  (`r1-coder/main-range-check.txt`, `main-range-summary.txt`). The two clicks that kept the value had landed inside
  the thumb by chance.
- **Green on the branch.** In the full integration run, all 25 clicks keep the value with no input or change event,
  the next snapshot marks the range `(focused)`, and the page logs one trusted mousedown inside the thumb's box
  (`r1-coder/integration.txt` lines 171-173). The harness reads that box from the shadow tree before the click. In
  the r1 driver run, 3 of the 5 presses on the 44 px thumb landed outside the input's own box and were accepted
  (`r1-coder/branch-range-check.txt`). Fix wave 1 keeps every press inside the input's box.
- **Main vs branch on paths the tests miss.** `r1-coder/edge/main.txt` and `branch.txt` click each slider on
  `edge/www/edge.html`, 3 fresh loads each. With a zero-width thumb, main changed the value 3 of 3 times and the
  branch 0 of 3. An RTL range gave the same. One slider is two stacked ranges whose inputs take no pointer events and
  whose thumbs do, as price-range sliders are built. Main refused 5 of 6 of its clicks as `covered by div`. The
  branch clicked 6 of 6, focused the range and kept its value. With a thumb hidden by `display:none`, both refuse
  `not clickable (hidden)`. Main does better on none of these.
- **Fix wave 1: a custom thumb cropped by the box around its range** (finding V346-1). The verifier's edge page
  puts a 44 px thumb on a 12 px range inside a 14 px `overflow:hidden` box (`r1-verifier/edge/www/edge2.html`).
  Chrome hit-tests the cropped part of the thumb to `<body>` (`r1-verifier/edge/clip-geometry.txt`). Before the fix,
  `click` failed `not clickable (covered by body)` in 4 of 10 fresh loads and `hover` in 6 of 10
  (`rf1-coder/repro/before-fix.txt`).
  After it, both succeed 10 of 10, and each click keeps the value and focuses the range
  (`rf1-coder/repro/after-fix.txt`). On the same 10 loads, main's `click` changed the value every time and main's
  `hover` succeeded every time (`rf1-coder/repro/main.txt`). New unit tests, added lines only in `c0d1d2fc`, run 20
  seeded clicks and 20 seeded hovers on that layout in the fake Chrome. Before the fix 24 of the 40 failed with
  `NotClickable: covered by body` (`rf1-coder/red.txt`); after it all pass (`rf1-coder/unit.txt`).
- **Fix wave 1, the other edges.** On the verifier's edge page, `click` and `hover` succeed 5 of 5 and keep the
  value on the cropped thumb, on a 1200 px range in a strip that scrolls sideways, on a range with datalist ticks and
  on a range in an iframe (`rf1-coder/edge/edge2-branch.txt`; main: `r1-verifier/edge/main.txt`). On the r1 coder's
  edge page, the zero-width thumb, the RTL range and both thumbs of the price slider succeed 3 of 3 for `click` and
  for `hover` and keep the value. The `display:none` thumb is refused `hidden` (`rf1-coder/edge/edge1-branch.txt`).
  Main's `hover` refuses that thumb `hidden` as well, and refuses 2 of 3 hovers on each price-slider thumb as
  `covered by div` (`rf1-coder/repro/main.txt`).
- **Everything else.** At the fix-wave head the full unit suite passes, 820 tests (`rf1-coder/unit.txt`). The full
  integration run on lane A gives 219 PASS, 1 FAIL, 6 not exercised, exit 1 (`rf1-coder/integration.txt`). Checks 219
  to 221 pass, and the five presses on the 44 px thumb all land inside the input's 12 px band
  (`rf1-coder/budget-presses.txt`). The one FAIL is the #164 RV1 typing check: the previous command's last keyup fell
  37 ms inside its 300 ms key window (`rf1-coder/key-window.txt`). That race is open issue #209, which predates this
  branch, and the diff touches no typing code. In round 1 the coder's run had 220 PASS and 0 FAIL
  (`r1-coder/integration.txt`). No test line changed after the tests commit (`rf1-coder/tests-untouched.txt`).

## Not exercised

The screen was locked (`r1-coder/screen-state.txt`, `rf1-coder/screen-state.txt`), so the integration runs' focus
checks and the #233 prerender check are not exercised. The diff touches no launch, focus or prerender code.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix, unit: tests commit 37b7043c on main's abx code (3ca93db0): the 4 thumb-point tests in test_range_click.py fail with the press outside the thumb's box; the covered-range test passes, as on main; 776 others pass | pass | `r1-coder/red.txt` |
| tests red before the fix, integration: t_abx.py's check_range_thumb run alone (run_range_check.py loads t_abx.py and calls it, with its own server and helpers) on main's abx code: check 219 FAIL (value changed in 23 of 25 clicks, each `ok`), 220 PASS (main also focuses), 221 FAIL (mousedowns on the track) | pass | `r1-coder/main-range-check.txt` |
| full unit suite at 51929195: 780 passed, test_allowlist.py among them and unchanged | pass | `r1-coder/unit.txt` |
| issue proof, unit: a fake Chrome pins the thumb-point choice (thumb at the low end, high end, far end of a vertical range, and a 44 px custom thumb overflowing its 12 px input); a range under a named dialog is still refused naming it, before any press | pass | `r1-coder/unit.txt` |
| issue proof, integration: checks 219-221 pass in the full run: 5 ranges x 5 fresh loads, every click exit 0 with the value unchanged and no input or change event, the range (focused) in the next snapshot, and one trusted mousedown inside the thumb box read from the shadow tree before the click | pass | `r1-coder/integration.txt` |
| integration t_abx.py, lane A (CDP 9341, web 8781), screen locked, at 51929195: 220 PASS, 0 FAIL, 6 not exercised, exit 0 | pass | `r1-coder/integration.txt` |
| main-vs-branch regression run on rangethumb.html (main 23 of 25 values changed, branch 0 of 25) and on edge/www/edge.html, 3 fresh loads per slider: zero-width thumb and RTL range (main changed 3 of 3, branch 0 of 3), a dual-thumb price slider whose inputs take no pointer events (main refused 5 of 6 as `covered by div`, branch clicked 6 of 6 keeping the value), a display:none thumb (both refuse `hidden`); main does better on none | pass | `r1-coder/edge/main.txt` |
| main-vs-branch regression run, branch side of the same runs | pass | `r1-coder/edge/branch.txt` |
| tests-untouched: `git diff 37b7043c -- abx/tests stealth-check/t_abx.py` is empty; the tests commit removes or changes 0 test lines; no merge commits | pass | `r1-coder/tests-untouched.txt` |
| allowlist and stealth: no CDP method added (DOM.describeNode is allowlisted, RANGE_JS runs in the isolated world); probe-wide checks A1, B1, C1, B2, B5, C2, C7/C11, C10, A4, A11, B3 pass in the full run | pass | `r1-coder/integration.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) and the #233 prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 6 NOT-EXERCISED. The diff touches no launch, focus or prerender code |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": ["main-vs-branch regression run, verifier edge page edge2.html (clipped big thumb, 1200 px range in a sideways strip, datalist ticks, same-origin iframe; click and hover, 5 loads each): main does better on hover of the clipped thumb (5 of 5 ok vs 3 of 5)", "integration t_abx.py full run at b52c5c4a, lane ports 9342/8782: 218 PASS, 2 FAIL (#164 V1 latefield2 and RV1: the previous command's last keyup inside the 300 ms key-window pad, open issue #209), 6 not exercised, exit 1; repeats 220/0, 219/1 (RV1 again), 220/0"], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore) and the #233 prerender check"], "blocking": 1, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at b52c5c4a: 780 passed (test_allowlist.py among them; its diff vs origin/main is 0 lines) | pass | `r1-verifier/unit.txt` |
| tests-untouched: git diff 37b7043c HEAD -- abx/tests stealth-check/t_abx.py is empty, no merges, the tests commit removes 0 lines; nothing to rule in DECISIONS.md | pass | `r1-verifier/tests-untouched.txt` |
| issue proof, integration: t_abx.py checks 219-221 in 4 full branch runs (run 1 + 3 repeats): 100 of 100 clicks exit 0, keep the value with no input/change event, leave the range (focused), and are one trusted mousedown inside the thumb box | pass | `r1-verifier/regress/integration-range-summary.txt` |
| main-vs-branch regression run, rangethumb.html (same run_range_check.py, ports 9343/8783): main changed the value in 25 of 25 clicks with 0 presses inside the thumb; branch 0 of 25 changed, 25 of 25 inside | pass | `r1-verifier/regress/main-summary.txt` |
| main-vs-branch regression run, branch side of rangethumb.html | pass | `r1-verifier/regress/branch-summary.txt` |
| main-vs-branch regression run, verifier edge page edge2.html (clipped big thumb, 1200 px range in a sideways strip, datalist ticks, same-origin iframe; click and hover, 5 loads each): main does better on hover of the clipped thumb (5 of 5 ok vs 3 of 5) | fail | `r1-verifier/edge/branch.txt` |
| integration t_abx.py full run at b52c5c4a, lane ports 9342/8782: 218 PASS, 2 FAIL (#164 V1 latefield2 and RV1: the previous command's last keyup inside the 300 ms key-window pad, open issue #209), 6 not exercised, exit 1; repeats 220/0, 219/1 (RV1 again), 220/0 | fail | `r1-verifier/integration.txt` |
| stealth: no new CDP method; probe-wide checks A1, B1, C1, B2, B5, C7/C11, C2 (>=10 moves, buttons==1), C10, A4, A11, B3 pass in the full run | pass | `r1-verifier/integration.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) and the #233 prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 6 NOT-EXERCISED. The diff touches no launch, focus or prerender code |

Findings:
- **V346-1** (blocking) Severity (a): main does better than the branch on the same reproduction. A custom thumb larger than its range, cropped by an overflow:hidden ancestor (a 44 px thumb on a 12 px range in a 14 px box), gets its press point from the whole thumb box, including the cropped-off part. Chrome hit-tests that part to <body>, so `hover` fails `not clickable (covered by body)` in 2 of 5 loads where main succeeds 5 of 5, and `click` fails the same way in 3 of 5 loads, naming a cover that does not exist. The geometry run shows why: the clip box spans y 124.9-138.9, the thumb y 111.9-155.9, so the inner-60% band (y 120.7-147.1) is hittable on only 14 of its 26.4 px (about 53% of points refused, 5 of 10 observed). Overflow:hidden is not a SCROLL_BOX_JS container, so `clips` does not bound the point. — edge/branch.txt (click Clipped exit 0 in 2 of 5, hover Clipped 3 of 5), edge/main.txt (hover Clipped 5 of 5, click Clipped 5 of 5 ok with the value changed), edge/clip-geometry.txt (thumb points at fy 0.2/0.7/0.8 hit BODY), fixture edge/www/edge2.html, driver edge/edge2.py

### rf1-coder — coder (fix wave 1, after the round 1 verifier) round 2

gate: `{"gate": "fail", "stage": "06-code", "round": 2, "role": "coder (fix wave 1, after the round 1 verifier)", "failed_checks": ["integration t_abx.py full run at f8c89109, lane ports 9347/8780: 219 PASS, 1 FAIL (#164 RV1: latefield2's last keyup fell 37 ms inside the next command's 300 ms key-window pad, the race open issue #209 holds and the r1 verifier's 3 repeats classified as a finding, V346-2), 6 not exercised, exit 1. Not repeated: the diff touches no typing code"], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix, unit: the fix-wave tests (c0d1d2fc, added lines only) on the r1 page.py: 24 of the 40 new seeded click and hover tests on a cropped 44 px thumb fail with `NotClickable: covered by body`; the 5 r1 tests pass | pass | `rf1-coder/red.txt` |
| full unit suite at f8c89109: 820 passed (780 before + 40 new), test_allowlist.py among them and unchanged | pass | `rf1-coder/unit.txt` |
| tests-untouched: git diff 37b7043c HEAD -- abx/tests stealth-check/t_abx.py adds 56 lines to test_range_click.py and removes or changes 0; no merge commits; nothing to rule in DECISIONS.md | pass | `rf1-coder/tests-untouched.txt` |
| issue proof, integration: t_abx.py checks 219-221 pass in the full run at f8c89109 (5 ranges x 5 fresh loads: value kept with no input or change event, range (focused), one trusted mousedown inside the thumb box); the 5 presses on the 44 px thumb all land 20.1-23.1 px below its top, inside the 12 px input's band (16-28 px) | pass | `rf1-coder/integration.txt` |
| main-vs-branch regression run on the V346-1 reproduction (r1-verifier edge2.html, cropped 44 px thumb, 10 fresh loads, ports 9346/8789): branch after the fix click 10 of 10 ok with the value kept and the range focused, hover 10 of 10 ok; before the fix click 6 of 10, hover 4 of 10 (repro/before-fix.txt) | pass | `rf1-coder/repro/after-fix.txt` |
| main-vs-branch regression run, main side of the same 10 loads (origin/main 3ca93db0): click ok 10 of 10 but the value changed 10 of 10; hover ok 10 of 10. Main hover on the r1 coder's edge page: display:none thumb refused hidden 3 of 3, price-slider thumbs refused covered by div 2 of 3 each | pass | `rf1-coder/repro/main.txt` |
| main-vs-branch regression run, the verifier's other edges (edge2.html: cropped thumb, 1200 px range in a sideways strip, datalist ticks, range in an iframe; click and hover, 5 loads each): branch 40 of 40 ok with every value kept; main (r1-verifier/edge/main.txt) changed the value in 17 of 20 clicks | pass | `rf1-coder/edge/edge2-branch.txt` |
| main-vs-branch regression run, the r1 coder's edges (edge.html: display:none thumb, zero-width thumb, RTL, both thumbs of a dual price slider; click and hover, 3 loads each): branch as in r1 (zero-width, RTL, both price thumbs 3 of 3 ok with value kept; display:none refused hidden, as on main); main does better on none | pass | `rf1-coder/edge/edge1-branch.txt` |
| integration t_abx.py full run at f8c89109, lane ports 9347/8780: 219 PASS, 1 FAIL (#164 RV1: latefield2's last keyup fell 37 ms inside the next command's 300 ms key-window pad, the race open issue #209 holds and the r1 verifier's 3 repeats classified as a finding, V346-2), 6 not exercised, exit 1. Not repeated: the diff touches no typing code | fail | `rf1-coder/integration.txt` |
| stealth: no CDP method added (the fix reads one more DOM.getContentQuads box, allowlisted, only on a range); probe-wide checks A1, B1, C1, B2, B5, C2, C7/C11, C10, A4, A11, B3 pass in the full run | pass | `rf1-coder/integration.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) and the #233 prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 6 NOT-EXERCISED. The diff touches no launch, focus or prerender code |
