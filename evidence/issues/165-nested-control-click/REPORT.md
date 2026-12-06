# #165 A click on a card ref never presses the card's own button

## Status: left open, PR #208 back to draft (gatekeeper, burn-down loop 4)

The merge rule does not hold. The last verifier (`rvf1-verifier`) and the last reviewer (`r2-review`) each fail on
two blocking findings. Both are Severity (a): main presses the element where the branch refuses, on the same
reproduction. Gates for every round are in `gatekeeper/gates.txt`, and the raw lines checked are in
`gatekeeper/spot-check.txt`. The loop cap was not reached, so there is no POSTMORTEM. The next round is a fix wave.

- **V1 / B1, a frame's own scrollbar.** The clip for an iframe is its `<iframe>` content box, scrollbars included.
  For a point within a pixel left of or above the frame's classic scrollbar, `cover()` tests the pixel after the
  point on the scrollbar and refuses `covered by html`. Main presses `#t` there, and so does a raw press. At dpr 2,
  3 of 3 points regress. At dpr 1, 1 of 3 regresses (`rvf1-verifier/frame-edge.txt`, re-run in `r2-review/frame-edge.txt`).
- **V2 / B2, a scaled scroll container.** `SCROLLER_JS` returns `clientWidth`/`clientLeft`, which are layout pixels,
  next to `getBoundingClientRect`, which is drawn pixels. Under `zoom` or `transform: scale` above 1, the clip covers
  1/k of the drawn container. A point in the rest is refused `off-screen` where main presses it. That is 12 of 12
  cases across 6 shapes at dpr 1 and 2 (`rvf1-verifier/clip-shapes.txt`, `r2-review/clip-shapes.txt`).
- **Recommended fix (r2 reviewer, prototyped in the reviewer's scratchpad only).** Only main's pixel
  (floor x, floor y) decides a cover. The other pixels may only find the element's own control (rf2 F1), and a
  foreign hit there is skipped. `edge` and the `SCROLLER_JS` client-area change then go back to main. The prototype
  matched main on every V1, V2, R1 and edge case, and it keeps F1 and the Done-when (`r2-review/proto/`). The
  coder's fix wave must reproduce this on the branch.

**What holds at this head.** The issue's Done-when proof passes. Red shoe was clicked 20 of 20 on the card (main
pressed Add to cart 8 of 20). Blue shoe was refused by name. The inner Add to cart by its own ref was pressed
(`rvf1-verifier/repro-HEAD.txt`, `r2-review/head-card-red40.txt`). The unit suite passed 593. `t_abx.py` gave
129 PASS and 0 FAIL, with all 15 #165 checks passing (`rvf1-verifier/unit.txt`, `rvf1-verifier/integration.txt`).
There is no new CDP method and no TELLS change.

**Test changes.** All are ruled. Since the tests commit b289a91, the only changed test lines are
`abx/tests/test_frames.py:222-223`. They went `int` to `round` in 22b9397 (ruled by the r2 verifier, DECISIONS.md)
and back to main's `int` in 5495a12 (ruled by the rvf1 verifier). Against main the branch removes or changes 0 test
lines. There are no merge commits (`gatekeeper/tests-diff.txt`).

**Not exercised.** The 3 focus/frontmost checks in `t_abx.py` did not run because the screen was locked in every
round (`*/screen-state.txt`). The diff does not touch `chrome.py` launch/focus code or the `restore_front` flow in
`cli.py`.

**Deferred and filed** (not #165 regressions, main has each one): #209, a flaky #164 V1 check whose key window
catches the previous keyup. #210, a menu item's shortcut hint pressed about 1 in 6 times. #211, an onclick
preventDefault span inside a native link card. #212, a press within a pixel of a classic scrollbar landing on it
while abx prints ok. The r2 nits N1-N4 (dense ternary at `page.py:109`, the hit-list assertion and stale docstring
in `test_nested_control.py`, an unreproduced cold-start refusal, a long DECISIONS entry) stay with the next fix wave.

**Decisions made without the user.** The PR is turned back to draft and the issue is left open for the next loop,
because two blocking findings remain before the cap. The two duplicate menu-hint proposals were filed as one issue
(#210). The onclick-span proposal was retitled without "Follow-up to #165", because it is not a deferral at a cap.

## Change at 5495a12 (the rvf1 coder's account, corrected by the gatekeeper where later rounds measured otherwise)

**What changed.** `abx click <card ref>` hit-tested a random point in the card and accepted any node inside it. A click
on a product card (`- link "Red shoe"`) could therefore press the card's own `Add to cart` button while abx printed `ok`.
Now (rvf1, fix commit 5495a12):

- `COVER_JS` walks from the hit node up to the clicked element. If it crosses another control on the way (`a[href]`,
  button, input, select, textarea, summary, `[onclick]` except inside a native link, or an ARIA role the snapshot
  lists), the point belongs to that control: `covered by its own <role> "<name>"`. Four exceptions follow.
  1. A control with the element's name (`aria-label` first, else its text) is the element, like a link that only
     wraps its button.
  2. A menu item, tab or tree item stands for its link, and for a control whose name begins its own (a menu item's
     "Open" before its "Ctrl+O").
  3. A combobox, textbox, searchbox or spinbutton stands for its field.
  4. A user-agent or closed shadow tree counts as its host.

  Anything else inside is separate: a checkbox's terms link, an option's Remove button, a tab's close button.
- `click_node` draws another point for a press, up to 10 points, then refuses and presses nothing. A hover takes the
  first point, because the pointer is still on the element.
- `cover()` hit-tests the whole pixels on both sides of the point (floor and ceil of x and of y, up to 4), and every
  one must pass. A press lands on whatever meets the device pixel that starts at the point. That model predicted 80
  of 80 presses across eight edges (`rf2-coder/edges-dpr2.txt`). Main tested `int(x)`, and rf1 `round(x)`. Each
  missed an edge on one side, so a press half a pixel from an own button could still land on it and print `ok`.
- The pixel after the point is tested only if it starts before the edge of what shows the point: the viewport, the
  scroll container's client area or the frame (rvf1, review R1). rf2 tested it one pixel past the last visible row,
  where Chrome finds no node, so a click there raised a raw `CDPError` and pressed nothing where main pressed. A scroll
  container now clips at its client area, inside its borders and scrollbars, so a point just left of a classic
  scrollbar is pressed as on main.

There is no new CDP method, and TELLS.md is unchanged. SKILL.md, DESIGN-abx.md and DECISIONS.md ("#165") describe the
rule.

**Proof.** Every shape uses the same reproduction on main 8495ad2 and on the branch (`rf2-coder/main-vs-branch.txt`).
Main's runs are the r2 verifier's, at the same SHA with the same scripts.

| shape | main 8495ad2 | branch 33c90bf |
|---|---|---|
| card, its button the bottom half (20 clicks) | Add to cart 10, all `ok` | card 20 |
| card its button fills | Buy now 3 of 3, `ok` | refused by name, nothing pressed |
| the inner button by its own ref | pressed 3 of 3 | pressed 3 of 3 |
| hover on either card | `ok` 3 of 3 | `ok` 3 of 3 |
| menu item: link + hint (10) | link 8, hint 2 | link 9, hint 1 |
| icon-only image tile (10) | cart pressed 6 | tile 10 |
| row with an `onclick` Delete span (10) | Delete pressed 3 | row 10 |
| tab: link + close (10) | link 10 | link 10 |
| `type` into an ARIA 1.1 combobox wrapper / a contenteditable (3 each) | typed 3 / 3 | typed 3 / 3 |
| native link whose content is an `onclick` div (10) | followed 10 | followed 10 (rf1 refused 10) |
| checkbox whose label holds a terms link (10) | terms link 6, `ok` | checkbox 10 (rf1: terms 6) |
| listbox option holding a Remove button (10) | Remove pressed 7 | option 10 |
| 11 px tile, its cart's top on a half pixel (30) | not run (20 of 30 on the whole-pixel version) | tile 30 (rf1: cart 3) |

R1, the last pixel that shows the element: 14 points at 1x and 2x, the point forced, with a raw CDP press as ground
truth (`rvf1-coder/edge-table.txt`, raw `edge-main-vs-branch.txt`). Before rvf1 the branch raised `CDPError` or
refused in 6 cases where main pressed the element. After rvf1 it presses the element wherever main or a raw press
does.

| point | main 8495ad2 | before rvf1 (26a5bd2) | after rvf1 |
|---|---|---|---|
| last visible row or column of the viewport (3 cases, one on a page scrolled 1234 px) | pressed | `CDPError`, nothing pressed | pressed |
| scroll container whose bottom is at 300.5, point 300.2 | pressed | `covered by body` | pressed |
| 0.3 px left of a container's classic scrollbar (2 boxes) | pressed (at 1x on one box, the scrollbar) | `covered by div` | as main |
| on a container's scrollbar | `covered by div` | `covered by div` | `off-screen`, after a wheel |

`t_abx.py` at rvf1, 3 runs: checks 115-129 pass every time (`rvf1-coder/integration*.txt`). The only FAILs are two
flakes main has too. #34 (#149) fails in every run; alone, its sequence passes 8/15 at rvf1, 11/15 before it and 5/9 on
main (`rvf1-coder/popup-rate*.txt`). #164 RV1 picked Banana but caught a late key-up from the previous check, as check
36 did on the pre-fix control and on main (`r1-coder/integration-main.txt`). rf2: 129 PASS, 0 FAIL, and `t_upload.py`
28 of 28. Unit suite: 593 passed (`rvf1-coder/unit.txt`). The 4 rvf1 edge tests fail at 2fa13dd's code and pass on
main's (`rvf1-coder/red.txt`, `main-edge-test.txt`).

**Decisions made without you** (DECISIONS.md, "#165"):

- Which inner control counts as the element: same name, then the roles that stand for their content (rf2). rf1 let any
  element that is not a link or button stand for its link, so a checkbox followed its terms link (r2 F3).
- `[onclick]` and `summary` count as controls, except a bare `[onclick]` inside a native link, which the link's
  activation covers (r2 F2).
- A hover does not redraw.
- The hit test runs at up to four whole pixels. The r2 verifier's suggested pixels around point + 0.5 mispredict 16 of
  the 80 measured presses, at every right and bottom edge. Pressing at whole pixels would be a tell, because
  `pointerdown` carries the fraction (`rf1-coder/coords.txt`).
- The trade: a banner's edge is now also seen up to a pixel right of or below the point, so a click just beside it is
  refused a little more often. Nothing a press would meet is missed.
- 10 points. A button that fills half the aimed area makes about 1 in 1000 clicks refused.
- A point on a scroll container's scrollbar is now outside its clip rect, so abx wheels and then refuses `off-screen`,
  where main refused `covered by div` at once. Neither presses (rvf1).
- `abx/tests/test_frames.py` is main's file again (rvf1, review R2), so the branch changes no test line against main.
  The rvf1 verifier ruled the restore accepted (DECISIONS.md, `rvf1-verifier/tests-diff.txt`).

**Unproven / not exercised.** The 3 focus/frontmost checks were not exercised because the screen was locked
(`rf2-coder/screen-state.txt`). This change does not touch focus. The rvf1 verifier measured device pixel ratio 1 and 2. The following are inferred from the rule and were not run:
- A card with no `aria-label` whose only text is its button's is pressed, as on main.
- A handler attached by script, with no role and no `onclick` attribute, is not seen, as on main.
- A heading or row holding a link and other text is pressed beside the link. Main sometimes followed the link.
- (Measured since, and blocking: see V1/B1 above.) An element in an iframe that runs under the frame's own classic
  scrollbar is refused `covered by html` where main presses it (`rvf1-verifier/frame-edge.txt`).
- Main already has this: at 1x, a press within a pixel of a classic scrollbar's left edge can land on the scrollbar
  while abx prints `ok`. That holds on main and on the branch alike (`rvf1-coder/edge-table.txt`, #212).

t_abx check 129 (the `card.html` checkbox) refused 1 of 6 clicks, naming the link. The check accepts that by design.
The measured rects predict about 0.3% per click, and 30 more clicks gave 0 refusals (`rf2-coder/acc-rate.txt`). The
menu item's hint is pressed about one click in six, on main and on the branch alike (#210).

## Rounds

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["t_abx.py focus/frontmost checks (3)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at ba33122: 583 passed | pass | `r1-coder/unit.txt` |
| integration t_abx.py on the branch: 118 PASS, 0 FAIL | pass | `r1-coder/integration.txt` |
| t_abx.py focus/frontmost checks (3) | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow before every run; integration.txt marks the 3 checks NOT-EXERCISED |
| integration t_upload.py on the branch (file-input paths through COVER_JS): 0 FAIL | pass | `r1-coder/integration-upload.txt` |
| issue proof: t_abx #165 checks 115-118 (card never presses its button, filled card refused by name, inner button by its own ref, menu item wrapping its link) | pass | `r1-coder/integration.txt` |
| tests untouched since the tests commit: git diff b289a91 -- abx/tests stealth-check/t_abx.py is empty | pass | `r1-coder/tests-diff.txt` |
| main-vs-branch regression run: same t_abx.py on main 8495ad2 and the branch, no check passes on main and fails on the branch | pass | `r1-coder/main-vs-branch.txt` |
| main-vs-branch reproduction on card.html: main pressed the card's own button 2/8 and the filled card's, branch 0/8 and refused | pass | `r1-coder/repro-branch.txt` |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": ["main-vs-branch regression run, same reproduction: main does better than the branch on 3 shapes (menu item holding its link + a shortcut hint; type into an ARIA 1.1 combobox wrapper; hover on a card whose button fills the aimed area)"], "not_exercised": ["t_abx.py focus/frontmost checks (3)"], "blocking": 5, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at f036598: 583 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py on the branch at f036598: 118 PASS, 0 FAIL (#165 checks 115-118 PASS) | pass | `r1-verifier/integration.txt` |
| t_abx.py focus/frontmost checks (3) | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow before each run; integration.txt counts the 3 checks as not exercised |
| tests untouched: git diff b289a91 HEAD -- abx/tests stealth-check/t_abx.py is empty, and the tests commit only adds lines (0 removed), so no DECISIONS.md ruling is needed | pass | `r1-verifier/tests-diff.txt` |
| issue proof (Done-when) on card.html: branch 20 clicks on the card ref all land on the card (main: 15 of 20 pressed Add to cart, all ok); filled card refused naming "Buy now", nothing pressed (main pressed it 3 of 3); inner button by its own ref pressed 3 of 3; menu item wrapping its link followed (t_abx 118) | pass | `r1-verifier/main-vs-branch.txt` |
| main-vs-branch regression run, same reproduction: main does better than the branch on 3 shapes (menu item holding its link + a shortcut hint; type into an ARIA 1.1 combobox wrapper; hover on a card whose button fills the aimed area) | fail | `r1-verifier/main-vs-branch.txt` |

Findings:
- **V1** (blocking) Severity (a) and (b). A menu item that holds its link plus any other text (a shortcut hint, a badge, an sr-only '(current)') is no longer clicked through its link. hunt.html #save is <li role=menuitem><a href=#saved>Save</a><span>Ctrl+S</span></li>. Main, 10 clicks on the menuitem ref on a fresh page each: 10 of 10 pressed the link, URL went to #saved, page logged savelink. Branch: 8 of 10 printed ok but pressed only the hint span (no navigation, no handler ran), 2 of 10 refused 'covered by its own link "Save"'. The text-equality exception covers only an item whose whole text is its link's, and the coder's DECISIONS entry already infers the same failure for tabs without running it. — repro-main.txt and repro-branch.txt, 'RESULT menu item holding its link + shortcut hint' (both in main-vs-branch.txt); page hunt.html; script repro.py
- **V2** (blocking) Severity (a). `type` into an ARIA 1.1 combobox wrapper (<div role=combobox><input><button>v</button></div>) now always fails. Main, 3 of 3 on a fresh page each: clicked the input, snapshot shows textbox "City name" = "Paris". Branch, 3 of 3: 'error: not clickable (covered by its own text "City name")', nothing typed. The wrapper's own input is its editing surface, not a separate control. The message also reads 'its own text' because the role label falls back to input.type. — repro-main.txt and repro-branch.txt, 'RESULT combobox wrapper (ARIA 1.1) holding input + toggle' (both in main-vs-branch.txt)
- **V3** (blocking) Severity (a). `hover` on a card whose own button fills the aimed area now fails. card.html Blue shoe: main 3 of 3 'ok' (the pointer rests on the card's button, which is inside the card, so the card is hovered). Branch 3 of 3 'error: not clickable (covered by its own button "Buy now")'. A hover presses nothing, so the own-control rule protects nothing there; DECISIONS.md says it was kept only so the path has one rule. Also one unexplained hover refusal on the Red shoe card in the first branch run (1 of 3; 0 of 61 in the reruns: hover-rate-branch.txt, hover-seq-branch.txt, repro-branch.txt), against a designed 1 in 1024. — repro-main.txt and repro-branch.txt, 'RESULT hover card Blue shoe (button fills 85%)'; the first-run refusal is line 34 of repro-branch-run1-actions.jsonl
- **V4** (blocking) Severity (b), not a regression: main fails at the same rate. On an image tile whose only text is its icon cart button (<div role=link aria-label="Green shoe"><button>(cart glyph)</button></div>), the card's text and the button's text are equal, so the branch treats the button as a wrapper and presses it. Branch 6 of 10 pressed the cart button, all printing ok; main 6 of 10. This is #165's own bug on a common product-tile shape. DECISIONS.md records the leftover only for a text button, not for icon-only buttons. — repro-branch.txt and repro-main.txt, 'RESULT image tile whose only text is its icon cart button'
- **V5** (blocking) Severity (b), not a regression: main fails at the same rate. A row (role=link) holding a 'Delete' <span onclick> with no role: branch 7 of 10 pressed Delete, all printing ok; main 5 of 10. The issue's proposed fix lists [onclick] and summary. The branch dropped both, and DECISIONS.md gives no reason. — repro-branch.txt and repro-main.txt, 'RESULT row holding an onclick Delete span with no role'
- **V6** (should-fix) A tab holding its link and a close button with no padding is always refused on the branch: 10 of 10 'covered by its own link "Inbox"'. Main followed the link 8 of 10 and pressed the close button 2 of 10, all printing ok. The branch never presses the wrong control, and the message points at the link's ref, so this is not clearly worse than main. The DECISIONS entry only reasons about this shape; this is the measured result. — repro-branch.txt and repro-main.txt, 'RESULT tab holding its link + close button, no padding'

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["t_abx.py focus/frontmost checks (3)", "tests diff since the tests commit b289a91: additions only, except abx/tests/test_frames.py:222-223 (int(...) -> round(...), the pixel Chrome presses); a changed test line is ruled by the verifier, never the coder (DECISIONS.md #165 'Why the hit test rounds')"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at 22b9397: 585 passed, 5 of 5 runs | pass | `rf1-coder/unit.txt` |
| integration t_abx.py at 22b9397: 126 PASS, 0 FAIL (#165 checks 115-126 PASS) | pass | `rf1-coder/integration.txt` |
| t_abx.py focus/frontmost checks (3) | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow before every run; integration.txt marks the 3 checks NOT-EXERCISED |
| integration t_upload.py at 22b9397 (file-input paths through COVER_JS and cover()): 28/28 | pass | `rf1-coder/integration-upload.txt` |
| issue proof (Done-when) at 22b9397: 20 of 20 card clicks land on the card; the filled card is refused naming "Buy now", nothing pressed; the inner button by its own ref is pressed 3 of 3; t_abx 115-118 PASS | pass | `rf1-coder/repro-after.txt` |
| main-vs-branch regression run, same reproduction: on no shape does main do better than 22b9397 (card, filled card, hover, menu item link+hint 33/7 vs 32/8 of 40, tile, row, tab, combobox, contenteditable, menu item wrapping its button 20/20 both, closable tab) | pass | `rf1-coder/main-vs-branch.txt` |
| tests diff since the tests commit b289a91: additions only, except abx/tests/test_frames.py:222-223 (int(...) -> round(...), the pixel Chrome presses); a changed test line is ruled by the verifier, never the coder (DECISIONS.md #165 'Why the hit test rounds') | not-exercised | the ruling belongs to the r2 verifier; raw diff in tests-diff.txt, removed lines per commit in tests-removed-lines.txt |

### r2-verifier — verifier round 2

gate: `{"gate": "fail", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": ["main-vs-branch regression run, same reproductions: main does better than the branch on one shape. A link card whose content is an inline onclick div: main followed the link 10 of 10, the branch refused 10 of 10 (F2). No other shape is worse on the branch"], "not_exercised": ["t_abx.py focus/frontmost checks (3)"], "blocking": 3, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at ad7a67a: 585 passed | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at ad7a67a: 126 PASS, 0 FAIL; #165 checks 115-126 all PASS | pass | `r2-verifier/integration.txt` |
| t_abx.py focus/frontmost checks (3) | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow; integration.txt marks the 3 checks NOT-EXERCISED |
| tests untouched since b289a91: only test_frames.py:222-223 changed (int -> round), ruled accepted by this verifier in DECISIONS.md 'Test-change ruling: abx/tests/test_frames.py:222-223 in #165'; 89680cf adds lines only; no merge commits | pass | `r2-verifier/tests-diff.txt` |
| issue proof (Done-when) on card.html: branch 20 of 20 card clicks land on the card (main pressed Add to cart 10 of 20, all ok); filled card refused naming "Buy now", nothing pressed (main pressed it 3 of 3); inner button by its own ref pressed 3 of 3; t_abx 115-118 PASS | pass | `r2-verifier/repro-branch.txt` |
| main-vs-branch regression run, same reproductions: main does better than the branch on one shape. A link card whose content is an inline onclick div: main followed the link 10 of 10, the branch refused 10 of 10 (F2). No other shape is worse on the branch | fail | `r2-verifier/main-vs-branch.txt` |

Findings:
- **F1** (blocking) Severity (b). V4 is not closed. On r1's hunt.html tile (an icon cart button on a role=link tile), the branch pressed the cart button 1 of 10 times and printed ok (main 6 of 10). Cause: rf1's premise that 'Chrome presses the nearest whole pixel' holds only when an edge lies on a whole pixel. The tile's button top is at y 180.5. Chrome pressed the button for every press from 180.1 up, and the tile at 180.0 (edge-fractional.txt). round(180.1..180.4) = 180 hit-tests the tile, so the guard passes and the press lands on the button. The failing press is at clientY 180, dy -0.508, the button's top edge (tile-presses-branch.txt). Magnified on r2hunt.html (an 11 px tile whose button top is at 316.5; edge-mini.txt), the branch pressed the button 3 of 30 times, all printing ok, against about 4 predicted from the 0.5 px band. All 3 presses are on row 316, the band (r2hunt-branch-mini-presses.txt). With the edge on a whole pixel (316), the same tile was 0 of 30 (r2hunt-branch-mini-integer-edge.txt). Half-pixel edges are common at device pixel ratio 2 (a 1 px border plus a 50% height, as here). Four measured edges fit the model 'Chrome hits what lies at y + 0.5' (whole-pixel edges 203 and 316, half-pixel edges 180.5 and 316.5). This is inferred from those four edges, not a known Chrome rule. — repro-branch.txt RESULT image tile whose only text is its icon cart button (1x tilecart, ok); tile-presses-branch.txt; edge-fractional.txt; edge-mini.txt; r2hunt-branch-mini.txt; r2hunt-branch-mini-presses.txt; edge-round.txt (whole-pixel edge, where round is right)
- **F2** (blocking) Severity (a), introduced by rf1's [onclick] addition (V5). r2hunt.html #plink: <a href=#prod> whose content is <div onclick=track()>Red shoe</div> filling the part a click aims at, plus a $20 price below. A person's click there runs the handler and follows the link: an <a>'s activation behaviour runs for a click on any descendant unless a handler calls preventDefault, and stopPropagation does not stop it. Main followed the link 10 of 10 (url #prod, hits ptrack). The branch refused 10 of 10: 'error: not clickable (covered by its own div "Red shoe")'. The fixture is constructed: inline tracking onclick attributes inside links are uncommon in framework sites but common in older server-rendered ones. — r2hunt-main-shapes.txt and r2hunt-branch-shapes.txt, 'RESULT link "Red shoe $20"' (both in main-vs-branch.txt); page tools/r2hunt.html
- **F3** (blocking) Severity (b), at main's rate, through rf1's rule (2). A custom checkbox (role=checkbox, onclick toggles) whose label holds a terms link (r2hunt.html #acc). Clicking the checkbox ref, the branch followed the terms link 8 of 10 times, printing ok, and the checkbox was not toggled (main 6 of 10). Rule (2) treats an inner link as what any element that is not itself a link or button 'stands for'. That is true for a menu item or tab, not for a checkbox, radio, switch or slider, whose action is their own. r1's text rule would have avoided this link (the texts differ). This is #165's own bug on a common consent-checkbox shape. — r2hunt-branch-shapes.txt and r2hunt-main-shapes.txt, 'RESULT checkbox "I accept the terms of service and privacy policy"' (both in main-vs-branch.txt); page tools/r2hunt.html

### rf2-coder — coder round 3

gate: `{"gate": "pass", "stage": "06-code", "round": 3, "role": "coder", "failed_checks": [], "not_exercised": ["t_abx.py focus/frontmost checks (3)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at 33c90bf: 589 passed, 5 of 5 runs | pass | `rf2-coder/unit.txt` |
| integration t_abx.py at 33c90bf: 129 PASS, 0 FAIL (#165 checks 115-129 PASS; 127-129 are this wave's F1-F3) | pass | `rf2-coder/integration.txt` |
| t_abx.py focus/frontmost checks (3) | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow before every run; integration.txt marks the 3 checks NOT-EXERCISED |
| integration t_upload.py at 33c90bf (file-input paths through COVER_JS and cover(), now at up to 4 pixels): 28/28 | pass | `rf2-coder/integration-upload.txt` |
| issue proof (Done-when) at 33c90bf: 20 of 20 card clicks land on the card; the filled card is refused naming "Buy now", nothing pressed; the inner button by its own ref is pressed 3 of 3; t_abx 115-118 PASS | pass | `rf2-coder/repro-branch.txt` |
| main-vs-branch regression run, same reproductions: on no shape does main do better than 33c90bf. card 20/20 on the card (main 10 cart); tile 0/10 cart (main 6); row 0/10 Delete (main 3); tab 10/10 link (main 10); combobox and contenteditable 3/3 (main 3/3); menu item link+hint 9 link/1 hint (main 8/2); native link with an onclick div 10/10 followed (main 10/10); checkbox 0/10 terms (main 6/10); option 0/10 Remove (main 7/10); half-pixel mini tile 0/30 cart (79acbab 3/30; main not run on it, 20/30 on the whole-pixel version) | pass | `rf2-coder/main-vs-branch.txt` |
| tests untouched: 79acbab..33c90bf adds lines only under abx/tests and stealth-check/t_abx.py (0 removed); since the tests commit b289a91 the only removed or changed lines are test_frames.py:222-223, already ruled accepted by the r2 verifier in DECISIONS.md; no merge commits | pass | `rf2-coder/tests-diff.txt` |

### r3-verifier — verifier round 3

gate: `{"gate": "pass", "stage": "06-verify", "round": 3, "role": "verifier", "failed_checks": [], "not_exercised": ["t_abx.py focus/frontmost checks (3)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at 23482f8 (code 33c90bf): 589 passed | pass | `r3-verifier/unit.txt` |
| integration t_abx.py at 23482f8: 129 PASS, 0 FAIL; #165 checks (lines 100-114) all PASS, incl. rf2's F1 half-pixel tile 30 of 30 on the tile, F2 native link with onclick div followed 6 of 6, F3 checkbox 6 of 6 on the checkbox and never #terms | pass | `r3-verifier/integration.txt` |
| t_abx.py focus/frontmost checks (3) | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow before every run; integration.txt SUMMARY marks 3 not exercised |
| tests untouched: rf2 (79acbab..HEAD) adds 63 lines under abx/tests and stealth-check/t_abx.py and removes 0; since tests commit b289a91 the only removed/changed lines are test_frames.py:222-223, already ruled accepted in DECISIONS.md (line 1467) and unchanged by rf2 (round is one of the floor/ceil pixels cover() now tests); no merge commits | pass | `r3-verifier/tests-diff.txt` |
| issue proof (Done-when) on card.html at the branch: 20 of 20 card clicks hit the card (page log 'card' x20; main pressed Add to cart 10 of 20, all ok); filled card refused 3 of 3 with 'covered by its own button "Buy now"', nothing pressed (main pressed Buy now 3 of 3); inner button by its own ref pressed 3 of 3; t_abx 100-102 PASS | pass | `r3-verifier/repro-branch.txt` |
| main-vs-branch regression run, same scripts and pages, main 8495ad2 vs branch 23482f8: on no shape does main do better. card cart 0/20 (main 10/20); filled card refused by name (main pressed 3/3); tile cart 0/10 (main 5/10); row Delete 0/10 (main 4/10); tab link 10/10 (main 6 link, 4 close); combobox and contenteditable 3/3 each (main 3/3); menu item link 7, hint 3 (main 10 link; same code path on both, see summary); native link with onclick div followed 10/10 (main 10/10); checkbox terms 0/10 (main 6/10); option Remove 0/10 (main 1/10); half-pixel mini tile cart 0/30 (main 19/30); new r3hunt shapes: half-pixel LEFT edge cart 0/30 (main 17/30), half-pixel BOTTOM edge cart 0/30 (main 19/30), native link with role=button span 0/10 (main 4/10), native link with a bare preventDefault onclick span 2/10 (main 4/10, the documented gap), listbox filled by options refused 10/10 naming the option (main selected a random option 10/10, printing ok) | pass | `r3-verifier/main-vs-branch.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "fail", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 1, "should_fix": 1, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at 81921bf: 589 passed | pass | `r1-review/unit.txt` |
| tests untouched since tests commit b289a91: the only removed or changed test lines are abx/tests/test_frames.py:222-223 (int -> round), ruled accepted in DECISIONS.md by the r2 verifier; every other test change adds lines; no merge commits | pass | `r1-review/tests-diff.txt` |

Findings:
- **R1** (blocking) Severity (a): main does better than the branch on the same reproduction. click_node accepts a point anywhere in [0, vw) x [0, vh), but cover() now also hit-tests ceil(x) and ceil(y). For a point in the last visible pixel row or column (e.g. y = vh - 0.5 on an element that runs past the fold, which click_point can draw before any wheel), cover() asks DOM.getNodeForLocation for y = vh, outside the viewport. Chrome 158 answers 'No node found at given location' (or HTML when a scrollbar sits there), so the branch raises a raw CDPError (cli.py on_ref re-raises it) and presses nothing, where main hit-tested int(y) = vh - 1, found the element and pressed it. Measured, same page and same forced point: main pressed #tall once; branch raised CDPError, 0 presses. With a scrollbar at that edge the hit is HTML, so the branch would refuse 'covered by html' (hit-test level only). The same ceil can land on a scroll container's or iframe's edge (clips at page.py:616-617) and refuse a click main pressed: inferred, not run. Rare per click (one pixel row of the drawn band), but it turns a working click into an error. — fold-edge-main-vs-branch.txt (main: mousedowns on #tall 1; branch: EXCEPTION CDPError DOM.getNodeForLocation: No node found at given location, mousedowns 0); edge-hit-past-viewport.txt (hit at y = clientHeight -> CDPError, at x = clientWidth -> HTML); scripts tools/fold_click.py, tools/edge_hit.py
- **R2** (should-fix) The int(...) -> round(...) change is no longer needed. rf2's cover() tests floor and ceil, and int() of these positive coordinates is the floor, so main's original two lines pass unchanged against HEAD's code (23 passed). Keeping the edit leaves the PR's only changed test lines, and a ruling that itself says 'the pixel is not settled', for no behaviour. — frames-int-restored.txt (HEAD's abx with main 8495ad2's test_frames.py: 23 passed, exit 0)

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code-fix-wave", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks", "an element in an iframe that runs under that frame's own classic scrollbar"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at 5495a12: 593 passed (589 before plus the 4 new edge cases) | pass | `rvf1-coder/unit.txt` |
| R1 proof: the new edge test fails at 2fa13dd's code (CDPError at the viewport edge, 'covered by div' at a scroll container's edge), passes on main 8495ad2's code and at 5495a12 | pass | `rvf1-coder/red.txt` |
| main-vs-branch regression run in real Chrome: 14 points in the last pixel row or column of what shows the element (viewport, scrolled page with a full-precision fraction, right edge, scroll containers with half-pixel edges, borders and classic scrollbars), DPR 1 and 2, main 8495ad2 / branch before rvf1 / after. After rvf1 the branch presses the element wherever main presses it (and wherever a raw CDP press lands on it); before rvf1 it raised CDPError or refused in 6 of the 14 cases where main pressed the element. Only a point ON a container's scrollbar differs: main refuses 'covered by div' at once, the branch wheels and refuses 'off-screen'; neither presses | pass | `rvf1-coder/edge-table.txt` |
| tests untouched: this round adds 40 test lines (test_nested_control.py) and restores main's two int(...) lines in test_frames.py (R2; a changed test line after tests commit b289a91, for the verifier to rule, noted in DECISIONS.md); the branch against main 8495ad2 removes or changes no test line; no merge commits | pass | `rvf1-coder/tests-diff.txt` |
| integration t_abx.py at 5495a12, 3 runs: all 15 #165 checks pass in every run; no FAIL is attributable to this change. Run 1: 128 PASS, 1 FAIL (check 63 #34, known flake #149). Runs 2-3: 127 PASS, 2 FAIL (check 63; check 37 #164 RV1, whose own pick worked, fruitpick='Banana' clicks=1, but a late key-up ('u','e','latefield2') from check 36's typing fell in its key window). Pre-fix control run (page.py stashed): check 36 failed on the same late key-up from check 35, as main 8495ad2 did in r1-coder/integration-main.txt. Screen locked: 3 focus checks not exercised | pass | `rvf1-coder/integration.txt` |
| #34 (check 63) is not worse than main: its own command sequence alone, rotating versions, fresh profile each, passes 8/15 at this fix, 11/15 before it, 5/9 on main 8495ad2; every failing trial is the popup never opening (wait 5.6 s), on all three versions | pass | `rvf1-coder/popup-rate-2.txt` |
| focus/frontmost checks | not-exercised | screen locked (com.apple.loginwindow frontmost before every run: screen-state.txt); this change does not touch launch or focus code |
| an element in an iframe that runs under that frame's own classic scrollbar | not-exercised | not run: the frame's clip rect stays its content box (scrollbar included), so the pixel after a point just left of that scrollbar is still hit-tested there; inferred by analogy to the measured scroll-container case, no reproduction built |

### rvf1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify-after-review-fix-wave", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py"], "blocking": 2, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at 2074dda: 593 passed | pass | `rvf1-verifier/unit.txt` |
| integration t_abx.py at 2074dda: 129 PASS, 0 FAIL, 3 not exercised (screen locked); all 15 #165 checks PASS | pass | `rvf1-verifier/integration.txt` |
| focus/frontmost checks in t_abx.py | not-exercised | screen locked: com.apple.loginwindow frontmost before every run (screen-state.txt) |
| tests untouched: against main 8495ad2 and against tests commit b289a91 the branch removes or changes 0 test lines; no merge commits; test_frames.py byte-identical to main (R2); the 5495a12 restore is ruled accepted in DECISIONS.md by this verifier | pass | `rvf1-verifier/tests-diff.txt` |
| issue's proof at 2074dda vs main (r3 verifier's repro.py, unchanged, same www): card Red shoe clicked 20x -> page hits 20x card, 0 cart (main: 8 cart of 20); Blue shoe refused naming its own 'Buy now' (main pressed it 3x); inner Add to cart by its own ref pressed 3x; hunt shapes tile/row/tab 10/10 on the element (main 7/10, 5/10, 9/10) | pass | `rvf1-verifier/repro-HEAD.txt` |
| main-vs-branch regression run on R1's shapes: the r1 reviewer's fold_click.py (main 1 mousedown, 2fa13dd CDPError 0, HEAD 1) and the rvf1 coder's 14 edge points rerun at DPR 1 and 2 (28 cases): HEAD's mousedown equals main's in 28/28 | pass | `rvf1-verifier/r1-edge-points-table.txt` |

Findings:
- **V1** (blocking) Severity (a), R1's own shape inside a frame. The edge passed to cover() is the frame's content box, which includes the frame document's classic scrollbars, so for a point within a pixel left of or above them cover() still hit-tests the pixel after the point on the scrollbar; Chrome answers the frame's <html> and abx refuses 'covered by html'. Same page, same forced point: main presses #t, and a raw press there lands on #t, in 1 of 3 near-scrollbar points at DPR 1 (0.7 px left of the vertical scrollbar) and 3 of 3 at DPR 2. Control point mid-frame: both press. (At DPR 1, 0.3 px from a scrollbar, the raw press lands on the scrollbar; main printed ok there and HEAD refuses, which is better.) — frame-edge.txt (main dpr 2: 'ok; mousedown in frame on ['t']' x3; HEAD dpr 2: 'NotClickable: covered by html; mousedown in frame on []' x3, raw ['t']); script tools/frame_edge.py
- **V2** (blocking) Severity (a). clientWidth/Height and clientLeft/Top are layout pixels, unscaled by CSS transform or zoom, while getBoundingClientRect is drawn pixels. In a scroll container drawn larger than its layout (its own transform: scale(1.5) or zoom: 1.5, or an ancestor's: body{zoom:1.25}, a wrapper with transform: scale(1.25)), the clip rect covers only 1/k of the drawn container, so a point in the rest is 'outside the clip': abx wheels, then refuses 'off-screen' and presses nothing, where main pressed the element and a raw press lands on it. 6 shapes x DPR 1 and 2 = 12 of 12 such cases regress; the controls (scale(0.5), direction: rtl x2, plain) match main in 8 of 8. — clip-shapes.txt (e.g. 'an ancestor zoomed: body{zoom:1.25}': main 'ok; mousedown on ['t']', HEAD 'NotClickable: off-screen; mousedown on []', raw ['t']; clips main [[125, 125, 375, 250]] vs HEAD [[125, 125, 288, 188]] for a container drawn 375x250 with a 360x235 drawn client area; point (413, 242.5)); script tools/clip_shapes.py

### r2-review — code-reviewer round 2

gate: `{"gate": "fail", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 2, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at 8484f4f: 593 passed | pass | `r2-review/unit.txt` |
| tests untouched since tests commit b289a91: the only removed or changed test lines are test_frames.py:222-223 (int -> round in 22b9397, back to int in 5495a12), both ruled accepted in DECISIONS.md; against main the branch removes or changes 0 test lines; no merge commits | pass | `r2-review/tests-diff.txt` |
| issue's proof, Red shoe card clicked 40x on HEAD, abx-launched throwaway Chrome on the branch's card.html: 40 of 40 ok on the card, 0 on Add to cart | pass | `r2-review/head-card-red40.txt` |
| integration t_abx.py | not-exercised | reviewer role; t_abx is lane A only and the rvf1 verifier ran it at the same code (rvf1-verifier/integration.txt); screen locked (screen-state.txt) |

Findings:
- **B1** (blocking) Severity (a). In a frame whose document has classic scrollbars, a point within a pixel left of or above them has its ceil pixel tested on the scrollbar; Chrome answers the frame's <html> and abx refuses 'covered by html' where main presses the element. Re-run with the rvf1 verifier's script at 8484f4f: dpr 2, 3 of 3 near-scrollbar points refused, raw press lands on #t in all 3; dpr 1, the 0.7 px point refused, raw press on #t. Main presses #t in those 4 (rvf1-verifier/frame-edge.txt). — frame-edge.txt (HEAD dpr 2: 'NotClickable: covered by html; mousedown in frame on []   | raw press at the point: mousedown on ['t']' x3); main rows in ../rvf1-verifier/frame-edge.txt
- **B2** (blocking) Severity (a). For a scroll container drawn larger than its layout (its own transform: scale(1.5) or zoom: 1.5, or an ancestor's body{zoom:1.25} or wrapper scale(1.25)), the clip rect covers only 1/k of what is drawn; a point in the rest is 'outside the clip', abx wheels and refuses 'off-screen', pressing nothing, where main pressed the element and a raw press lands on it. Re-run at 8484f4f: 6 of 6 scaled-up shapes refuse at dpr 1 and at dpr 2 (12 of 12); controls (scale 0.5, rtl x2, plain) press as main. — clip-shapes.txt (HEAD dpr 1 and 2: 'NotClickable: off-screen; mousedown on []   | raw press at the point: mousedown on ['t']' on the zoom/scale rows); main rows in ../rvf1-verifier/clip-shapes.txt
