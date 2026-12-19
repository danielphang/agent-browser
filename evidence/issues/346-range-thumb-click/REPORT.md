# #346 `click` on a native range input presses its thumb, so the value stays

Final state, written by the gatekeeper at the branch head after the round 2 code review. The last verifier passed
(`rvf1-verifier`), the last reviewer passed with one should-fix about this report (`r2-review`), and every gate is in
`gates.txt`. The branch is up to date with `origin/main` (`3ca93db0`); after `git merge origin/main` the full unit
suite passes, 841 tests (`rebased-tests.txt`).

## What changed

`abx click` on a native `<input type=range>` now presses inside the range's thumb, so the range takes focus and
keeps its value. On main the press went to a random point in the inner 60 % of the input's box. That point lies on
the track, and Chrome moved the thumb to it, so the click set a value nobody asked for and still printed `ok`.

- `Tab.thumb` (`abx/abx/page.py`) finds the thumb the way `first_part` finds a date field's parts. A function in
  abx's isolated world (`RANGE_JS`) asks whether the node is a range input. If it is, `DOM.describeNode` (depth -1,
  pierce) reads the input's user-agent shadow tree, where Chrome 158 draws the thumb as a DIV with id `thumb`
  (`r1-coder/describe-range.txt`).
- `click_node` takes only the press point from the thumb. It draws the point from the part of the thumb's box inside
  the input's box (`_overlap`), or from the whole thumb box when the two share no area. A custom thumb can overflow
  its range, and an `overflow:hidden` box around the range can crop that part (fix wave 1, finding V346-1).
- The hidden, inert and disabled guards, both hit tests and a cover's name still judge the input, as on main.
- `_spinbuttons` became `_parts(node, name, value)`, shared by both lookups. It yields only nodes below the one it is
  given, so a page's own attributes on the input never stand in for its part (review fix wave 1, finding R346-1).
  This also changes `type`: on `<input type=date role=spinbutton>`, `type` now presses the date's first part and
  sets the date, where main printed `ok` and left no date in 7 of 10 loads (`rvf1-coder/repro/main.txt`).
- No CDP method is added. `DOM.describeNode` and `DOM.getContentQuads` are on the allowlist, and
  `abx/tests/test_allowlist.py` is unchanged.
- Docs: `skills/browser/SKILL.md` (the `click` entry), `DESIGN-abx.md`, `TELLS.md` C3 and `DECISIONS.md`.

## Proof

- **Red on main.** The tests commit `37b7043c` adds `abx/tests/test_range_click.py`. Its four thumb-point tests fail
  on main (`r1-coder/red.txt`). `t_abx.py` checks 219 to 221 run on `stealth-check/www/rangethumb.html`, five ranges
  on a 0-1000 scale. On main's abx, the value changed in 23 of 25 clicks and each click printed `ok`
  (`r1-coder/main-range-check.txt`). Later main runs changed it in 25 of 25 and 22 of 25
  (`r1-verifier/regress/main-summary.txt`, `r2-verifier/regress/range-summary.txt`).
- **Green on the branch.** In the full integration run at the final code, all 25 clicks keep the value with no input
  or change event. The next snapshot marks the range `(focused)`, and the page logs one trusted mousedown inside the
  thumb's box (`rvf1-verifier/integration.txt` lines 170-172). That run gives 220 PASS, 0 FAIL, 6 not exercised,
  exit 0.
- **Main vs branch on paths the tests miss.** Main does better on none. A zero-width thumb and an RTL range: main
  changed the value 3 of 3 times, the branch 0 of 3. A dual-thumb price slider: main refused 5 of 6 clicks as
  `covered by div`, the branch clicked 6 of 6 and kept the value (`r1-coder/edge/`). On the verifier's second edge
  page (a cropped 44 px thumb, a 1200 px range in a strip that scrolls sideways, datalist ticks, a range in an
  iframe), the branch passed 80 of 80 clicks and hovers with every value kept. Main's clicks changed the value in 33
  of 40 (`r2-verifier/regress/`).
- **Fix wave 1, the cropped thumb.** Before the fix `click` failed `covered by body` in 4 of 10 fresh loads and
  `hover` in 6 of 10, where main's hover succeeded. After it both succeed 10 of 10 and each click keeps the value
  (`rf1-coder/repro/before-fix.txt`, `after-fix.txt`).
- **Review fix wave 1, the input's own attributes.** On `<input type=range id=thumb>` the branch now keeps the value
  in 10 of 10 fresh loads, and on `<input type=date role=spinbutton>` `type` sets the date 10 of 10. Main managed 0 of
  10 and 1 of 10 in the same run (`rvf1-verifier/repro/branch.txt`, `repro/main.txt`). The 21 new tests are red on
  the unfixed `page.py` and green at the head (`rvf1-verifier/new-tests-red-green.txt`).
- **Tests untouched.** Every test change after the tests commit adds lines only: 96 lines across
  `test_range_click.py` and `test_type.py`. No line under `abx/tests` or in `stealth-check/t_abx.py` was removed or
  changed, and the branch has no merge commits (`r2-review/tests-untouched.txt`, rechecked by the gatekeeper at
  `ceee08d8`). Nothing needs a ruling in `DECISIONS.md`.

## Not exercised

The screen was locked for every integration run (`com.apple.loginwindow` in each round's `screen-state.txt`). The
focus checks (launch frontmost restore, focus steal, new-tab focus restore) and the #233 prerender check are
therefore not exercised. The diff touches no launch, focus or prerender code: it changes `abx/abx/page.py` only, and
neither `chrome.py` nor `cli.py`.

An integration FAIL in two earlier runs was the #164 RV1 typing check. The previous command's last keyup landed
inside the check's 300 ms key window (`r1-verifier/key-window.txt`, `rf1-coder/key-window.txt`). Main has the same
race, open issue #209, and the diff touches no typing code. The last two runs passed it.

## Deferred

Nothing is deferred to a follow-up issue: the loop ended before its cap with no open blocking or should-fix finding.
One reviewer nit stays open as a note (R346-3): the fake Chrome in `test_range_click.py` answers only for the
`RANGE_JS` constant, as the suite already does for `COVER_JS` and `SPANS_JS`. The reviewer asked for no change.

## Decisions made without you

- Only the press point comes from the thumb; every guard still judges the input, and `hover` on a range also ends
  on its thumb (`DECISIONS.md`, #346 entry).
- The round 2 reviewer's one should-fix (R2-346-1) said this report and the PR body were stale and omitted the
  `type` change above. The gatekeeper fixed it by rewriting both at the final head, with no further coder round,
  because the finding touches only evidence prose.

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

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore x3) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 9f1b76a5: 820 passed, exit 0 (test_allowlist.py among them, unchanged) | pass | `r2-verifier/unit.txt` |
| tests-untouched: git diff 37b7043c HEAD -- abx/tests stealth-check/t_abx.py adds 56 lines to test_range_click.py and removes or changes 0; no merge commits on the branch; the tests commit itself removes 0 lines. Nothing to rule in DECISIONS.md | pass | `r2-verifier/tests-untouched.txt` |
| V346-1 re-check (the fix wave's finding), r1-verifier's own edge2.py on edge2.html, 10 fresh loads: branch click Clipped 10 of 10 exit 0 with the value kept and the range focused, hover Clipped 10 of 10; 0 `covered by body` lines. Before the fix it failed 4-6 of 10 (rf1-coder/repro/before-fix.txt), so 0 of 20 is well outside that rate | pass | `r2-verifier/regress/edge2-branch.txt` |
| issue proof, integration: t_abx.py checks 219-221 pass at 9f1b76a5: 25 of 25 clicks on rangethumb.html keep the value with no input or change event, leave the range (focused), and are one trusted mousedown inside the thumb box; the 5 presses on the 44 px Budget thumb land 18-24 px below its top, inside the 12 px input's band (16-28 px) | pass | `r2-verifier/regress/range-summary.txt` |
| main-vs-branch regression run, rangethumb.html (r1-coder/run_range_check.py, same branch harness, ports 9345/8785): main changed the value in 22 of 25 clicks with 3 of 25 presses inside the thumb (checks 219 and 221 FAIL, exit 1); branch 0 of 25 changed, 25 of 25 inside (3 PASS, exit 0) | pass | `r2-verifier/regress/range-summary.txt` |
| main-vs-branch regression run, edge2.html (cropped thumb, 1200 px range in a sideways strip, datalist ticks, range in an iframe; click and hover, 10 loads each): branch 80 of 80 exit 0 with every value kept; main 80 of 80 exit 0 but its clicks changed the value in 33 of 40 (kept 1, 0, 4, 2 of 10); hover equal (10 of 10 on both). Main does better on none | pass | `r2-verifier/regress/main-vs-branch.txt` |
| main-vs-branch regression run, r1 coder's edge.html (display:none, zero-width thumb, RTL, both thumbs of a dual price slider; click and hover, 3 loads each): branch 24 of 30 exit 0 with every value kept, display:none refused `hidden` 6 of 6; main refuses display:none the same, changes the value on zero-width and RTL clicks 6 of 6, and refuses both price thumbs `covered by div` 12 of 12 (click and hover). Main does better on none | pass | `r2-verifier/regress/main-vs-branch.txt` |
| integration t_abx.py full run at 9f1b76a5, lane ports 9344/8784, load avg 3.04 at start: 220 PASS, 0 FAIL, 6 not exercised, exit 0 (the #209 key-window race did not fire this run) | pass | `r2-verifier/integration.txt` |
| stealth: no CDP method added by the fix wave (one more DOM.getContentQuads box read, allowlisted, only on a range); probe-wide checks in the full run pass | pass | `r2-verifier/integration.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore x3) and the #233 prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 6 NOT-EXERCISED. The fix wave touches no launch, focus or prerender code |

### r1-review — code reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 91f5b48d: 820 passed, exit 0 (test_allowlist.py among them, unchanged) | pass | `r1-review/unit.txt` |
| tests-untouched: git diff 37b7043c HEAD -- abx/tests stealth-check/t_abx.py adds 56 lines to test_range_click.py and removes or changes 0; the tests commit 37b7043c removes 0 test lines; no merge commits on the branch. Nothing to rule in DECISIONS.md | pass | `r1-review/tests-untouched.txt` |

Findings:
- **R346-1** (should-fix) Tab.thumb walks the range input's describeNode tree with _parts, which tests the input node's own attributes first. A page's `<input type=range id="thumb">` therefore matches itself, thumb() returns the input, and click_node falls back to main's random point on the track, so the click moves the value and prints `ok`, the bug #346 fixes. Chrome lists the input's own id among its describeNode attributes (r1-coder/describe-range.txt: `INPUT id=7 attrs=['type', 'range', 'id', 'low', ...]`). In test_range_click.py's fake Chrome, adding only id=thumb to the input drops presses inside the thumb from 20 of 20 to 0 of 20, and thumb() returns 7 (the input) instead of 17. Not run against real Chrome. — repro-id-thumb.txt (driver repro_id_thumb.py)

### rvf1-coder — coder (review fix wave 1, after the round 1 code review) round 3

gate: `{"gate": "pass", "stage": "06-code", "round": 3, "role": "coder (review fix wave 1, after the round 1 code review)", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: the 21 new tests (20 seeded clicks on a range whose own id is thumb, 1 date field whose own role is spinbutton) fail on the unfixed page.py, each because the press lands outside the thumb or the Month part | pass | `rvf1-coder/red.txt` |
| full unit suite with the fix (tree of 2d6db984): 841 passed (820 before + 21 new), test_allowlist.py among them and unchanged | pass | `rvf1-coder/unit.txt` |
| tests-untouched: git diff 37b7043c HEAD -- abx/tests stealth-check/t_abx.py adds 96 lines and removes or changes 0; no merge commits on the branch; nothing to rule in DECISIONS.md | pass | `rvf1-coder/tests-untouched.txt` |
| issue proof, integration: t_abx.py range checks (value kept with no input or change event, range focused, one trusted mousedown inside the thumb box, 5 ranges x 5 fresh loads) pass at 2d6db984 | pass | `rvf1-coder/integration.txt` |
| integration t_abx.py full run at 2d6db984, lane ports 9343/8783: 220 PASS, 0 FAIL, 6 not exercised, exit 0; the #283 date checks, which share the changed _parts walk, pass | pass | `rvf1-coder/integration.txt` |
| main-vs-branch regression run on the R346-1 reproduction in real Chrome (repro/www/ownattr.html, 10 fresh loads, ports 9342/8782): after the fix, click on <input type=range id=thumb> exits 0 with the value kept 10 of 10 and type 01/15/2028 into <input type=date role=spinbutton> sets 2028-01-15 10 of 10; before the fix 1 of 10 and 4 of 10 (repro/before-fix.txt); main 1 of 10 and 3 of 10 (repro/main.txt). Main does better on nothing | pass | `rvf1-coder/repro/after-fix.txt` |
| stealth: no CDP method added; the fix changes which describeNode nodes count, not what is sent | pass | `rvf1-coder/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) and the #233 prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 6 NOT-EXERCISED. The diff touches no launch, focus or prerender code |

### rvf1-verifier — verifier (re-check after review fix wave 1) round 3

gate: `{"gate": "pass", "stage": "06-verify", "round": 3, "role": "verifier (re-check after review fix wave 1)", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore x3) and the prerender check"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R346-1 reviewer's own reproduction (unit fake Chrome) at HEAD 8d914cf2: with the input's own id=thumb, 20 of 20 seeded presses land inside the thumb and thumb() returns 17 (the thumb), against 0 of 20 and 7 (the input) in r1-review | pass | `rvf1-verifier/repro-id-thumb-at-head.txt` |
| R346-1 in real Chrome (throwaway Chrome 9346, web 8786, ownattr.html, 10 fresh loads each): branch HEAD keeps <input type=range id=thumb> at 500 after click in 10 of 10 and types 2028-01-15 into <input type=date role=spinbutton> in 10 of 10; main 3ca93db0 on the same script 0 of 10 and 1 of 10 (repro/main.txt). Main does better on nothing | pass | `rvf1-verifier/repro/branch.txt` |
| the 21 new tests are red on the unfixed page.py (b29c6ce5's, 21 failed, exit 1) and green on HEAD's (21 passed), in a scratch copy of HEAD's abx/ | pass | `rvf1-verifier/new-tests-red-green.txt` |
| full unit suite at HEAD 8d914cf2: 841 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| tests-untouched: git diff 37b7043c HEAD -- abx/tests stealth-check/t_abx.py adds 96 lines, removes or changes 0; no merge commits on the branch; test_allowlist.py unchanged; the fix wave changes only abx/abx/page.py (5+/5-) in code | pass | `rvf1-verifier/tests-untouched.txt` |
| integration t_abx.py full run at HEAD 8d914cf2 (CDP 9344, web 8774): 220 PASS, 0 FAIL, 6 not exercised, exit 0; the #346 range checks and the #283 date checks, which share the changed _parts walk, pass | pass | `rvf1-verifier/integration.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore x3) and the prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists the 6 NOT-EXERCISED lines. The fix wave touches no launch, focus or prerender code |

### r2-review — code reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 2, "role": "code reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at eb459472: 841 passed, exit 0 (test_allowlist.py among them, unchanged) | pass | `r2-review/unit.txt` |
| tests-untouched: no merge commits on the branch; git log -p --first-parent --no-merges 37b7043c..HEAD -- abx/tests stealth-check/t_abx.py removes or changes 0 lines (adds 96: test_range_click.py 78, test_type.py 18); the tests commit 37b7043c removes 0 test lines; test_allowlist.py unchanged vs origin/main. Nothing to rule in DECISIONS.md | pass | `r2-review/tests-untouched.txt` |

Findings:
- **R2-346-1** (should-fix) REPORT.md and the PR body stop at fix wave 1. REPORT.md line 3 still says it waits for the round 2 verifier and the reviewer, quotes 820 unit tests and 219 PASS / 1 FAIL, and has no table for r2-verifier, r1-review, rvf1-coder or rvf1-verifier (0 mentions). The PR body cites only test commits 37b7043c and c0d1d2fc (not d568f582 or test_type.py), reports 820 passed and 219 PASS / 1 FAIL where HEAD has 841 passed and 220 PASS / 0 FAIL (rvf1-verifier), and its Blast Radius says only a range input reads its shadow tree, omitting that the review fix wave changed first_part: `type` on a date input whose own role is spinbutton now presses its first part. A reader of the PR misses a behaviour change to `type`. R346-2 in round 1 flagged the staleness as a nit; it grew with the next fix wave. — stale-report.txt (grep of REPORT.md and the PR body); ../rvf1-verifier/unit.txt (841 passed); ../rvf1-verifier/integration.txt:979 (220 PASS, 0 FAIL)
