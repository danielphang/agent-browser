# #182 click wheels a strip sideways to reach an item scrolled out of it

Status at merge (code head 060e1bd, reviewed at c8dc8d2 with no code change since; origin/main f69465b already in the
branch, so `git merge origin/main` was a no-op): **merged under the merge rule, before any loop cap.** No blocking
finding and no failed check is open. The last verifier round (r2) passed with no finding, and the review round (r1)
passed with four nits. The verifier r1 should-fix findings V1 and V2 were handled in fix wave rf1 and re-checked by r2.
The six open nits are tracked in #263.

## What changed

- `abx/abx/page.py`: `Tab.click_node` no longer hit-tests a click point outside the on-screen part of the element's
  strip. The strip is the nearest ancestor with `overflow-x` auto|scroll and more to scroll, on the element's
  containing-block chain (new isolated-world `STRIP_JS`; an absolute box skips static ancestors, a fixed box escapes
  them all). `Tab.strip` bounds it by the viewport and every frame around the element (rf1, V2). Once nothing cuts the
  point off vertically, `_wheel_across` moves the pointer onto the strip on the point's row and wheels it with deltaX
  steps (`human.scroll_steps`, deltaY 0) toward the middle of its on-screen part, then re-measures. The page itself
  is never wheeled sideways, so an element off screen with no strip keeps `off-screen` (D9). `hover`, `type` and
  `upload` share the path. No new CDP method: `Input.dispatchMouseEvent` mouseWheel already carried deltaX.
- Docs: `skills/browser/SKILL.md` (strips are swiped; a snapping carousel may not move, use its next/previous
  buttons), DESIGN-abx.md, TELLS.md (C7, C11: the deltaX shape and its residual), DECISIONS.md.
- Tests: tests commits 24f540f and c5bfaa9 add `abx/tests/test_strip_click.py`, the fixture
  `stealth-check/www/strip.html` and five `strip:` checks in `stealth-check/t_abx.py`. rf1 adds two V2 tests and
  one board guard test (added lines only). The fixture fix f73fc05 (5 lines: `id=status` shadowed by
  `window.status`, a fixed menu over Dec 8's spot) is ruled accepted in DECISIONS.md by verifier r1.

## Proof

| claim | main (f69465b) | branch | evidence |
|---|---|---|---|
| Done-when, integration: Dec 8 (past the strip's edge), Dec 25 (past the viewport's edge) and Dec 3 (then left of the strip) are clicked after a sideways wheel, dy unchanged; Away button (no scroller) refused `off-screen` with no mousedown and no sideways wheel; the fixed menu item clicked with no sideways wheel; probe `no scroll without wheel (C7/C11)` | 136 PASS / 0 FAIL (no strip checks) | 141 PASS / 0 FAIL, all five `strip:` checks PASS at the reviewed code | `r2-verifier/integration-main.txt`, `r2-verifier/integration-run3.txt` lines 106-110, 144, 419 |
| Done-when end to end by hand: Dec 25 clicked, page shows `picked 25`, page wheel dx 0 -> 2352 with dy 0 | refused | clicked | `r2-verifier/hunt-branch.txt` |
| same reproduction, main vs branch (15 click/hover commands) | refuses 11 the branch clicks | main does better on none | `r2-verifier/main-vs-branch.txt`, `r1-coder/repro-main.txt`, `r1-coder/repro-branch.txt` |
| V2: a strip wider than its iframe (3 geometries x 3 sequences x 3 trials) | 8/27, only items already visible | 27/27, the frame saw dx only, the outer page no wheel (pre-fix code 9/27) | `r2-verifier/v2r2-main.txt`, `v2r2-branch.txt`, `v2r2-pre.txt` |
| the new tests are red without the fix | 5 strip-click tests fail as the issue reports; V2 tests fail on the pre-fix code | pass | `r1-coder/red.txt`, `r1-coder/red-added.txt`, `r2-verifier/red-on-prefix.txt` |
| full unit suite after `git merge origin/main` (macOS) | | 678 passed | `rebased-tests.txt` |
| no test line removed or changed after the tests commit | | 0 in `abx/tests` and `t_abx.py`; no merge commits; fixture change ruled accepted | `gatekeeper/tests-untouched.txt`, DECISIONS.md "Test-change ruling (verifier r1, #182)" |

## Merge rule at the gatekeeper

| condition | state | evidence |
|---|---|---|
| (1) no open blocking finding, no failed check in the last verifier (r2) and last reviewer (r1) verdicts | holds: r2 gate pass (0 findings), r1-review gate pass (4 nits) | `gates.txt` |
| (2) a reviewer read the final diff | holds: r1-review read c8dc8d2; nothing outside `evidence/` and DECISIONS.md's gatekeeper note changed since | `gatekeeper/tests-untouched.txt` |
| test-change rule | holds: 0 removed or changed test lines; the fixture's 5 changed lines are ruled | `gatekeeper/tests-untouched.txt` |
| (3) unit suite after `git merge origin/main` | holds: already up to date with f69465b, 678 passed on macOS | `rebased-tests.txt` |
| (4) REPORT.md proves the Done-when | holds | Proof table above |

Spot checks of raw files the last two verdicts cite: `r2-verifier/integration-run3.txt` (the five strip lines PASS,
probe line 144 PASS, SUMMARY 141 PASS 0 FAIL), `r2-verifier/unit.txt` (678 passed), `r2-verifier/main-vs-branch.txt`
(branch clicks where main refuses), `r1-review/tests-untouched.txt` (0 removed lines, no merges, no code change since
6473831). Each says what its verdict claims (`gatekeeper/spot-check.txt`).

## Unproven / not-exercised

- The five focus checks (front restored after launch, no focus steal, front restored after new-tab clicks): the
  screen was locked (`com.apple.loginwindow`) before every integration run (`r2-verifier/screen-state.txt`,
  `rf1-coder/screen-state.txt`). The diff does not touch `chrome.py` launch or focus code, or `cli.py`.
- Real sites: none used. Whether a detector scores deltaX wheels without momentum or stray deltaY is unmeasured
  (TELLS.md C7 residual).
- A full-width scroll-snap carousel does not advance under abx's wheel steps (V1; vertical snap on main too). Closed
  in this PR with a SKILL.md sentence only; measured cause and direction in #262.
- Left as on main (`r1-coder/gaps-main.txt`, `gaps-branch.txt`): slotted cards in a shadow-DOM carousel and a fixed
  button inside a vertical pane shown outside it (#261); a strip around an `<iframe>`; a same-document ancestor
  narrower than the strip that clips it (rf1 C1, inferred).
- Integration flakes seen on this branch and on main: the #164 V1 and RV1 type checks (#209, RV1 added there,
  `r2-verifier/flakes.txt`).

## Deferred

- #263: nits R1 (a vertical list's computed overflow-x can mask the board strip, unreproduced), R2 (two rect shapes in
  `click_node`), R3 (frame chain recomputed per pass), R4 (the swipe pointer is not hit-tested, unreproduced), V3
  (`off-screen` wording where a strip cannot move), V4 (about 12 s for an item 4200 px along a strip).
- #262: scroll-snap containers (V1, rf1 C2). #261: flat-tree and containing-block walks (r1 coder C4).

## Decisions made without the user

- The strip is found by a separate `STRIP_JS` on the containing-block chain, not by widening `SCROLLER_JS`; the page
  is never wheeled sideways; the element's own vertical scroll container does not bound the strip (DECISIONS.md #182
  entry, conservative choices 1-5 and rf1).
- V1 closed with SKILL.md guidance and no code change, since a fix needs new gesture input (a stealth decision).
- Gatekeeper: nits tracked in #263 instead of another fix wave (not at a cap, none blocking or should-fix); two snap
  proposals merged into #262; the RV1 flake added to #209 rather than a new issue (DECISIONS.md, gatekeeper note).

## Gates

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal, front restored after new-tab clicks)"], "blocking": 0, "should_fix": 0, "nit": 6, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: 24f540f adds abx/tests/test_strip_click.py (8 tests), stealth-check/www/strip.html and 5 t_abx.py strip checks; red at main's page.py: the 5 strip-click tests fail as the issue reports (`covered by body` past the strip's edge, `off-screen` past the viewport's edge, below the fold, in a pane), the 3 refusal guards pass. c5bfaa9 adds 2 tests (a strip wider than the viewport, a strip inside an iframe), red on main too (red-added.txt) | pass | `r1-coder/red.txt` |
| full unit suite (cd abx && uv run pytest -q) at 82833ab: 675 passed | pass | `r1-coder/unit.txt` |
| issue proof (Done-when), integration at f73fc05: `Dec 8` (past the strip's edge), `Dec 25` (past the viewport's edge, page shows `picked 25`) and `Dec 3` (then left of the strip) clicked after abx's own sideways wheel, page dy unchanged; `Away button` (off screen, no scroller) refused `off-screen` with no mousedown and no sideways wheel; the fixed menu item beside the strip clicked with no sideways wheel; `probe: no scroll without wheel (C7/C11)` PASS. Same in both runs | pass | `r1-coder/integration.txt` |
| integration t_abx.py (lane A, screen locked), two runs on the same code: run 1 140 PASS / 1 FAIL (#34 wait-popup, open flake #149, same 5.6 s signature), run 2 141 PASS / 0 FAIL; 5 not exercised each | pass | `r1-coder/flakes.txt` |
| main-vs-branch regression run, same repro.py (throwaway Chrome 9335, 1200x1459): main refuses Dec 8 (`covered by body`), Dec 25, a strip below a pane's fold, a scroll-snap card and an RTL strip item (`off-screen`); the branch clicks all of them with scrollNoWheel=0; both refuse the off-screen button and both click the fixed menu item and an absolute dropdown that escapes its strip (no sideways wheel on the branch) | pass | `r1-coder/repro-branch.txt` |
| tests-untouched diff: git diff 24f540f -- abx/tests stealth-check/t_abx.py = 83 added lines (c5bfaa9), 0 removed or changed | pass | `r1-coder/tests-untouched.txt` |
| mutants: each of 7 rules broken alone (deltaY instead of deltaX, no vertical-first rule, the strip's whole box instead of its on-screen part, no frame origin offset, no on-screen guard, no pointer move onto the strip, press while cut off) fails at least one test; unmutated 10 passed | pass | `r1-coder/mutants.txt` |
| focus checks (front restored after launch, no focus steal, front restored after new-tab clicks) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before every run; t_abx.py printed NOT-EXERCISED for these 5 checks in both runs. The diff does not touch launch or focus code. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal, front restored after new-tab clicks)"], "blocking": 0, "should_fix": 2, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at 711471f: 675 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at 711471f (lane A, screen locked): 141 PASS, 0 FAIL, 5 not exercised; all five `strip:` checks and `probe: no scroll without wheel (C7/C11)` PASS | pass | `r1-verifier/integration.txt` |
| issue proof (Done-when) end to end: strip.html opened behind index.html; `Dec 25` clicked, page shows `picked 25`, page wheel dx 0 -> 2350 with dy 0; `Away button` (off screen, no scroller) refused `off-screen`, no mousedown, no sideways wheel; then Dec 30 and Dec 1 (gestures past the strip's end and start) clicked, URL still strip.html (no history swipe); probe scrollNoWheel=0. Same in t_abx.py | pass | `r1-verifier/hunt-branch.txt` |
| main-vs-branch regression run, same hunt.py and same www (main = git archive origin/main f69465b): main refuses Dec 25, Dec 30, Long 40, Long 80, Slide 3, Corner, Blk 9, hover Hov 9, framed Dec 25 and narrow-framed Dec 5/Dec 12; the branch clicks Dec 25, Dec 30, Dec 1, Long 40, Long 80, Corner, hover Hov 9, framed Dec 25, narrow-framed Dec 12 and refuses the rest as main does; main does better on no case | pass | `r1-verifier/hunt-main.txt` |
| tests-untouched: git diff c5bfaa9 HEAD -- abx/tests stealth-check/t_abx.py is empty; 0 removed test lines since 24f540f; fixture strip.html change f73fc05 ruled accepted in DECISIONS.md by this verifier | pass | `r1-verifier/tests-untouched.txt` |
| CDP allowlist: the diff adds no CDP method call; test_allowlist.py unchanged and passing | pass | `r1-verifier/allowlist.txt` |
| focus checks (front restored after launch, no focus steal, front restored after new-tab clicks) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before every run; t_abx.py printed NOT-EXERCISED for these 5 checks. The diff does not touch launch or focus code. |

Findings:
- **V1** (should-fix) Full-width scroll-snap carousel (x mandatory, 300 px slides in a 300 px strip; a common hero/card carousel): `Slide 3` is refused `error: not clickable (off-screen)` after one 210 px sideways gesture in 2 of 3 fresh attempts; `Slide 2` was clicked 3 of 3. The page's wheel counter shows only one gesture (dx 210) on each refusal, so after that gesture click_node re-measured the same box and stopped. The gesture is clamped to 0.7 of the strip's width (210 px), less than one snap step, so the snap can bring the strip back. SKILL.md tells agents to treat a repeated `off-screen` as a bot trap, so the agent gets misleading advice. Main also refuses (`covered by body`), so this is not a regression; the tests have no snap strip whose slides are as wide as the strip. Small sample (3 tries): the rate is not measured, and the cause (per-tick snap-back vs a re-measure before the snap settles) is inferred, not proven — hunt-branch.txt (== H: click e138 Slide 3 exit=1 off-screen, wheel dx 8574 -> 8784); hunt2-branch.txt (== S: Slide 2 x3 ok dx=210; Slide 3 #1 exit=1 off-screen dx=210, #2 ok dx=420); hunt-main.txt (Slide 3 covered by body); pages/strip-hunt.html (#snap)
- **V2** (should-fix) A strip inside an iframe narrower than the strip (strip.html, 700 px strip, in a 400 px iframe): the strip's on-screen part is bounded by the viewport, not by the frame box that `clips` returns. `Dec 20` is wheeled across 16-17 scroll steps and then refused `off-screen` 2 of 2 times; `Dec 5` (inside the strip's x range but past the frame's edge) is refused with no sideways wheel 2 of 2. Inferred cause: `cut` goes false as soon as the point is inside the strip's x range left of the viewport edge, but past the frame's edge, so the vertical branch runs, nothing moves and the loop stops. `Dec 12` happened to be wheeled to the strip's middle, which is inside the frame (8 of 8 clicked). Main refuses all of these, so not a regression; the coder's iframe unit test uses a strip that fits its frame. DECISIONS.md (4) says a strip inside an iframe works, which holds only when the frame shows the whole strip — hunt2-branch.txt (== N2: Dec 12 x6 ok; Dec 20 x2 exit=1 off-screen, scrolls=17/16); hunt-branch.txt (== N: Dec 5 x2 off-screen, wheels=2 scrolls=0); hunt-main.txt (== N: all refused); pages/strip-frame-narrow.html

### rf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code-fix-wave", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal, front restored after new-tab clicks)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) on the tree committed as 060e1bd (code 82cd664, docs then uncommitted, identical): 678 passed (675 + 3 added) | pass | `rf1-coder/unit.txt` |
| integration t_abx.py on the tree committed as 060e1bd (lane A, screen locked), run 2: 141 PASS, 0 FAIL, 5 not exercised; all five `strip:` checks and `probe: no scroll without wheel (C7/C11)` PASS. Run 1 (integration.txt, same code) had 139 PASS / 2 FAIL, both known open flakes with their signatures: #149 (#34 wait-popup not adopted, wait 5.6 s) and #209 (#164 V1 key window caught the previous command's keyup ('u','e','latefield')); neither path is touched by this diff | pass | `rf1-coder/integration-run2.txt` |
| V2 proof, same surface: strip.html's 700 px strip in a 400 px iframe (pages/strip-frame-narrow-log.html), Dec 5 / Dec 12 / Dec 20 x3 each, pointer persisting between commands: branch clicks 9/9, frame saw dx only (dy 0), the outer page got no wheel (outer wheel dx=0 dy=0), scrollNoWheel=0. Pre-fix dca15f4 (v2-pre.txt) refuses Dec 5 0/3 and Dec 20 0/3; main f69465b (v2-main.txt) refuses all 9 | pass | `rf1-coder/v2-branch.txt` |
| main-vs-branch regression run on the V2 repro (same v2.py, same www, main = git archive origin/main f69465b): main does better on no case (main 0/9, branch 9/9) | pass | `rf1-coder/v2-main.txt` |
| verifier's own hunt2.py at the fixed code: N2 Dec 12 6/6 and Dec 20 2/2 clicked (before the fix, repro-before.txt: 0/8, wheels=0 in the frame); S (V1, no code change) unchanged: Slide 2 2/3, Slide 3 1/2 | pass | `rf1-coder/repro-after.txt` |
| tests first for V2: db09d80 adds 2 tests (a point past the edge of a frame narrower than its strip; a far item with the pointer left beside the frame), red on dca15f4 with `off-screen`; f44d6d6 adds a guard test (a card in a list that scrolls with its board) that passes before and after the fix | pass | `rf1-coder/red-v2.txt` |
| mutants: M1 strip bounded by the viewport only (the r1 code) fails both V2 tests; M2 strip bounded by every rect in clips, the element's own scroll container included (V2's suggested fix) fails the board test; page.py restored | pass | `rf1-coder/mutants-v2.txt` |
| tests-untouched: git diff c5bfaa9 HEAD -- abx/tests stealth-check/t_abx.py stealth-check/www/strip.html = 69 added lines in test_strip_click.py, 0 removed or changed; no ruling needed | pass | `rf1-coder/tests-untouched.txt` |
| CDP allowlist: the diff adds no CDP call (test_allowlist.py unchanged, passes in the suite) | pass | `rf1-coder/unit.txt` |
| focus checks (front restored after launch, no focus steal, front restored after new-tab clicks) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before every run; t_abx.py printed NOT-EXERCISED for these 5 checks in both runs. The diff does not touch launch or focus code. |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal, front restored after new-tab clicks)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at 6473831: 678 passed | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at 6473831 (lane A, screen locked), run 3: 141 PASS, 0 FAIL, 5 not exercised; all five `strip:` checks and `probe: no scroll without wheel (C7/C11)` PASS. Runs 1 (140/1) and 2 (139/2) failed only the #164 V1 and RV1 type checks, each with the open #209 signature (the key list starts with the previous command's last keyup, e.g. ('u','e','latefield')); this diff does not touch typing. Base rate across every saved t_abx.py run in evidence/: V1 FAIL 22/110, RV1 FAIL 17/107, on main runs too (flakes.txt). Main's own run at f69465b: 136 PASS / 0 FAIL (integration-main.txt; 136 = 141 minus the 5 strip checks main lacks) | pass | `r2-verifier/integration-run3.txt` |
| issue proof (Done-when) end to end at 6473831: strip.html behind index.html; Dec 25 clicked, page shows `picked 25`, page wheel dx 0 -> 2352 with dy 0; `Away button` (off screen, no scroller) refused `off-screen` with dx unchanged and no mousedown; Dec 30 and Dec 1 clicked, URL still strip.html; probe scrollNoWheel=0, mousedowns d25, d30, d1. Same in t_abx.py run 3's five strip checks | pass | `r2-verifier/hunt-branch.txt` |
| main-vs-branch regression run, same scripts and www (main = git archive origin/main f69465b): (1) r1's hunt.py, 15 click/hover commands lined up by compare.py: main does better on none; branch clicks 11 that main refuses, both refuse Away button and Blk 9 (V3 wording); (2) the V2 re-check v2r2.py (3 new frame geometries x 3 sequences x 3 trials): branch 27/27, main 8/27 and pre-fix dca15f4 9/27, all their successes being items already visible without a swipe (main's one miss is O Dec 3 half cut by the frame, the #181 clip path). The fix wave makes nothing worse than r1: r1 vs r2 branch differ only on N.1/N.3 (V2, now clicked) and H.3 (V1 snap, flaky) | pass | `r2-verifier/main-vs-branch.txt` |
| tests-untouched: no merge commits on the branch; the fix wave's test commits db09d80 and f44d6d6 add 69 lines to abx/tests/test_strip_click.py and remove or change 0 (no ruling needed); the strip.html 5/5 diff since c5bfaa9 is f73fc05, ruled accepted in DECISIONS.md by r1. The two V2 tests fail on the pre-fix code with `off-screen` and the board guard test passes there (red-on-prefix.txt) | pass | `r2-verifier/tests-untouched.txt` |
| focus checks (front restored after launch, no focus steal, front restored after new-tab clicks) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before every run; t_abx.py printed NOT-EXERCISED for these 5 checks in all three runs. The diff does not touch launch or focus code. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at c8dc8d2a (code identical to the r2-verified 6473831): 678 passed | pass | `r1-review/unit.txt` |
| tests-untouched: 0 removed or changed lines in abx/tests and stealth-check/t_abx.py since tests commit 24f540f7 (branch commits only, no merge commits); the strip.html fixture change f73fc05 is ruled in DECISIONS.md by verifier r1 | pass | `r1-review/tests-untouched.txt` |
