# #287: a far act wheels the page, not what the pointer rests on

**Goal.** When `click`, `hover` or `type` must wheel a far target into view, the wheel goes from a point where it moves
the target's container (the page, or the target's own scroll box). It never goes to another scroll box under a resting
pointer, and never to the focused field. The far act lands in one command and nothing else on the page moves, or, where
something takes the wheel unseen (a map that zooms), it moves one wheel step at most.

**What was broken.** `Tab._wheel_toward` kept the pointer wherever it rested inside the wheel area (the whole viewport
for a page scroll), or picked a random point, without asking what was under it. After a click in a data grid or a fixed
sidebar, the wheel scrolled that box. The target's box never moved, and `click_node` said `off-screen`. After `type`
into a number field, the wheel stepped its value. A map that zooms on the wheel ate it the same way.

**Fix (r1, then fix wave rf1).** `Tab._wheel_point` hit-tests each candidate point (`DOM.getNodeForLocation`) and runs
`WHEEL_JS` on the node there. A point passes only when the node is in the page's own document, outside a focused element
that does not hold the target, and its scroll container is the one to move. Candidates are where the pointer rests, then
near the target's column from the middle row out, then just inside the area's four edges. Each is judged first together
with the points whose content the wheel will carry under it, because a wheel step goes to whatever is under the pointer
when it fires. The target's box is re-read after every step. A step that left it in place ends the burst, and the node
that took it is never wheeled from again in that act. After such a step, abx wheels only from a point that passes, else
`off-screen`. No new CDP method, no new input event type, no page-visible script.

**Verifier r1 findings and what rf1 did.** V287-1 (blocking): when no point passed, r1 wheeled the same wrong box again
and scrolled it twice as far as main (gridfull 998 vs 499). Now it gets one step (87-119) and the act is `off-screen`,
as on main. V287-2: a focused `<main tabindex=-1>` made every point fail; skipmain now lands 6 of 6 (r1 0 of 9). V287-3:
a grid across every middle row; grid90 now lands 6 of 6 with grid=0 (r1 6 of 9; its misses scrolled the grid 998).
V287-4: the map's zoom went 11 -> 5 or 6 where the map lies under the first point tried; now 11 -> 10 (map and
map.html?tall, 12 of 12). Fixing it showed that a first-step-only check let a map or grid scroll up under the pointer
mid-burst (maptall zoom 3 or 4, grid90 grid=401), so every step is checked and candidates are judged along their path.
The first integration run of the wave then exposed an r1 fault: over a file input the hit node is its shadow root, which
`SCROLLER_JS` passed to `getComputedStyle` (check 171 failed with a TypeError; r1 fails the same in a headless 1200x800
window, `rf1-coder/upload-shadowroot.txt`). It now starts at the node only when that is an Element.

**Proof.** `rf1-coder/regression-main-vs-branch.txt`: on 13 scenarios at 1200x800 and 1440x900, the fix lands every far
act that main or r1 lands, and moves less than either wherever something else moves. `rf1-coder/red.txt`: the five new
unit tests fail on r1 HEAD 8aca9a50; `rf1-coder/mutants.txt`: removing any one part of the fix fails at least one of
them. `rf1-coder/integration.txt`: t_abx.py at 4cc60df5, 205 PASS, 1 FAIL (#164 V1, open #209's flake), 5 not exercised;
checks 199-206 pass 3 of 3 runs each, and no check main passes fails here but #209's (`rf1-coder/compare-it.txt`). The
common far click costs the same: far.html median 5.54 s against main's 5.51 s, interleaved n=8 (`rf1-coder/timing.txt`).

**Unproven / not exercised.** The focus and frontmost checks (screen locked, `rf1-coder/screen-state.txt`). A map drawn
as many tile nodes (Leaflet) still ends `off-screen` after two lost steps (`maptiles` rows; main: off-screen after a
whole burst), proposed as a follow-up issue. Targets inside iframes are wheeled as on main (#244).

**Decisions made without the user** (DECISIONS.md "#287" and "#287 fix wave"):
- The map's zoom moves one step at most, not none: seeing a wheel listener needs `DOMDebugger.getEventListeners`,
  off the allowlist. The issue's Done-when ("the map's zoom stays unchanged") holds only where the first point tried
  is off the map; the orchestrator may amend it.
- A focused element counts only when it does not hold the target (V287-2 also offered "only inputs").
- The wheel point is jittered; points in a frame are not judged; the covered-in-place wheel (#174) gets no step check.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit 92289a1d on main's page.py: the 3 behaviour tests in test_wheel_point.py fail with NotClickable('off-screen') (pane, focused field, map); the keep-the-pointer guard passes on main as intended; 740 others pass | pass | `r1-coder/red.txt` |
| Done-when 'on main the same checks fail': full t_abx.py at the tests commit 92289a1d (main's code): exactly the 4 new checks 199-202 FAIL (grid scrollTop 1022, nav 941 with 1 of 3 runs passing only once the nav hit its end, guests 12 -> 1 or 2, zoom 11 -> 0), 198 PASS, 5 not exercised | pass | `r1-coder/integration-red.txt` |
| reproduction on main, real CLI on a throwaway headless Chrome 158 (1200x800): 12 of 12 far acts `off-screen` (grid=499, nav=499, guests 12 -> 6, zoom 11 -> 5) | pass | `r1-coder/repro-main.txt` |
| full unit suite at the fix commit 3c1bbd51: 743 passed | pass | `r1-coder/unit.txt` |
| issue proof (unit, Done-when): test_wheel_point.py at 3c1bbd51, a fake page whose wheel scrolls a side pane under the resting pointer: the click lands; also the focused number field and the map that eats a wheel; 4 passed | pass | `r1-coder/proof-unit.txt` |
| issue proof (integration, Done-when, t_abx checks 199-202 at 3c1bbd51): grid.html, sidenav.html, longform.html, map.html, 3 of 3 runs each: the far click/type exits 0 in one command, the page scrolled, grid=0, nav=0, guests=12 name=Ana; map zoom stayed 11 in 3 of 3 | pass | `r1-coder/integration.txt` |
| full integration run at 3c1bbd51: 202 PASS, 0 FAIL, 5 not exercised (focus checks, screen locked), exit 0 | pass | `r1-coder/integration.txt` |
| tests untouched after the tests commit: `git diff 92289a1d -- abx/tests stealth-check/t_abx.py` is empty | pass | `r1-coder/tests-diff.txt` |
| main vs branch regression: same t_abx.py, both full runs: 205 gating checks, 4 differ (the #287 checks, FAIL on main, PASS on the branch), 0 PASS on main but not on the branch; the headless repro is 12 of 12 ok on the branch (repro-branch.txt) vs 0 of 12 on main | pass | `r1-coder/regression-main-vs-branch.txt` |
| focus and frontmost checks in t_abx.py | not-exercised | screen locked (frontmost com.apple.loginwindow, screen-state.txt); 5 checks reported NOT-EXERCISED in integration-red.txt and integration.txt |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks in t_abx.py"], "blocking": 1, "should_fix": 3, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on branch HEAD 030ab4d9 (clean tree under abx/): 743 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at 030ab4d9 (lane A, screen locked), two runs: run 1 200 PASS 2 FAIL, run 2 201 PASS 1 FAIL, 5 not exercised each. Every FAIL is #164 V1/RV1 with open issue #209's signature (the key list starts with the previous command's keyup ('u','e','latefield'/'latefield2')); RV1 passes in run 2, both pass in the coder's run at the same code. Checks 199-202 (#287) PASS in both runs, map zoom 11 in 6 of 6; 'probe: no scroll without wheel' and C10 PASS in both | pass | `r1-verifier/integration.txt` |
| integration run 2 (same HEAD, alone), for the #209 flake | pass | `r1-verifier/integration-run2.txt` |
| focus and frontmost checks in t_abx.py | not-exercised | screen locked: frontmost com.apple.loginwindow before both runs (screen-state.txt); 5 checks NOT-EXERCISED in integration.txt and integration-run2.txt |
| tests untouched: git log -p --first-parent --no-merges 92289a1d..HEAD -- abx/tests stealth-check/t_abx.py is empty (no merges); the tests commit itself only adds lines (117+49, 0 removed), so no DECISIONS.md ruling is due | pass | `r1-verifier/tests-diff.txt` |
| issue proof, unit (Done-when): test_wheel_point.py 4 passed on the branch; the same file against main debea4a4's abx: 3 failed (side pane, focused number field, map) with NotClickable off-screen, 1 passed (the keep-the-pointer guard) | pass | `r1-verifier/proof-unit.txt` |
| issue proof, end to end (Done-when): real abx CLI, throwaway headless Chrome 158, local pages, 1200x800 and 1440x900, 3 fresh loads each: grid, sidenav, longform, map far acts ok 24 of 24 on the branch (grid=0, nav=0, guests=12 name=Ana) vs 0 of 24 on main (off-screen; grid/nav 499 or 569, guests 12 -> 5..7, zoom 11 -> 5 or 6) | pass | `r1-verifier/regression-main-vs-branch.txt` |
| main vs branch regression on the issue's reproduction and on t_abx.py: no gating check PASS on main (r1-coder/it-red) is lost on the branch except the #209 flake lines; the 4 #287 checks go FAIL -> PASS; the common far click (far.html, no inner scroller) is ok 6 of 6 on both, 4.79-5.59 s main vs 5.20-5.45 s branch (n=6 each, within main's own spread) | pass | `r1-verifier/regression-main-vs-branch.txt` |
| no new automation tell: no added or removed line names a CDP method or input event; the new path calls DOM.getNodeForLocation, DOM.resolveNode, Runtime.callFunctionOn (all on the allowlist) and runs WHEEL_JS in the abx isolated world; input stays mouseMoved/mouseWheel | pass | `r1-verifier/tells.txt` |

Findings:
- **V287-1** (blocking) When no candidate point passes _wheel_point, the new one-more-try after a stalled wheel wheels again from main's unjudged fallback: with `away`, keep is False, so the pointer goes to human.click_point(area), the middle 60% of the viewport, which is over the same wrong scroller. On a page where a far act fails on both, the branch scrolls the wrong box twice as far as main. skipmain.html (grid.html inside the common `<main tabindex=-1>` skip-link target; a click on a role=button row with no tabindex focuses <main>): main off-screen with grid=499 (1200x800) / 569 (1440x900), branch off-screen with grid=998 / 1138, 6 of 6 runs. grid90.html failures show the same doubling (998 vs 499). — regression-main-vs-branch.txt rows 'skipmain' and 'grid90'; raw runs in repro.jsonl and repro-{main,branch}-{1200x800,1440x900}.txt; page www-extra/skipmain.html, www-extra/grid90.html
- **V287-2** (should-fix) Any focused element counts as taking the wheel, so a focused container rejects every point inside it. The skip-link pattern `<main tabindex=-1>` gets focus from any click on non-focusable content inside it (a clickable div row), and then no point qualifies: the fix does not apply and the far act stays off-screen, 0 of 6 on the branch (as on main), with the grid scrolled (see V287-1). — regression-main-vs-branch.txt row 'skipmain' (state shows focus=main); www-extra/skipmain.html
- **V287-3** (should-fix) Candidates are only in the target's column. A full-width scroller that covers rows 0.1..0.9 of the viewport (a data grid 88vh tall, grid90.html) leaves no approved point, so the fallback wheels the grid: the far click lands 1 of 3 at 1200x800 (3 of 3 at 1440x900, where row 0.1 falls above the grid); main 0 of 6. — regression-main-vs-branch.txt row 'grid90'; www-extra/grid90.html
- **V287-4** (should-fix) The issue's Done-when says the map's zoom stays unchanged. It holds in the t_abx Chrome (zoom 11 in 6 of 6 across both runs) only by geometry: in a headless 1200x800 or 1440x900 window the middle row lies over the map and the branch zooms it 11 -> 5 or 6 in 6 of 6 runs, as main does. Not blocking under Severity (c): the Done-when's enumerated t_abx pages are the three others, the coder recorded the limit in DECISIONS.md, and the t_abx check passes. The issue names store locators in its user impact, so the map still takes a full wheel burst before the retry. — regression-main-vs-branch.txt rows 'map' (branch zoom=5/6, clicked=allstores); integration.txt and integration-run2.txt check 202 detail (zoom 11)

### rf1-coder — coder (fix wave rf1) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (fix wave rf1)", "failed_checks": [], "not_exercised": ["focus and frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 4cc60df5 (working tree = HEAD for abx/): 748 passed, exit 0 | pass | `rf1-coder/unit.txt` |
| new tests red before the fix: the 5 tests this wave adds to test_wheel_point.py fail on r1 HEAD 8aca9a50 (r1's own 4 pass); on main 8 of 9 fail (the keep-the-pointer guard passes); on the fix 9 passed in 10 of 10 repeats | pass | `rf1-coder/red.txt` |
| each part of the fix removed (6 mutants: no fallback stop after a lost step, no step check, first-step check only, no path check, no edge points, lost node not kept) fails at least one new test | pass | `rf1-coder/mutants.txt` |
| integration t_abx.py at 4cc60df5 (lane A, screen locked): 205 PASS, 1 FAIL, 5 not exercised. The FAIL is #164 V1 with open #209's signature (its keys start with the previous command's keyup ('u','e','latefield')); checks 199-206 (#287) all PASS, 3 of 3 runs each; probe-wide 'no scroll without wheel' and C10 PASS | pass | `rf1-coder/integration.txt` |
| focus and frontmost checks in t_abx.py | not-exercised | screen locked: frontmost com.apple.loginwindow before the run (screen-state.txt); 5 checks NOT-EXERCISED in integration.txt |
| tests untouched since the r1 tests commit: git log -p --first-parent --no-merges 92289a1d..HEAD -- abx/tests stealth-check/t_abx.py has 81 added lines and 0 removed or changed (7015f5e2 only); no merges, so no ruling is due | pass | `rf1-coder/tests-diff.txt` |
| issue proof (Done-when), end to end: real CLI, headless Chrome 158, 1200x800 and 1440x900, 3 fresh loads each: grid, sidenav, longform and map far acts land 24 of 24 (grid=0, nav=0, guests=12 name=Ana, zoom 11 -> 10) vs main 0 of 30; t_abx checks 199-202 PASS | pass | `rf1-coder/regression-main-vs-branch.txt` |
| issue proof (Done-when), unit: a fake page whose wheel scrolls a side pane under the resting pointer, the click lands (test_wheel_point.py, 9 passed) | pass | `rf1-coder/red.txt` |
| verifier findings closed on the same reproduction: V287-1 gridfull (no point wheels the page): grid moves one step (87-119) and off-screen, vs main 499/569 and r1 998/1138; V287-2 skipmain 6 of 6 (r1 0 of 9); V287-3 grid90 6 of 6 with grid=0 (r1 6 of 9, misses at grid=998); V287-4 map and map.html?tall zoom 11 -> 10 in 12 of 12 (main 5 or 6 on both; r1 5 or 6 on map, -7 to -4 on map.html?tall); t_abx checks 203-206 PASS | pass | `rf1-coder/regression-main-vs-branch.txt` |
| main vs branch regression: on all 13 scenarios x 2 sizes the fix lands every far act main or r1 lands and moves less than either where anything else moves; in t_abx no gating check PASS on main (r1-coder/it-red) fails at 4cc60df5 except the #209 flake; far.html timing interleaved n=8: median 5.54 s fix vs 5.51 s main vs 5.44 s r1 (main sd 0.32 s) | pass | `rf1-coder/regression-main-vs-branch.txt` |
| t_abx comparison main vs both runs of this wave (compare_it.py) | pass | `rf1-coder/compare-it.txt` |
| far-act timing, interleaved, n=8 per code | pass | `rf1-coder/timing.txt` |
| no new automation tell: no CDP method name and no input event on a changed line in 8aca9a50..4cc60df5; the new reads are DOM.getContentQuads, DOM.getNodeForLocation, DOM.resolveNode, Runtime.callFunctionOn (all allowlisted, test_allowlist.py 5 passed), WHEEL_JS in the abx isolated world | pass | `rf1-coder/tells.txt` |
