# #346 `click` on a native range input presses its thumb, so the value stays

State at the end of round 1 (coder): PR open, waiting for the verifier and the reviewer.

## What changed

`abx click` on a native `<input type=range>` now presses inside the range's thumb, so the range takes focus and
keeps its value. On main the press went to a random point in the inner 60 % of the input's box, which lies on the
track, and Chrome moved the thumb to it: the click set a value nobody asked for.

`Tab.thumb` (`abx/abx/page.py`) finds the thumb the way `first_part` finds a date field's parts. A function run in
abx's isolated world (`RANGE_JS`) asks whether the node is a range input. If it is, `DOM.describeNode` (depth -1,
pierce) reads the input's user-agent shadow tree, where Chrome 158 draws the thumb as a DIV with id `thumb`
(`r1-coder/describe-range.txt`). `click_node` takes only the press point from the thumb's box. The hidden, inert
and disabled guards, both hit tests and the name of a cover still judge the input, as on main. The `_spinbuttons`
walker became `_parts(node, name, value)`, which both lookups share. No CDP method is added.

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
  the branch's driver run, 3 of the 5 presses on the 44 px thumb landed outside the input's own box and were accepted
  (`r1-coder/branch-range-check.txt`).
- **Main vs branch on paths the tests miss.** `r1-coder/edge/main.txt` and `branch.txt` click each slider on
  `edge/www/edge.html`, 3 fresh loads each. With a zero-width thumb, main changed the value 3 of 3 times and the
  branch 0 of 3. An RTL range gave the same. One slider is two stacked ranges whose inputs take no pointer events and
  whose thumbs do, as price-range sliders are built. Main refused 5 of 6 of its clicks as `covered by div`. The
  branch clicked 6 of 6, focused the range and kept its value. With a thumb hidden by `display:none`, both refuse
  `not clickable (hidden)`. Main does better on none of these.
- **Everything else.** The full unit suite passes, 780 tests (`r1-coder/unit.txt`). The full integration run on lane
  A gives 220 PASS, 0 FAIL, 6 not exercised, exit 0 (`r1-coder/integration.txt`). No test line changed after the
  tests commit (`r1-coder/tests-untouched.txt`).

## Not exercised

The screen was locked (`r1-coder/screen-state.txt`), so the integration run's focus checks and the #233 prerender
check are not exercised. The diff touches no launch, focus or prerender code.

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
