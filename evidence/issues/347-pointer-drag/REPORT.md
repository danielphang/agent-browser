# #347 `abx drag`: press, move and release the pointer

The round 1 coder wrote this report at `e3a19711` (base `d2c53a0c`, tests commit `db50d574`). The rf1 and rvf1
coders added a section each on the drop target. The gatekeeper wrote the summary below and the sections from
"Unproven or not exercised" on, at `f9d05746`.

## Gatekeeper summary

`abx drag <eN> --to <eM>` and `abx drag <eN> --by <dx> <dy>` press, move with the button held and release, with only
`Input.dispatchMouseEvent`. Every Done-when item passes at the final code. The rvf1 verifier's integration run gives
308 PASS, 0 FAIL and 23 not exercised, all 23 from the locked screen. Its nine drag checks, lines 220 to 228, show
the list order `3, 1, 2, 4` in 3 of 3 loads, 37 to 44 trusted moves with `buttons` 1 per drag at 177 to 221 px/s,
map offsets `150, -60` then `-50, -20`, Volume 20 to 70, the HTML5 list refused with no mousedown or pointerdown,
the link drag refused, and `--dialog` handled as for `click` (`rvf1-verifier/integration.txt`). That run is at
`eaaa9063`, and the commits after it add evidence files only (`r2-review/head-vs-verified.txt`).

- **Gates.** Every verdict passes `gate.py` except two that later rounds closed: r1-verifier (fail, V347-1) and
  r1-review (pass-with-fixes, R347-1) (`gates.txt`). The last verifier (rvf1-verifier) and the last reviewer
  (r2-review, which read the final diff) both pass with no blocking or should-fix finding.
- **Fix waves.** rf1 fixed V347-1: a drop over a banner or below a scroll box printed ok, and now refuses before the
  press. rvf1 fixed R347-1: a target half under a banner was refused at random in 5 of 12 loads, and now gets the
  release in 12 of 12 (`rvf1-verifier/repro/summary.txt`).
- **Test changes.** Since the tests commit `db50d574`, the branch adds 74 lines to `abx/tests/test_drag.py` and 42 to
  `stealth-check/t_abx.py` and removes or changes none. The branch has no merge commits. No ruling is needed
  (`r2-review/cdp-and-tests.txt`). `test_allowlist.py` is unchanged.
- **Merge rule.** `origin/main` is still the merge base `d2c53a0c`, so `git merge origin/main` changed nothing. The
  full unit suite then passes, 1192 tests (`rebased-tests.txt`).
- **Spot checks.** `rvf1-verifier/integration.txt` lines 220 to 228 and its summary line, `rvf1-verifier/repro/summary.txt`
  and `r2-review/mutant-no-watch.txt` (23 passed with the watch call removed) say what their verdicts claim.

## What changed

An agent can now drag with the pointer: reorder a list that sorts on pointer events, pan a map, or move a slider
thumb that takes no keys.

- `abx drag <eN> --to <eM>` releases over a point of `eM`. `abx drag <eN> --by <dx> <dy>` releases `dx` px right and
  `dy` px down from the press; negative numbers go left and up. One of the two is required.
- The pointer reaches the source as `click` does, with the same guards: hidden, covered, disabled, wheeled into view,
  and the cover checked again after the move. With `--by`, the press comes from a part of the source where the drop
  point is in the viewport too, when there is one.
- Before the press, abx works out the drop point and refuses one outside the viewport. Then come `mousePressed`
  (left, `buttons` 1), a 40 to 140 ms hold, `mouseMoved` with button left and `buttons` 1 along `human.mouse_path`
  (the click's Bezier path and timing), another hold, and `mouseReleased` at the drop point. abx sends only
  `Input.dispatchMouseEvent`, and `abx/tests/test_allowlist.py` is unchanged.
- A source that is, or sits in, an element with computed `-webkit-user-drag: element` (what `draggable=true` gives)
  is refused before any input and before the pacing turn:
  `error: drag: this page uses HTML5 drag-and-drop, which abx does not drive`.
- A press on a link, an image or selected text becomes Chrome's own drag, and the page gets a pointercancel and no
  release. Before the press, abx adds a `pointercancel` listener in its isolated world. When it fires, the drag exits
  1 with `error: drag: Chrome took the drag over as its own …`.
- A drag is one paced act, and `--dialog` answers a dialog the drop opens, as for `click`.
- `stealth-check/www/drag.html` is the new fixture. `probe.js` logs each pointer event sent while a button is down
  (`x.held`). `stealth-check/t_abx.py` gets `check_drag` with checks 303 to 309, run before the probe-wide checks.
- SKILL.md documents the command and adds it to the act-command list and the Sliders pattern. README.md,
  DESIGN-abx.md, TELLS.md (row C21) and DECISIONS.md (entry "#347") describe the command, its timing and its path.

## Proof

- **Red.** The tests commit adds 348 lines and removes none (`r1-coder/tests-untouched.txt`). At that commit 13 unit
  tests fail (`r1-coder/red-unit.txt`), and all seven integration checks fail: every `drag` is a usage error and the
  page is a 404 (`r1-coder/red.txt`). The tests commit changes nothing under `abx/abx`, so that run is main's abx on
  the branch's reproduction.
- **List.** `drag <Task 3> --to <Task 1>` leaves `Order: 3, 1, 2, 4` in 3 of 3 fresh loads (check 303,
  `r1-coder/integration.txt` line 221).
- **Pointer events.** In each of those drags the probe saw one trusted pointerdown, then 33 to 36 trusted
  pointermoves with `buttons` 1 that stray 4.1 to 11.1 px from the straight line over 384 to 425 ms at 235 to
  244 px/s, then one trusted pointerup, and no pointercancel (check 304, line 222).
- **Map and slider.** `--by 150 -60`, then `--by -200 40`, leave the map's offset at `150, -60` and then `-50, -20`.
  `--by 200 0` moves Volume from 20 to 70. Both hold in 3 of 3 loads (checks 305 and 306, lines 223 and 224).
- **HTML5 list.** `drag <Errand A> --to <Errand C>` exits 1 with the refusal, and the probe sees no mousedown and no
  pointerdown during it (check 307, line 225).
- **Link.** `drag <Meeting notes> --by 0 80` exits 1 with `error: drag: Chrome took the drag over as its own …`. The
  probe sees a pointerdown and a pointercancel and no pointerup, and the tab stays on drag.html (check 308, line 226).
- **Dialog.** On `drag.html?confirm`, a plain drag prints the confirm dismissed and the order stays `1, 2, 3, 4`. The
  same drag with `--dialog accept` prints it accepted, and the order becomes `3, 1, 2, 4` (check 309, line 227).
- **Pacing.** A unit test runs a whole drag on a paced site and finds one slot in `pacing.json`
  (`test_a_drag_is_one_paced_act`, `r1-coder/unit.txt`).
- **Mutants.** With the moves sent without the button, check 304 fails, and so do the map, slider and link checks,
  while the list still reorders (`r1-coder/mutants/moves-without-button.txt`). With no pointercancel check, only check
  308 fails (`no-pointercancel-watch.txt`). With no HTML5 check, only check 307 fails: the drag reaches the page, and
  the listener reports Chrome's drag after a mousedown (`no-html5-check.txt`).
- **Links and images.** The spike pressed, moved and released on 8 elements of a local page
  (`r1-coder/spike/spike.txt`). On a link, an image and a `draggable=true` box, the page got dragstart and
  pointercancel and no pointerup, and the tab stayed on its page. With `draggable=false`, with
  `-webkit-user-drag: none`, or with a dragstart listener that cancels it, the same input was a full pointer drag.
  DECISIONS.md records why abx does not refuse links and images before the drag.
- **Full runs.** The unit suite passes, 1187 tests (`r1-coder/unit.txt`). The lane A integration run gives 306 PASS,
  0 FAIL and 23 not exercised on a locked screen, exit 0 (`r1-coder/integration.txt`). The probe-wide checks read the
  four drag.html loads (lines 278 to 289).

## Fix wave rf1: the drop target (V347-1)

The round 1 verifier found that `drag --to` released over whatever covered or clipped the target and printed `ok`
(`r1-verifier/repro/compare.txt`). abx now takes the drop point from the part of the target's box that the viewport
and every box clipping it show, and runs the click's hit test there before the press (`Tab.drop_point`). A target
with no part shown is refused `off-screen`, and a covered one with the cover's name:
`error: drag: the drop target eN is not clickable (covered by span); nothing was pressed`.

- **Red.** Three new unit tests fail before the fix (`rf1-coder/red-unit.txt`). drag.html gains a Shelves section: a
  Box, a scroll box that shows the top 12 px of Shelf B, and a Tray under a Sale banner. With the abx at `eef485cf`,
  `drag <Box> --to <Shelf B>` drops on the Floor below the scroll box and `--to <Tray>` drops on the Sale banner, both
  exit 0, 5 of 5 runs (`rf1-coder/repro/shelves-summary.txt`).
- **Green.** With the fix, 5 of 5 runs drop on Shelf B, and `--to <Tray>` exits 1 with the refusal while the
  probe sees no pointer event (`shelves-summary.txt`). Integration checks 310 and 311 test the same two drags in 3
  fresh loads (`rf1-coder/integration.txt` lines 228 and 229).
- **Regression.** A rerun of every r1 verifier scenario changes only the four V347-1 rows
  (`rf1-coder/repro/compare.txt`). In this Chrome the verifier's scroll box shows none of Clip two's text: its
  scrollbars leave a client area 45 px tall, which ends 10.5 px above the text
  (`rf1-coder/repro/clip-two-debug.jsonl`), so `off-screen` is the right refusal there.
- **Full runs.** The unit suite passes, 1190 tests (`rf1-coder/unit.txt`). The integration run at `a12e4eac` gives
  308 PASS, 0 FAIL and 23 not exercised on a locked screen, exit 0 (`rf1-coder/integration.txt`). Since the tests
  commit, the branch adds 96 test lines and removes none (`rf1-coder/tests-untouched.txt`).

## Fix wave rvf1: a drop target partly under a banner (R347-1)

The code reviewer found that `drag --to` hit-tested one point of the target and refused when that point was covered.
A target half under a banner was refused on 5 of 12 fresh loads and got the release on the other 7
(`r2-verifier/repro/partial.txt`). After a covered point, abx now takes the next one from the largest part left above,
below, left or right of the box of the node it hit, 4 points at most (`Tab.drop_point`). A target the cover hides
everywhere is still refused before the press.

- **Red.** Two new unit tests fail before the fix: a target half under a banner, and one covered but for a strip below
  every first point (`rvf1-coder/red-unit.txt`). Four mutants each fail a drag test in 3 of 3 runs, among them more
  random points of the same part (`rvf1-coder/mutants.txt`).
- **Green.** On the reviewer's reproduction, 12 of 12 fresh loads drop on the half-covered target
  (`rvf1-coder/repro/partial.txt`). With the banner over all but the bottom 10 px, the abx at `ed6ce81b` refuses
  6 of 6 loads and the fix drops on the target in 6 of 6 (`rvf1-coder/repro/strip-base.txt`, `strip-branch.txt`).
- **Full runs.** The unit suite passes, 1192 tests (`rvf1-coder/unit.txt`). The integration run at `5388e925` gives
  308 PASS, 0 FAIL and 23 not exercised on a locked screen, exit 0. abx still refuses a drop on the Tray under its
  Sale banner (check 311, `rvf1-coder/integration.txt` line 228). This round adds 20 test lines and removes none
  (`rvf1-coder/tests-untouched.txt`).

## Unproven or not exercised

- The screen was locked for the whole session (`rvf1-verifier/screen-state.txt` shows `com.apple.loginwindow`), so
  the focus checks and the #233 prerender check are not exercised. The diff touches neither `chrome.py` nor the
  `cli.py` code around `restore_front`.
- On an unlocked screen, Chrome may hand a link or image drag to macOS, where it could follow the user's own mouse.
  The spike measured only the page's events, on a locked screen.
- Whether a person drags at the speed they point, and whether a detector scores the difference, is unmeasured
  (TELLS C21).
- A drop target in another frame than the source (R347-6) has no t_abx.py check. In the r2 verifier's repro, drops
  from the top page onto a pad in a same-origin frame and in a cross-site frame got the pointerup on the pad
  (`r2-verifier/repro/compare.txt`).

## Deferred

- #452: review nits R347-2 (the drop point passes through three callbacks), R347-3 (the unit fake reports a
  pointercancel with no watch armed), R347-5 (a loose assertion in the off-screen `--to` test) and R347-6 (a `--to`
  target in another frame). Source: `r2-review/verdict.json`.
- #451: every abx press gives the page pressure 0 with a button down, where a mouse gives 0.5. Main's clicks already
  do this; a drag's held moves do it too (`r1-verifier/repro/compare.txt`, `r1-verifier/repro/force.txt`).

## Decisions made without you

See DECISIONS.md, entry "#347: how `abx drag` presses, moves and releases": the `--to` and `--by` shape, links and
images left to the pointercancel check, the `--by` press point, the holds and the fixture.
See also the entry "#347 rf1: a `--to` drop target is cut to what shows and hit-tested": a covered or hidden drop
target is refused before the press, with no wheel. After a covered point, abx tries up to 3 more beside the cover
(rvf1).
The entry "#347 gatekeeper" records two rulings. Pressure 0 on a drag's held moves is a tell main already has on
every click's pointerdown, so it does not block this PR (#451). The four review nits go to #452.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restores, the abx tabs and tabs-journey frontmost checks) and the #233 prerender check", "what a pointer drag on a link or an image does on an unlocked screen (whether Chrome hands it to macOS, where it could follow the user's own mouse)"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at e3a19711: 1187 passed | pass | `r1-coder/unit.txt` |
| integration t_abx.py, lane A (CDP 9335, web 8771) at e3a19711, screen locked: 306 PASS, 0 FAIL, 23 not exercised, exit 0 | pass | `r1-coder/integration.txt` |
| issue proof (a), check 303 (integration.txt line 221): `drag <Task 3> --to <Task 1>` on the list sorted with pointer events exits 0 and the page shows `Order: 3, 1, 2, 4`, 3 of 3 fresh loads | pass | `r1-coder/integration.txt` |
| issue proof (a) probe, check 304 (line 222): per drag one trusted pointerdown, 33 to 36 trusted pointermoves with buttons=1 that stray 4.1 to 11.1 px from the straight line over 384 to 425 ms at 235 to 244 px/s, one trusted pointerup, no pointercancel | pass | `r1-coder/integration.txt` |
| issue proof (c), check 305 (line 223): `--by 150 -60` then `--by -200 40` on the map leave its offset at 150, -60 and then -50, -20, 3 of 3 loads | pass | `r1-coder/integration.txt` |
| issue proof (d), check 306 (line 224): `drag <Volume> --by 200 0` on a thumb that takes no keys moves its value from 20 to 70, 3 of 3 loads | pass | `r1-coder/integration.txt` |
| issue proof (b), check 307 (line 225): `drag <Errand A> --to <Errand C>` on the draggable=true list exits 1 with `error: drag: this page uses HTML5 drag-and-drop, which abx does not drive`; the probe saw no mousedown and no pointerdown during it, 3 of 3 loads | pass | `r1-coder/integration.txt` |
| link, check 308 (line 226): `drag <Meeting notes> --by 0 80` exits 1 with `error: drag: Chrome took the drag over as its own …`; the probe saw a pointerdown and a pointercancel, no pointerup; the tab stays on drag.html, 3 of 3 loads | pass | `r1-coder/integration.txt` |
| issue proof --dialog, check 309 (line 227): on drag.html?confirm the drop's confirm is dismissed by default (order stays 1, 2, 3, 4) and accepted with --dialog accept (order 3, 1, 2, 4) | pass | `r1-coder/integration.txt` |
| issue proof, pacing: test_a_drag_is_one_paced_act runs a whole drag on a paced site and finds one slot in pacing.json; test_allowlist.py passes and is unchanged | pass | `r1-coder/unit.txt` |
| probe-wide checks read the 4 drag.html loads (drag0 to drag2, dragconfirm): A1, B1, C1, B2, B5, C7/C11, C2 mousedown moves, C10, A4, A11 and B3 pass (lines 278 to 289) | pass | `r1-coder/integration.txt` |
| red first: at the tests commit db50d574, 13 unit tests fail (no drag command) and checks 303-309 all fail (every drag exits 2, the page is a 404) | pass | `r1-coder/red.txt` |
| tests-untouched: `git diff db50d574 -- abx/tests stealth-check/t_abx.py` is empty at e3a19711; the tests commit adds 348 lines and removes none | pass | `r1-coder/tests-untouched.txt` |
| main-vs-branch on the same reproduction: main's abx (the tests commit changes no file under abx/abx) fails all 7 drag checks with exit 2 (red.txt); the branch passes all 7 (draft-run.txt, integration.txt). Every check main has passes on the branch in the full run | pass | `r1-coder/red.txt` |
| mutants: moves sent without the button fail check 304 (and 305, 306, 308); no pointercancel check fails only 308; no HTML5 check fails only 307 | pass | `r1-coder/mutants/moves-without-button.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restores, the abx tabs and tabs-journey frontmost checks) and the #233 prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 23 NOT-EXERCISED. The diff touches no launch, focus or prerender code |
| what a pointer drag on a link or an image does on an unlocked screen (whether Chrome hands it to macOS, where it could follow the user's own mouse) | not-exercised | screen locked for the whole session (spike/screen-state.txt); the spike measured the page's events on a locked screen only (spike/spike.txt) |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration t_abx.py lane A (CDP 9335, web 8771) at 257384c2: the run was still in progress when this verdict was written; one FAIL so far (strip Dec 25, check_strip, a path the diff leaves unchanged), not yet repeated 3 times", "focus checks"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 257384c2: 1187 passed | pass | `r1-verifier/unit.txt` |
| tests-untouched: no change to abx/tests or t_abx.py after tests commit db50d574; tests commit removes 0 lines; no merges | pass | `r1-verifier/tests-untouched.txt` |
| issue proof (a): drag Task 3 --to Task 1 gives Order 3, 1, 2, 4 in 3 of 3 fresh loads; page saw 1 trusted pointerdown, 35-44 trusted pointermoves with buttons=1, 4.8-11.4 px off the chord, 193-238 px/s, 1 pointerup (read from the page by the verifier's own logger) | pass | `r1-verifier/repro/branch.txt` |
| issue proof (c)(d)(b) and dialog: map --by 150 -60 gives offset 150, -60; Volume --by 200 0 gives 20 -> 70; Errand A refused with the HTML5 message and no pointer or mouse event; confirm dismissed by default, accepted with --dialog accept; each 3 of 3 where repeated | pass | `r1-verifier/repro/compare.txt` |
| main-vs-branch, same scenarios: main exits 2 on every drag and leaves every page unchanged; abx click on vdrag.html sends the same pointer events on both | pass | `r1-verifier/repro/compare.txt` |
| integration t_abx.py lane A (CDP 9335, web 8771) at 257384c2: the run was still in progress when this verdict was written; one FAIL so far (strip Dec 25, check_strip, a path the diff leaves unchanged), not yet repeated 3 times | not-exercised | integration.txt is partial; repeat-strip/repeat.sh is ready but not run. Screen locked (screen-state.txt), load in loadavg.txt |
| focus checks | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow |

Findings:
- **V347-1** (blocking) Severity (b): `drag --to eM` drops on whatever covers or clips eM and prints ok. With a fixed banner over the target, `click` refuses it (`not clickable (covered by div)`), but `drag --to` exits 0 with the pointerup on the banner. With the target half hidden by its scroll box, 2 of 3 drags exit 0 with the pointerup on the element below the box. — repro/compare.txt rows 'vdrag --to a target under a fixed banner' and 'clipped by its scroll box 0-2'; raw repro/branch.jsonl; page repro/www/vdrag.html

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restores, the abx tabs and tabs-journey frontmost checks) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the fix commit a12e4eac's tree: 1190 passed | pass | `rf1-coder/unit.txt` |
| integration t_abx.py at a12e4eac on lane ports CDP 9342, web 8783-8792 (an orphaned r1-verifier Chrome held 9335), screen locked: 308 PASS, 0 FAIL, 23 not exercised, exit 0 | pass | `rf1-coder/integration.txt` |
| V347-1 proof, checks 310 and 311 (integration.txt lines 228 and 229): `drag <Box> --to <Shelf B>`, with 12 px of Shelf B shown by its scroll box, exits 0 and the page shows `Dropped on: shelf-b`; `drag <Box> --to <Tray>` under a Sale banner exits 1 with `error: drag: the drop target eN is not clickable (covered by span); nothing was pressed`, no pointer event, the page still shows shelf-b; 3 of 3 fresh loads | pass | `rf1-coder/integration.txt` |
| regression run, previous PR head eef485cf vs this fix on the same reproduction (drag.html Shelves, 5 runs each): before, every drop lands on the Floor or the Sale banner with exit 0; after, every drop lands on shelf-b and the Tray drag is refused with no pointer event | pass | `rf1-coder/repro/shelves-summary.txt` |
| regression run, every r1 verifier vrepro.py scenario at eef485cf (r1-verifier/repro/branch.jsonl) vs this fix (repro/after.jsonl): only the four V347-1 rows change (banner: refused, covered by div; Clip two: refused, off-screen, since its scroll box shows none of its text here, repro/clip-two-debug.jsonl) | pass | `rf1-coder/repro/compare.txt` |
| red first: the three new unit tests fail before the fix (drag exits ok over the banner, releases on the element below the scroll box, exits ok on a hidden target); 1187 others pass | pass | `rf1-coder/red-unit.txt` |
| tests-untouched: since the tests commit db50d574 the branch adds 96 test lines (test_drag.py 54, t_abx.py 42) and removes or changes none; no merges | pass | `rf1-coder/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restores, the abx tabs and tabs-journey frontmost checks) and the #233 prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 23 NOT-EXERCISED. The diff touches no launch, focus or prerender code |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restores, abx tabs and tabs-journey frontmost) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at b337c2d8 (PR head; origin/main d2c53a0c is the merge base, no merge needed): 1190 passed, test_allowlist.py among them and unchanged since the tests commit | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at b337c2d8, lane ports CDP 9342, web 8783-8789 (9335 held by the orphaned r1-verifier Chrome), screen locked: 308 PASS, 0 FAIL, 23 not exercised, exit 0; drag checks at lines 221-229 pass, V347-1 checks 310/311 at lines 228/229 (load: loadavg.txt, loadavg-end.txt; screen: screen-state.txt) | pass | `r2-verifier/integration.txt` |
| tests-untouched: since tests commit db50d574 the branch adds 96 test lines (test_drag.py 54, t_abx.py 42) and removes or changes none; the tests commit adds only; no merge commits, so no ruling is needed in DECISIONS.md | pass | `r2-verifier/tests-untouched.txt` |
| V347-1 re-check, drag.html Shelves at b337c2d8, 5 fresh loads: `drag <Box> --to <Shelf B>` (12 px of it shown by its scroll box) exits 0, page `Dropped on: shelf-b`, pointerup at y 724-725 inside the shown part; `drag <Box> --to <Tray>` under the Sale banner exits 1 `drag: the drop target eN is not clickable (covered by span); nothing was pressed`, no pointer event, page unchanged. Main's abx exits 2 on both (no drag command) | pass | `r2-verifier/repro/shelves.txt` |
| V347-1 re-check on the r1 verifier's own page (vdrag.html): the banner row now refuses `covered by div` (click refuses the same target the same way); the three scroll-box rows refuse `off-screen` before the press, with no pointer event, where r1 head released on the banner or below the box with exit 0 | pass | `r2-verifier/repro/compare.txt` |
| issue proof (a)-(d) and --dialog at b337c2d8 on drag.html, read from the page's own event log: list Order 3, 1, 2, 4 in 3 of 3 fresh loads with 1 trusted pointerdown, 36-46 trusted pointermoves with buttons=1, 7.3-9.5 px off the chord, 181-227 px/s, 1 pointerup; map offset 150, -60; Volume 20 -> 70; HTML5 Errand A refused with the issue's message and no pointer or mouse event; confirm dismissed by default, accepted with --dialog accept (also repro/compare.txt, raw repro/branch.jsonl) | pass | `r2-verifier/repro/proof.txt` |
| main-vs-branch regression run: r1 verifier's vrepro.py, 33 scenarios, main's abx (git archive d2c53a0c) vs b337c2d8, same www: main exits 2 on every drag and leaves every page unchanged; `abx click` on vdrag.html gives the same pointerup on both. Main does better than the branch on none. Branch head vs rf1 coder's after.jsonl (a12e4eac): 33 of 33 rows SAME (raw repro/main.jsonl, repro/branch.jsonl; load repro/loadavg-main.txt, repro/loadavg-branch.txt) | pass | `r2-verifier/repro/compare.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restores, abx tabs and tabs-journey frontmost) and the #233 prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 23 NOT-EXERCISED. The fix wave touches no launch, focus or prerender code |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 7e040648 (PR head; merge base is origin/main d2c53a0c, so no merge needed): 1190 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched since tests commit db50d574: 0 removed or changed lines in abx/tests and stealth-check/t_abx.py, no merges; test_allowlist.py unchanged vs main; no CDP method name added under abx/abx (drag uses Tab.mouse_event, i.e. Input.dispatchMouseEvent) | pass | `r1-review/cdp-and-tests.txt` |

Findings:
- **R347-1** (should-fix) drop_point hit-tests one random click_point of the target's shown part and refuses on a cover there. A drop target only partly under a banner (a sticky header over the top of a list item is common) is therefore refused at random: 5 of 12 fresh loads exit 1 `not clickable (covered by div)` while the other 7 drop on the target with ok. The refusal is safe (nothing pressed), but the agent gets a coin flip, and SKILL.md tells it a target 'under a banner' is refused, which reads as deterministic. — ../r2-verifier/repro/partial.txt (runs 0,3,6,8,10 refused; 1,2,4,5,7,9,11 ok, Dropped on: half); code page.py:1077-1080 picks one point and raises on its cover

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "07-review-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restores, the abx tabs and tabs-journey frontmost checks) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 5388e925's tree: 1192 passed (1190 before plus the two new drag tests) | pass | `rvf1-coder/unit.txt` |
| integration t_abx.py at 5388e925 on lane ports CDP 9341, web 8781-8787 (an orphaned Chrome from an earlier #347 run, scratchpad v347/it/run-20261222-142706, holds 9335), screen locked: 308 PASS, 0 FAIL, 23 not exercised, exit 0 | pass | `rvf1-coder/integration.txt` |
| issue proof, the nine drag checks (integration.txt lines 220 to 228) pass at 5388e925, among them check 311: `drag <Box> --to <Tray>`, with a Sale banner over all of the Tray, still exits 1 with `not clickable (covered …); nothing was pressed` and no pointer event, 3 of 3 loads | pass | `rvf1-coder/integration.txt` |
| regression run on the reviewer's reproduction (r2-verifier/repro/partial.py, a target whose top half sits under a fixed banner, 12 fresh loads): with one point (b337c2d8, r2-verifier/repro/partial.txt) 5 of 12 exit 1 `covered by div` and 7 drop on the target; at 5388e925, 12 of 12 exit 0 with `Dropped on: half` | pass | `rvf1-coder/repro/partial.txt` |
| regression run, base ed6ce81b vs the fix on a target the banner covers but for its bottom 10 px, below every first point (repro/strip.py, www/strip.html, 6 fresh loads each): base 6 of 6 exit 1 `covered by div` (repro/strip-base.txt); the fix 6 of 6 exit 0 with `Dropped on: half` | pass | `rvf1-coder/repro/strip-branch.txt` |
| red first: at ed6ce81b plus the tests commit b3e31368, the two new unit tests (a target half under a banner, and one covered but for a strip, 20 drags each) fail with `covered by div`; 21 others in test_drag.py pass | pass | `rvf1-coder/red-unit.txt` |
| mutants, each run 3 times on test_drag.py: one point only, random points of the same part (no cut), never refusing a covered target, and stopping at the first cover each fail a drag test in 3 of 3 runs | pass | `rvf1-coder/mutants.txt` |
| tests-untouched: since the tests commit db50d574 no test line is removed or changed; this round adds 20 lines to abx/tests/test_drag.py; no merges; test_allowlist.py unchanged vs origin/main; this round's code adds or removes no CDP method name | pass | `rvf1-coder/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restores, the abx tabs and tabs-journey frontmost checks) and the #233 prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 23 NOT-EXERCISED. The diff touches no launch, focus or prerender code |

### rvf1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "07-review-fix-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restores, tabs and tabs-journey frontmost) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at eaaa9063 (merge base = origin/main d2c53a0c, no merge needed): 1192 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| integration t_abx.py at eaaa9063, lane ports CDP 9346, web 8781-8787, screen locked: 308 PASS, 0 FAIL, 23 not exercised (all 23 screen-locked), exit 0; the nine drag checks (lines 220-228) pass, among them 228: a Tray under a banner over all of it is still refused with no pointer event | pass | `rvf1-verifier/integration.txt` |
| R347-1 fixed: drag --to a target partly under a fixed banner, fresh loads per run. Head eaaa9063: half 12/12, strip (bottom 10 px) 6/6, left half covered 6/6, middle band covered 6/6, banner of 12 links over the top half 6/6 exit 0 with `Dropped on: half`; a target the banner covers wholly is still refused 3/3 with `covered by div; nothing was pressed` and 0 presses. Before the fix (ed6ce81b) the same cases drop on the target in 5/12, 0/6, 3/6, 0/6, 2/6 | pass | `rvf1-verifier/repro/summary.txt` |
| R347-1 docs and tests: SKILL.md:335-337 says a covered target is refused and a partly covered one gets the release on the part that shows; DECISIONS.md:5157-5158 drops `nor tries a second point` and states the 4-point cut; DESIGN-abx.md:353 matches; two unit tests (half, strip; 20 drags each) pass | pass | `rvf1-verifier/docs-and-tests.txt` |
| tests-untouched since tests commit db50d574: no removed or changed line in abx/tests or stealth-check/t_abx.py, no merges; this wave adds 20 lines to test_drag.py (added lines only, no ruling needed); test_allowlist.py unchanged vs origin/main; no CDP method name added or removed under abx/abx in this wave | pass | `rvf1-verifier/tests-untouched.txt` |
| main-vs-branch regression: main has no drag command, so the comparison is the head before the fix wave (ed6ce81b) vs the fix on the same six cover cases; the fix does better on every partly covered case and equal on the wholly covered one | pass | `rvf1-verifier/repro/summary.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restores, tabs and tabs-journey frontmost) and the #233 prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 23 NOT-EXERCISED, each screen-locked. The fix wave touches no launch, focus or prerender code |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["focus checks and the #233 prerender check in the verifier's integration run"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at the PR head 62f89e3f (merge base is origin/main d2c53a0c, so no merge needed): 1192 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests-untouched since the tests commit db50d574: no removed or changed line in abx/tests or stealth-check/t_abx.py, no merges, only added lines (a1749e19, b3e31368); test_allowlist.py unchanged vs origin/main and passes; no CDP method name added under abx/abx (drag sends Input.dispatchMouseEvent, on the allowlist) | pass | `r2-review/cdp-and-tests.txt` |
| issue Done-when proof: the rvf1 verifier's integration run at eaaa9063, whose code equals the head (eaaa9063..HEAD adds evidence files only: head-vs-verified.txt): 308 PASS, 0 FAIL; lines 220-228 show (a) order 3, 1, 2, 4 in 3 of 3 loads with 1 trusted down, 37-44 trusted moves with buttons=1, 4.6-9.4 px off the chord, 177-221 px/s, 1 up; (c) offsets [150,-60] then [-50,-20]; (d) volume 20 to 70; (b) HTML5 list refused with the issue's text and no mousedown or pointerdown; the link drag exits 1; --dialog dismiss and accept both behave as for click | pass | `r2-review/../rvf1-verifier/integration.txt` |
| focus checks and the #233 prerender check in the verifier's integration run | not-exercised | screen locked: ../rvf1-verifier/screen-state.txt shows com.apple.loginwindow; the diff touches no launch, focus or prerender code |
