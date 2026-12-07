# #182 — click wheels a strip sideways to reach an item scrolled out of it

Coder round 1 and fix wave rf1 (after verifier r1). The gatekeeper completes this report after the verifier and
reviewer rounds.

## What changed
`Tab.click_node` (abx/abx/page.py) no longer hit-tests a click point outside the on-screen part of the element's
strip. The strip is the element's nearest ancestor with `overflow-x` auto|scroll and more to scroll, on its
containing-block chain (new isolated-world `STRIP_JS`). Once nothing cuts the point off vertically, `_wheel_across`
moves the pointer onto the strip on the point's row and wheels it with deltaX steps (`human.scroll_steps`, deltaY 0)
toward the middle of its on-screen part, then re-measures. The page itself is never wheeled sideways, so an element
off screen with no strip keeps `off-screen` (D9). `hover`, `type` and `upload` share the path. No new CDP method.
Docs: SKILL.md, DESIGN-abx.md, TELLS.md (C7, C11), DECISIONS.md. New fixture `stealth-check/www/strip.html`, five
`strip:` checks in t_abx.py, 13 unit tests in `abx/tests/test_strip_click.py`.

Fix wave rf1:
- **V2, a strip wider than its iframe (fixed, 82cd664).** `Tab.strip` returns the strip's on-screen part inside the
  viewport and every frame clip around the element's frame, not the viewport alone. Both the cut test and
  `_wheel_across` use it, so a point past the frame's edge is swiped into the part that shows, and the pointer stays
  inside the frame. The element's own scroll container does not bound the strip, because it may scroll with the strip
  (a board's lists; guard test plus mutant M2).
- **V1, a full-width scroll-snap carousel (no code change).** Measured: Chrome snaps the strip back to the nearest
  slide after every wheel step, so a 900 px snap strip never advances for any gesture size or cadence tried (0/60),
  and main's vertical wheel has the same limit (0/30). SKILL.md now says to use a snapping carousel's next/previous
  buttons. DECISIONS.md has the record; a follow-up issue is proposed.

## Proof
- Done-when, integration: `Dec 8` (past the strip's edge), `Dec 25` (past the viewport's edge; the page shows
  `picked 25`) and `Dec 3` (then left of the strip) are clicked after abx's own sideways wheel, with the page's dy
  unchanged. `Away button` (off screen, no scroller) is refused `off-screen` with no mousedown and no sideways wheel.
  A position:fixed menu item beside the strip is clicked with no sideways wheel. `probe: no scroll without wheel
  (C7/C11)` passes. The latest run is `rf1-coder/integration-run2.txt`: 141 PASS, 0 FAIL. Its run 1 had two FAILs,
  the open flakes #149 and #209 with their signatures.
- V2 on the same surface (`rf1-coder/v2-branch.txt`, `v2-pre.txt`, `v2-main.txt`): Dec 5, Dec 12 and Dec 20 in a
  700 px strip inside a 400 px iframe. Branch 9/9 clicked, outer page wheel 0. The pre-fix code refuses Dec 5 and
  Dec 20, and main refuses all nine.
- Main vs branch, r1 script (`r1-coder/repro-main.txt`, `r1-coder/repro-branch.txt`): main refuses Dec 8, Dec 25, a
  strip below a pane's fold, a scroll-snap card and an RTL strip item; the branch clicks all five kinds.
- Unit suite 678 passed (`rf1-coder/unit.txt`). Mutants: seven in r1 (`r1-coder/mutants.txt`) and two in rf1
  (`rf1-coder/mutants-v2.txt`). The tests diff since the tests commit is added lines only
  (`rf1-coder/tests-untouched.txt`).

## Unproven / not-exercised
- The 5 focus checks: screen locked (`rf1-coder/screen-state.txt`). The diff does not touch launch or focus code.
- Real sites: none used. Whether a detector scores deltaX wheels without momentum is unmeasured (TELLS.md C7).
- Left as on main (`r1-coder/gaps-branch.txt`): slotted cards in a shadow-DOM carousel, a strip around an `<iframe>`,
  a fixed button inside a vertical pane shown outside it.
- A snap carousel whose slides are wider than about two wheel steps (V1, `rf1-coder/snap-proto.txt`). A same-document
  ancestor narrower than the strip that clips it is not counted (rf1 C1, inferred from the code).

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
