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

**Review r1 finding and what rvf1 did.** R287-R1-1 (blocking, a new automation tell): rf1's box read after each step
made the next step go out the moment Chrome answered it, and Chrome answers only between the page's tasks. On a page
busy 400 ms of every 450, 15-19 of about 20 steps reached the page 0-8 ms after a long task ended and almost none
during one (main: 3 just after, 11-18 inside; `r1-review/busytell.txt`, `rvf1-coder/busytell-head-before.txt`). Each
step now waits its 30-90 ms gap before it goes out instead of after, so the gap follows the read. That also covers the
first step of each burst, which went out the moment the hit tests before it answered, on main too (main's 3). Since the
read now comes right after the step, before Chrome moves the box (11-14 ms later), the box is re-read every 16 ms
instead of 40: with 40 the idle far click took 0.95 s longer than main's (`rvf1-coder/timing-poll40.jsonl`).

**Proof.** `rf1-coder/regression-main-vs-branch.txt`: on 13 scenarios at 1200x800 and 1440x900, the fix lands every far
act that main or r1 lands, and moves less than either wherever something else moves. `rf1-coder/red.txt`: the five new
unit tests fail on r1 HEAD 8aca9a50; `rf1-coder/mutants.txt`: removing any one part of the fix fails at least one of
them. `rf1-coder/integration.txt`: t_abx.py at 4cc60df5, 205 PASS, 1 FAIL (#164 V1, open #209's flake), 5 not exercised;
checks 199-206 pass 3 of 3 runs each, and no check main passes fails here but #209's (`rf1-coder/compare-it.txt`). The
common far click costs the same: far.html median 5.54 s against main's 5.51 s, interleaved n=8 (`rf1-coder/timing.txt`).
After rvf1: on the reviewer's own reproduction, 0 of about 20 steps reach the page just after a long task and 18-22 land
inside one, against main's 3 and 11-15, every far click landing (`rvf1-coder/busytell-after.txt`). The new unit test
fails at r1 review HEAD (14 steps) and on main (4) and passes 30 of 30 (`rvf1-coder/red.txt`, `main-long-tasks.txt`,
`unit.txt`); the gap after the read alone fails it (`rvf1-coder/mutant-gap-after-read.txt`). Unit 749 passed.
`rvf1-coder/integration.txt`: t_abx.py at 9625e1e4, 205 PASS, 1 FAIL (check 114, #164 RV1: its keys start with check
113's last keyup, open #209's mechanism; it passed in the rf1 and r2 runs), 5 not exercised; checks 199-206 pass. The
idle far click now costs 0.2 s more: far.html median 5.78 s against main's 5.57 s, n=8 (`rvf1-coder/timing.txt`).

**Gatekeeper (merge rule).** The last verifier (rvf1, round 4) and last reviewer (r2) gates pass with no blocking
finding and no failed check (`gates.txt`). The rvf1 verifier's integration run at ef3c9f79 is 206 PASS, 0 FAIL,
5 not exercised; checks 199-206 pass 3 of 3 runs each (`rvf1-verifier/integration.txt`), and no check main passes
fails here (`rvf1-verifier/compare-it.txt`). The r2 reviewer read the final code (9625e1e4); only evidence and docs
commits follow it. Since the tests commit 92289a1d the branch adds 114 test lines and removes or changes none, with no
merge commits, so nothing needs a ruling (`tests-untouched.txt`). `git merge origin/main` was already up to date at
debea4a4, and the full unit suite on macOS is 749 passed (`rebased-tests.txt`).

**Unproven / not exercised.** The focus and frontmost checks: the screen was locked (com.apple.loginwindow) for every
integration run (`rf1-coder/screen-state.txt`, `rvf1-coder/screen-state.txt`, `rvf1-verifier/screen-state.txt`). The
diff does not touch launch or focus code (`chrome.py` and `cli.py` are unchanged; the code change is `page.py` only).
Targets inside iframes are wheeled as on main (#244). On a busy page the per-step read costs one step per long task
(busytell 18-21 s against main's 15-17 s). The issue's Done-when says the map's zoom stays unchanged; the branch
holds it to one wheel step at most where the map lies under the first point tried (see the decisions below).

**Deferred.**
- #323: a map drawn as many tile nodes still ends `off-screen` after two lost steps (`maptiles` rows in
  `rf1-coder/regression-main-vs-branch.txt` and `r2-verifier/regression-main-vs-branch.txt`; main: off-screen after a
  whole burst), plus review nits R287-R2-2 (the `click_node` docstring over-claims `ate` on the cover path) and
  R287-R2-3 (reader load of the `moved`/`ate` closure) from `r2-review/verdict.json`.
- #324: V287-RVF1-1 and R287-R2-1. On a busy page abx input lands just after a long task ends, on main too
  (`rvf1-verifier/busyphase-table.txt`, `rvf1-coder/busypress.txt`), and the branch sends one wheel step per long task
  (`r2-review/gaps.txt`; detectability unproven).
- R287-R2-4 (this report and the PR body predated the rvf1 verifier) is fixed by this report.

**Decisions made without the user** (DECISIONS.md "#287", "#287 fix wave", "#287 review fix wave 1" and "#287 merged
with open nits deferred to #323 and #324"):
- The map's zoom moves one step at most, not none: seeing a wheel listener needs `DOMDebugger.getEventListeners`,
  off the allowlist. The issue's Done-when ("the map's zoom stays unchanged") holds only where the first point tried
  is off the map; the orchestrator may amend it.
- A focused element counts only when it does not hold the target (V287-2 also offered "only inputs").
- The wheel point is jittered; points in a frame are not judged; the covered-in-place wheel (#174) gets no step check.
- The gap goes before each wheel step, for every caller (`scroll` and the sideways strip keep their 30-90 ms spacing);
  the box is re-read every 16 ms, not 40, to keep the idle cost near the box's own 11-14 ms delay.
- Merged before the loop cap with five nits open, deferred to #323 and #324 (none is blocking or should-fix).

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

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on branch HEAD 3fa1af8a (clean tree): 748 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at HEAD 3fa1af8a (lane A, screen locked): 205 PASS, 1 FAIL, 5 NOT-EXERCISED. The one FAIL is #164 V1 with open issue #209's signature: the command typed into latefield2 correctly and only the first key in the window is the previous command's keyup ('u','e','latefield'), the 300 ms lead pad #209 describes (pre-existing on main). Checks 199-206 (#287) all PASS 3 of 3: grid=0, nav=0, guests=12, map zoom 11 (check 202), skipmain and grid90 grid=0, maptall zoom 10, gridfull off-screen with grid 81-107 (one step) | pass | `r2-verifier/integration.txt` |
| focus and frontmost checks in t_abx.py | not-exercised | screen locked: frontmost com.apple.loginwindow before the run (screen-state.txt); 5 checks NOT-EXERCISED in integration.txt |
| tests untouched: git log -p --first-parent --no-merges 92289a1d..HEAD -- abx/tests stealth-check/t_abx.py has 81 added lines and 0 removed or changed (7015f5e2 only); no merge commits on the branch, so no DECISIONS.md ruling is due. map.html's one changed line is a CSS comment in a fixture page | pass | `r2-verifier/tests-diff.txt` |
| issue proof, unit (Done-when): HEAD's test_wheel_point.py 9 passed on the branch; against main debea4a4's abx 8 failed (1 passed: the keep-the-pointer guard); against r1 8aca9a50 the 5 fix-wave tests fail | pass | `r2-verifier/proof-unit.txt` |
| issue proof, end to end (Done-when): real CLI, headless Chrome 158, local pages, 1200x800 and 1440x900, 3 fresh loads each: grid, sidenav, longform, map far acts land 24 of 24 on the branch (grid=0, nav=0, guests=12 name=Ana, zoom 10) vs 0 of 24 on main (off-screen; grid/nav 499 or 569, guests 6-7, zoom 5-6); t_abx checks 199-202 PASS | pass | `r2-verifier/regression-main-vs-branch.txt` |
| main vs branch regression, same reproduction, 15 scenarios x 2 sizes x 3 runs each code: every far act main lands the branch lands (far, farjank, farbusy: 6 of 6 each on both); no scenario where main moves less of the wrong thing; t_abx: the only gating check PASS on main (r1-coder/it-red) and not PASS here is the #209 flake line | pass | `r2-verifier/regression-main-vs-branch.txt` |
| t_abx per-check comparison main (r1-coder/it-red) vs this run | pass | `r2-verifier/compare-it.txt` |
| no new automation tell in the fix wave: no CDP method name or input event type on a changed line of 8aca9a50..4cc60df5 abx/abx; the new reads (DOM.getContentQuads per step, DOM.getNodeForLocation, DOM.resolveNode, Runtime.callFunctionOn in the abx world) are allowlisted; test_allowlist.py 5 passed | pass | `r2-verifier/tells.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "fail", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 1, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at branch HEAD 6cdd508d (code = 4cc60df5): 748 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests untouched after the tests commit 92289a1d: git log -p --first-parent --no-merges 92289a1d..HEAD -- abx/tests stealth-check/t_abx.py has no removed or changed line; no merge commits; origin/main is already in the branch | pass | `r1-review/tests-diff.txt` |
| no CDP method name or input event type on a changed line of abx/abx (origin/main...HEAD); test_allowlist.py 5 passed | pass | `r1-review/tells.txt` |

Findings:
- **R287-R1-1** (blocking) The per-step box read paces the wheel to the page's main thread. DOM.getContentQuads is answered on the renderer main thread, so after each step abx waits until any long task ends and then sends the next step at once. A page can see this with a passive wheel listener and performance.now(): on a page busy 400 ms of every 450 ms, main's wheel steps are timestamped inside a busy window 12-13 of 20-21 times (3 within 8 ms after one ends); the branch's 0-1 of 20-21, with 15-19 of them within 8 ms after a busy window ends and gaps of exactly 450/451 ms or multiples (the page's own period). A person's wheel is timed by their hand, not by the page's tasks, so input that never arrives during a long task and always right after one is a new, cheap-to-probe signal (a detector can make its own long tasks while the user scrolls). TELLS.md's '1 ms' claim holds only on an idle page. No CDP method or event type is new; the tell is timing. — busytell.txt (main vs fix, 4 runs each, all far clicks ok; e.g. main 'wheels=20 inbusy=12 justafter=3 gaps=68,442,428,...', fix 'wheels=21 inbusy=0 justafter=19 gaps=450,450,451,451,904,...'); page www-extra/busytell.html; script tellrepro.py. Consistent with r2-verifier farbusy timing (r2-verifier/regression-main-vs-branch.txt: 18.9-24.3 s vs main 15.75-16.65 s).

### rvf1-coder — coder (review fix wave rvf1) round 3

gate: `{"gate": "pass", "stage": "06-code", "round": 3, "role": "coder (review fix wave rvf1)", "failed_checks": [], "not_exercised": ["focus and frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 9625e1e4 (working tree = HEAD for abx/): 749 passed, exit 0; test_wheel_point.py 10 passed in 30 of 30 repeats | pass | `rvf1-coder/unit.txt` |
| new test red before the fix: test_no_wheel_step_reaches_the_page_just_after_one_of_its_long_tasks_ends fails at a01bd311 (14 steps within 8 ms after a task ends) and on main debea4a4 (4: the first step of each burst); the other 9 pass | pass | `rvf1-coder/red.txt` |
| the gap only after the read (step, read, gap) fails the new test 10 of 10 on the first step of each burst, so the gap goes before each step | pass | `rvf1-coder/mutant-gap-after-read.txt` |
| main vs branch on the finding's reproduction (reviewer's tellrepro.py and busytell.html unchanged, 4 runs each interleaved): branch 0 of 20-22 steps within 8 ms after a long task, 18-22 inside one; main 3 and 11-15; r1 HEAD before 17-18 and 0 (busytell-head-before.txt); every far click lands on both | pass | `rvf1-coder/busytell-after.txt` |
| main vs branch, idle far click: far.html interleaved n=8, 1440x900: median 5.78 s fix vs 5.57 s main vs 5.54 s r1 HEAD, 24 of 24 land (with the 40 ms re-read, 6.37 s vs 5.42 s, n=4: timing-poll40.jsonl) | pass | `rvf1-coder/timing.txt` |
| integration t_abx.py at 9625e1e4 (lane A, screen locked): 205 PASS, 1 FAIL, 5 not exercised. The FAIL is check 114 (#164 RV1) with open #209's signature: its keys start with check 113's last keyup ('u','e','latefield2') caught by the 300 ms lead pad, and the combobox got its one click and its keys (Banana); it passed in the rf1 and r2 runs. Checks 199-206 (#287, the issue's proof) all PASS; no other check main passes fails | pass | `rvf1-coder/integration.txt` |
| focus and frontmost checks in t_abx.py | not-exercised | screen locked: frontmost com.apple.loginwindow before the run (screen-state.txt); 5 checks NOT-EXERCISED in integration.txt |
| t_abx comparison: main (r1-coder/it-red) vs this run and r2's: the only check PASS on main and not here is the #209-signature check; the 8 #287 checks go FAIL or new to PASS | pass | `rvf1-coder/compare-it.txt` |
| tests untouched since the r1 tests commit 92289a1d: 114 added lines, 0 removed or changed (7015f5e2 and a79dacff only); no merges, so no ruling is due | pass | `rvf1-coder/tests-diff.txt` |
| no new automation tell from the change: no CDP method name and no input event type on a changed line of a79dacff..9625e1e4; test_allowlist.py 5 passed | pass | `rvf1-coder/tells.txt` |

### rvf1-verifier — verifier (re-check after review fix wave rvf1) round 4

gate: `{"gate": "pass", "stage": "06-verify", "round": 4, "role": "verifier (re-check after review fix wave rvf1)", "failed_checks": [], "not_exercised": ["focus and frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD ef3c9f79: 749 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| R287-R1-1 on the reviewer's own reproduction, unchanged (tellrepro.py, busytell.html), main vs fix interleaved 2x2 runs each: fix justafter 0 of 19-22 wheels and inbusy 16-21 (r1 branch was 15-19 and 0-1); main justafter 3, inbusy 12-15; every far click lands on both | pass | `rvf1-verifier/busytell-recheck.txt` |
| the fix wave's test proves the finding: test_no_wheel_step_reaches_the_page_just_after_one_of_its_long_tasks_ends fails with page.py from a01bd311 (steps at 400, 850, ... ms) and passes at HEAD in 10 of 10 runs | pass | `rvf1-verifier/red-recheck.txt` |
| main vs branch, wheel phase after a long task (busyphase.html, 4 runs each interleaved, n=82 main / 84 fix): no wheel within 8 ms after a task on fix (main 12 of 82); every wheel on both sides falls 2-134 ms after a task ends (fix 33-111, median 83; main 2-134, median 62), so the branch adds no phase cluster main lacks beyond narrowing main's band | pass | `rvf1-verifier/busyphase-table.txt` |
| integration t_abx.py at HEAD ef3c9f79 (lane A, screen locked): 206 PASS, 0 FAIL, 5 not exercised, exit 0; the #287 wheel checks and 'far target: page wheel-scrolled then clicked' PASS | pass | `rvf1-verifier/integration.txt` |
| main vs branch t_abx comparison (main = r1-coder/it-red, the r1 tests on main debea4a4): 0 checks PASS on main and not PASS here; the 8 #287 checks FAIL or new on main, PASS here | pass | `rvf1-verifier/compare-it.txt` |
| focus and frontmost checks in t_abx.py | not-exercised | screen locked: frontmost com.apple.loginwindow before the run (screen-state.txt); 5 NOT-EXERCISED lines in integration.txt |
| tests untouched since the tests commit 92289a1d: 114 added lines, 0 removed or changed; the fix wave adds 33 lines only; no merges, so no ruling is due | pass | `rvf1-verifier/tests-diff.txt` |
| no new CDP method or input type in the fix wave's code diff a01bd311..HEAD (only sleep order and the re-read interval change); test_allowlist.py 5 passed | pass | `rvf1-verifier/tells.txt` |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at branch HEAD 3639518a (code 9625e1e4), local macOS: 749 passed, exit 0 (includes the issue's unit proof test_pointer_resting_over_a_side_pane_that_scrolls_is_moved_off_it_and_the_far_click_lands) | pass | `r2-review/unit.txt` |
| tests untouched after the tests commit 92289a1d: git log -p --first-parent --no-merges 92289a1d..HEAD -- abx/tests stealth-check/t_abx.py has 114 added lines and 0 removed or changed; no merge commits on the branch (origin/main is the merge-base), so no ruling is due | pass | `r2-review/tests-diff.txt` |
| no CDP method name or input event type on a changed line of abx/abx (origin/main...HEAD); test_allowlist.py 5 passed | pass | `r2-review/tells.txt` |
| branch head and base recorded (HEAD 3639518a, origin/main debea4a4 = merge-base, no merges) | pass | `r2-review/head.txt` |
