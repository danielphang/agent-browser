# #165 A click on a card ref never presses the card's own button

## Status: left open as a draft, one blocking finding (gatekeeper, burn-down loop 5)

The PR goes back to draft at fc77f55. The Done-when holds, every check passes, and every changed test line is ruled.
One blocking finding from the second code review of loop 5 (review2, R4-B1) stays open, so merge rule (1) fails. The
loop cap was not reached.

- **An image card that shares its button's text presses that button (R4-B1, Severity b).** `COVER_JS` treats a
  control with the element's name as the element itself (`abx/abx/page.py:234`). The name is the `aria-label`, else
  `innerText`, and `innerText` leaves out images. On `samename.html`, 10 clicks per card on a fresh page each, abx
  printed `ok` every time and pressed the card's own button: an image card holding "Add to cart" 6 of 10, an image
  card holding an unnamed icon button 7 of 10, and a native link card holding "Buy now" 7 of 10
  (`review2/samename-HEAD.txt`). Main 319c655 pressed them 4, 7 and 7 of 10 (`review2/samename-main.txt`). The
  r1 verifier's V4 named the same class; the aria-label change closed it only for labelled cards.
- **Next round: the reviewer's fix.** Keep the same-name exemption only for a non-empty name on a control that holds
  all of the element's images, and add the three `samename.html` cards to `card.html` with a `t_abx` check that no
  click presses their buttons (`review2/verdict.json`, R4-B1 `fix`).

The gatekeeper's spot-check of both last verdicts is in `gatekeeper-l5/spot-check.txt`; every gate is in
`gatekeeper-l5/gates.txt`.

## Checks at the final code head

Code under `abx/abx` last changed in 0c07c038. Commits after it add evidence, the merge of main 319c655 and a
DESIGN-abx.md line.

| check | result | evidence file |
|---|---|---|
| unit suite at 8d4c7bd3 | pass, 1086 passed | `review2/unit.txt` |
| integration `t_abx.py` at a6144220 | pass: 267 PASS, 1 FAIL ruled a flake by the 0-of-3 rule (check 138, #182 strip), 11 results not exercised (screen locked) | `r3vf1-verifier/integration.txt`, `r3vf1-verifier/strip-flake.txt` |
| the issue's proof (t_abx checks 254-256 on `card.html`) at a6144220 | pass: 8 of 8 clicks on the card, the filled card refused naming "Buy now", Add to cart pressed by its own ref | `r3vf1-verifier/integration.txt` |
| main and the branch on the same forced points, dpr 1 and 2, at code head 0c07c038 | pass, 56 of 56 the same | `c2-coder/edges-table.txt`, `r4-verifier/repro-HEAD.txt`, `r4-verifier/repro-main.txt` |
| tests untouched at fc77f55: every removed or changed test line since tests commit b289a91, in the branch's commits and in both merges' conflict resolutions, is ruled in DECISIONS.md; against main the branch removes or changes 0 test lines | pass | `gatekeeper-l5/tests-diff.txt` |
| focus, frontmost and prerender results in `t_abx.py` (11) | not exercised, screen locked | `r3vf1-verifier/screen-state.txt` |

## Test changes

Every changed test line has a ruling in DECISIONS.md. The r4 verifier accepted the dropped hit-list pin (85293674)
and the move of the 15 checks of that time from `ALL_CHECKS[115..129]` to `[250..264]` in the merge 8d4d3177. The
r3vf1 verifier accepted the move of the 17 #165 checks from `[250..266]` to `[254..270]` in the merge af39d475, made
because main's calendar checks (#358) use 250-253 (`r3vf1-verifier/renumber-audit.txt`). The loop-4 verifiers ruled
the `test_frames.py:222-223` changes (rf1 and rvf1). Every other test line since b289a91 is an added line.

## Fix wave c2 (burn-down loop 5)

This fix wave closed the two blocking regressions that kept the PR open in loop 4. It also merged main 6d55cbd and
fixed one regression the merge brought in. The r4 verifier and the r3 review checked it.

- **A point beside an iframe's classic scrollbar (B1, V1).** abx refused it `covered by html` where main presses the
  element. Now the point's own whole pixel, the one main hit-tests, decides a cover. The pixels beside it are
  hit-tested only for a control of the element's own (`own_beside`). A new unit test fails at the loop-4 head 35a517f
  and passes now (`c2-coder/red.txt`, `c2-coder/unit.txt`).
- **A scaled or zoomed scroll container (B2, V2).** The client-area `SCROLLER_JS` mixed layout and drawn pixels, so
  abx refused `off-screen` where main presses. `SCROLLER_JS` and the `edge` argument are main's again. A new
  integration check on `card2.html` fails with the client area put back and passes at the fix
  (`c2-coder/card2-red.txt`, `c2-coder/card2-probe.txt`).
- **Forced points, main and branch side by side.** At dpr 1 and 2, the verifiers' frame-scrollbar, scaled-container
  and last-visible-pixel points do on the branch what they do on main in 56 of 56 cases (`c2-coder/edges-table.txt`,
  raw `c2-coder/edges.txt`).
- **A row of gridcells, after the merge.** Main added `gridcell` to `INTERACTIVE`, and `COVER_JS` reads that list as
  the roles of a separate control. A click on a row ref was then refused `covered by its own gridcell` 10 of 10 times,
  where main pressed the row 10 of 10 (`c2-coder/role-rows.txt`). `COVER_JS` now leaves `gridcell` out, and the row is
  pressed 10 of 10 (`c2-coder/role-rows-after.txt`). The other roles main added stay. On a tree item holding its
  child items, main pressed a child 8 of 10 times and printed ok. The branch pressed the parent 7 times and refused 3
  by the child's name.

## What the branch changes against main

- `COVER_JS` walks from the hit node up to the clicked element. If it crosses another control on the way (`a[href]`,
  button, input, select, textarea, summary, `[onclick]` except inside a native link, or an ARIA role in `INTERACTIVE`
  other than `gridcell`), the point belongs to that control: `covered by its own <role> "<name>"`. A control with the
  element's name is the element. A menu item, tab or tree item stands for its link and for a control whose name
  begins its own. A combobox, textbox, searchbox or spinbutton stands for its field. A user-agent or closed shadow
  tree counts as its host.
- `click_node` draws another point for a press, up to 10, then refuses by name and presses nothing. A hover takes the
  first point. An answer naming the element's own control is never wheeled; main's wheel from under a foreign cover
  (#174) is unchanged.
- `hit_cover` judges a cover at the point's own whole pixel, as main does. A press meets the device pixel that starts
  at the point, which can reach into the next whole pixel, so `own_beside` hit-tests up to three whole pixels beside
  it. There it counts only the element's own control.
- There is no new CDP method, and TELLS.md is unchanged. SKILL.md, DESIGN-abx.md and DECISIONS.md ("A click on a card
  never presses the card's own button") describe the rule. The #165 checks in `t_abx.py` are 254-270.

## Checks at 0c07c038 (the c2 code head, before the merge of main 319c655 moved the #165 checks from 250-266)

| check | result | evidence file |
|---|---|---|
| unit suite | pass, 1086 passed | `c2-coder/unit.txt` |
| integration `t_abx.py` | pass: 264 PASS, 0 FAIL, 11 focus results not exercised (screen locked); all 17 #165 checks pass | `c2-coder/integration.txt` |
| the issue's proof (t_abx checks 250-253 on `card.html`) | pass: 8 of 8 clicks on the card, the filled card refused naming "Buy now", Add to cart pressed by its own ref | `c2-coder/integration.txt` |
| B1 unit test: red at 35a517f, green at the fix | pass | `c2-coder/red.txt`, `c2-coder/unit-prefix.txt` |
| B2 and gridcell checks: red with each regression put back, green at the fix | pass | `c2-coder/card2-red.txt`, `c2-coder/card2-probe.txt` |
| main 6d55cbd and the branch on the same forced points, dpr 1 and 2 | pass, 56 of 56 the same | `c2-coder/edges-table.txt` |
| main and the branch on a row of gridcells, a tree item and a menu item | pass, no shape worse than main | `c2-coder/role-rows.txt`, `c2-coder/role-rows-after.txt` |
| test lines changed since tests commit b289a91 | two changes, both ruled accepted by the r4 verifier (DECISIONS.md) | `c2-coder/tests-diff-summary.txt` |
| focus, frontmost and prerender results in `t_abx.py` (11) | not exercised, screen locked | `c2-coder/screen-state.txt` |

## Decisions made without the user

- The B1 and B2 fix follows the r2 reviewer's prototype: the point's own pixel judges a cover, and the other pixels
  look only for the element's own control. The trade is main's own: at 1x, a point 0.3 px from a classic scrollbar
  prints ok while the press lands on the scrollbar (#212).
- `gridcell` stays out of the roles `COVER_JS` counts as a separate control. A gridcell is part of its row, and main
  presses a row through its cells.
- The DECISIONS.md entry is shortened to the rule plus one evidence line per decision (r2 N4). The verifiers'
  test-change rulings are kept word for word.
- The gatekeeper left the PR open as a draft on one blocking finding that main shares at about the same rate
  (R4-B1). Severity (b) makes a false `ok` blocking whether or not main does better.

## Not exercised, inferred and deferred

- 11 results in `t_abx.py` were not exercised because the screen was locked (`r3vf1-verifier/screen-state.txt`):
  the focus and frontmost checks, and the prerender check, whose hidden window prerenders nothing. The diff does not
  touch launch or focus code.
- Inferred from the rule and not run: a handler attached by script, with no role and no `onclick` attribute, is not
  seen, as on main. The earlier inferred item, a card with no `aria-label` whose only text is its button's, is now
  reproduced as the blocking finding above.
- Problems main already has, filed in loop 4: a flaky key-window check that catches the previous key-up (#209), a
  menu item's shortcut hint pressed about 1 in 6 times (#210), an onclick span that calls preventDefault inside a
  native link card (#211), and a press within a pixel of a classic scrollbar that lands on it while abx prints ok
  (#212).
- Left from the r2 review: the docstring at `abx/tests/test_nested_control.py:155` still names the "nearest whole
  pixel" model (N2), because changing it is a test-line change. One cold-start refusal stays unreproduced (N3).
- Left from the r3 review: seven nits (R3-N1 to R3-N7) stay open (`r3-review/verdict.json`).
- The review2 nit about stale "waits for the verifier's ruling" text (R4-N1) is fixed in this REPORT.md and the PR
  body.
- No follow-up issue yet: the loop cap was not reached, so the open nits go to the next fix wave or to a follow-up
  issue at the cap.

## Earlier proof (loop 4, still the rule at this head)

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

### c2-coder — coder round 2

gate: `{"gate": "pass", "stage": "06-code-fix-wave", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["tests-untouched diff since tests commit b289a91", "t_abx.py focus/frontmost checks (11 results)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 0c07c038 (after git merge origin/main 6d55cbd): 1086 passed | pass | `c2-coder/unit.txt` |
| integration t_abx.py at 0c07c038: 264 PASS, 0 FAIL, 11 not exercised (screen locked), all 17 #165 checks 250-266 PASS | pass | `c2-coder/integration.txt` |
| the issue's proof: 8 clicks on the Red shoe card land on the card 8 of 8, the Blue shoe card is refused naming 'Buy now', Add to cart by its own ref is pressed (t_abx checks 250-252) | pass | `c2-coder/integration.txt` |
| B1 unit test red at 35a517f (2 failed, 'covered by div'), green after the fix | pass | `c2-coder/red.txt` |
| B2 and gridcell t_abx checks fail with each regression put back (rvf1 SCROLLER_JS, gridcell a control role) and pass at the fix | pass | `c2-coder/card2-red.txt` |
| main-vs-branch regression run: 56 forced points (frame scrollbar, scaled scroll container, last visible pixel) at dpr 1 and 2 on main 6d55cbd and the branch: 56 of 56 the same | pass | `c2-coder/edges-table.txt` |
| main-vs-branch on a row of gridcells, a parent tree item and a menu item holding a menuitemcheckbox (10 clicks each, dpr 2): row 10 of 10 as main; tree and menu item never press the inner item where main did 8 of 10 | pass | `c2-coder/role-rows-after.txt` |
| tests-untouched diff since tests commit b289a91 | not-exercised | Two changed test lines wait for the verifier's ruling (a coder never rules): test_nested_control.py:140 drops the cdp.hits == [20] pin that main's #174 wheel breaks, and the merge renumbers the 15 #165 t_abx check indices 115-129 to 250-264. tests-diff-summary.txt, raw tests-diff.txt |
| t_abx.py focus/frontmost checks (11 results) | not-exercised | screen locked: screen-state.txt is com.apple.loginwindow; integration.txt NOT-EXERCISED lines |

### r4-verifier — verifier round 4

gate: `{"gate": "pass", "stage": "06-verify-after-fix-wave", "round": 4, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py (11)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at 8eda7a0a: 1086 passed | pass | `r4-verifier/unit.txt` |
| integration t_abx.py at 8eda7a0a: 264 PASS, 0 FAIL, 11 not exercised (screen locked); all 17 #165 checks PASS, including the new B2 scaled scroll container and c2 gridcell row checks | pass | `r4-verifier/integration.txt` |
| focus/frontmost checks in t_abx.py (11) | not-exercised | screen locked: com.apple.loginwindow frontmost before every run (screen-state.txt, screen-state-integration.txt, screen-state-repro.txt) |
| the issue's proof, main 6d55cbd vs HEAD, same www, the r3 verifier's repro.py: Red shoe card clicked 20x -> HEAD 20 ok, 20 mousedowns on the card, 0 on Add to cart (main: 12 card, 8 cart); Blue shoe refused 3/3 naming 'Buy now', nothing pressed (main pressed Buy now 3/3); Add to cart by its own ref pressed 3/3 on both | pass | `r4-verifier/repro-HEAD.txt` |
| V1/B1 and V2/B2 closed, main-vs-branch regression run: frame_edge (frame scrollbar), clip_shapes (scaled/zoomed scroll containers) and edge_click (R1's last-pixel points) at dpr 1 and 2, forced points, same tools on main 6d55cbd and HEAD: 56 of 56 cases do the same thing, 0 differ; every V1/V2 row presses #t as main and as a raw press does | pass | `r4-verifier/edges-table.txt` |
| main-vs-branch regression run, other shapes: r1 review fold point 1 mousedown on both (fold.txt); hunt shapes on HEAD never worse than main (tile 10/10 tile vs main 4/10, row 10/10 row vs main 7/10, tab 10/10 link vs main 9/10, menu item and combobox the same, repro-main.txt); role rows at dpr 1 and 2: gridcell row 10/10 as main, tree item and menu item press the parent/item or refuse by the child's name where main pressed the child 8/10 (role-rows.txt) | pass | `r4-verifier/role-rows.txt` |
| tests untouched: against main the branch removes or changes 0 test lines; the c2 round's two changed test lines (test_nested_control.py:140 drops the hit-list pin; merge renumbers the 15 #165 t_abx checks 115-129 -> 250-264) are ruled accepted in DECISIONS.md by this verifier; renumbering is the only change to the branch's 124 added t_abx lines and the check names map 1:1; the relaxed unit test still fails when a foreign cover is dodged | pass | `r4-verifier/tests-diff-vs-main.txt` |

### r3-review — code-reviewer round 3

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 3, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration t_abx.py at this head"], "blocking": 0, "should_fix": 2, "nit": 7, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at f77a3c9b: 1086 passed | pass | `r3-review/unit.txt` |
| tests untouched: against merge base 6d55cbd the branch removes or changes 0 lines under abx/tests and stealth-check/t_abx.py; the c2 changes since the tests commit are ruled in DECISIONS.md by the r4 verifier | pass | `r3-review/tests-diff.txt` |
| the issue's proof, main vs branch (r4 verifier raw files, read): Red shoe 20/20 on the card at HEAD vs 12 card + 8 cart on main 6d55cbd; Blue shoe refused 3/3 naming 'Buy now' vs main pressing it 3/3; t_abx #165 checks 250-266 all PASS; code unchanged since that run (git diff 0c07c038 HEAD touches only DECISIONS.md and evidence) | pass | `r3-review/../r4-verifier/repro-HEAD.txt` |
| integration t_abx.py at this head | not-exercised | reviewer round: not rerun; the r4 verifier's run at 8eda7a0a covers code head 0c07c038 (../r4-verifier/integration.txt: 264 PASS, 0 FAIL, 11 not exercised, screen locked) |

Findings:
- **R3-S1** (should-fix) origin/main moved to 319c655 (#403, #358 calendar). git merge-tree reports content conflicts in DECISIONS.md and stealth-check/t_abx.py, and main's #358 checks now use ALL_CHECKS[250..253], the same indices as the first four #165 checks. The merge the merge rule requires has to move the 17 #165 checks to 254-270 again, which is a changed test line that needs a verifier ruling, and REPORT.md, the PR body and the DECISIONS.md ruling all name 250-266. — tests-diff.txt (merge-tree output: CONFLICT (content) in DECISIONS.md and stealth-check/t_abx.py; main's check(ALL_CHECKS[250..253]) lines)
- **R3-S2** (should-fix) Still open from the r4 verifier (V4-N1). DESIGN-abx.md says a hit inside 'an explicit role the snapshot lists' is another control, but COVER_JS uses INTERACTIVE - {"gridcell"} (page.py:241), so a click on a row lands in its gridcells and is pressed. A reader of the design expects a row ref to be refused by its own cells. — page.py:241 `% (json.dumps(sorted(INTERACTIVE - {"gridcell"})), OWN)`; DESIGN-abx.md:255 `or an explicit role the snapshot lists: a card's own "Add to cart", #165)`; ../r4-verifier/integration.txt:157 (row click lands in g1/g3/g2)

### r3vf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "07-review-fix-wave", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["tests-untouched diff for this round", "main-vs-branch regression run", "t_abx.py focus/frontmost/prerender results (11)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) on the merge of main 319c655 into 4000b6a4, conflicts resolved (the tree af39d475 commits): 1086 passed | pass | `r3vf1-coder/unit.txt` |
| integration t_abx.py at eb311953 (lane ports 9341/8781): 268 PASS, 0 FAIL, 11 not exercised (screen locked); the 17 #165 checks (now 254-270) and main's 4 calendar checks (250-253) all PASS | pass | `r3vf1-coder/integration.txt` |
| the issue's proof at eb311953: 8 clicks on the Red shoe card all land on the card, the Blue shoe card is refused naming 'Buy now', Add to cart by its own ref is pressed (t_abx checks 254-256, integration.txt:142-144) | pass | `r3vf1-coder/integration.txt` |
| merge resolution of t_abx.py: all 165 lines the branch added before the merge are in HEAD once ALL_CHECKS[250..266] maps to [254..270] (17 lines renumbered, 0 missing); main's 254 check names are HEAD's first 254; the branch's ALL_CHECKS[250:267] equals HEAD's [254:271]; every line of main's t_abx.py is in HEAD | pass | `r3vf1-coder/t_abx-renumber-check.txt` |
| tests-untouched diff for this round | not-exercised | a changed test line waits for the verifier's ruling (a coder never rules): the merge af39d475 renumbers the 17 #165 check() lines from ALL_CHECKS[250..266] to [254..270]; the 11 other removed lines in its remerge diff are main's #358 names moved above the #165 names, unchanged; no non-merge commit of this round touches a test; against main 319c655 the branch removes or changes 0 test lines (raw: tests-diff.txt; coder's note in DECISIONS.md under the c2 ruling) |
| main-vs-branch regression run | not-exercised | this round changes no code: git diff 0c07c038 HEAD -- abx/abx is empty and main 319c655 changed nothing under abx/ since 6d55cbd (code-diff.txt); the r4 verifier's main-vs-branch runs cover code head 0c07c038; main's own t_abx checks all pass on the branch (integration.txt) |
| t_abx.py focus/frontmost/prerender results (11) | not-exercised | screen locked: screen-state.txt is com.apple.loginwindow; integration.txt NOT-EXERCISED lines; this round touches no launch or focus code |

### r3vf1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "07-review-fix-wave", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["main-vs-branch regression run", "t_abx.py focus/frontmost/prerender results (11)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at a6144220: 1086 passed, exit 0 | pass | `r3vf1-verifier/unit.txt` |
| integration t_abx.py at a6144220 (CDP 9343, web 8783): 267 PASS, 1 FAIL, 11 not exercised (screen locked); the one FAIL is check 138 (#182 strip, Dec 25), a flake by the 0-of-3 rule: it passed 3 of 3 runs on its own at a6144220 and 3 of 3 on main 319c655, and in a second full run at a6144220 stopped after about 120 checks; the 17 #165 checks (254-270) and main's 4 calendar checks (250-253) all PASS | pass | `r3vf1-verifier/integration.txt` |
| strip check 138 repeated after the FAIL: HEAD 3 of 3 PASS alone, main 319c655 3 of 3 PASS alone, HEAD PASS in a partial full rerun; check_strip is byte-identical to main's | pass | `r3vf1-verifier/strip-flake.txt` |
| the issue's proof at a6144220: 8 card clicks all land on the card, the filled card is refused naming 'Buy now', Add to cart by its own ref is pressed (t_abx checks 254-256) | pass | `r3vf1-verifier/integration.txt` |
| tests-untouched diff for this wave: no non-merge commit since 4000b6a4 touches abx/tests or t_abx.py; the merge af39d475 changes only the 17 #165 check() indices 250..266 -> 254..270 (AST audit RESULT PASS), ruled accepted in DECISIONS.md by this verifier; against main the branch removes or changes 0 test lines | pass | `r3vf1-verifier/renumber-audit.txt` |
| main-vs-branch regression run | not-exercised | this wave changes no code: git diff 4000b6a4 HEAD -- abx/abx and git diff 0c07c038 HEAD -- abx/abx are empty (tests-diff.txt); the r4 verifier's main-vs-branch runs cover code head 0c07c038. The one check that failed here was run against main too (strip-repeat-main.txt). |
| t_abx.py focus/frontmost/prerender results (11) | not-exercised | screen locked: screen-state.txt is com.apple.loginwindow; integration.txt NOT-EXERCISED lines |

### review2 — code-reviewer round 2

gate: `{"gate": "fail", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration t_abx.py at this head", "main-vs-branch regression run"], "blocking": 1, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at 8d4c7bd3: 1086 passed, exit 0 | pass | `review2/unit.txt` |
| tests untouched: against merge base 319c655 (= origin/main) the branch removes or changes 0 lines under abx/tests and stealth-check/t_abx.py; no test commit since the r3vf1 verifier's ruling; HEAD merges cleanly with origin/main | pass | `review2/tests-diff.txt` |
| the issue's proof (t_abx checks 254-256 on card.html): 8 of 8 clicks on the card, the filled card refused naming 'Buy now', Add to cart pressed by its own ref; run by the r3vf1 verifier at a6144220, and git diff a6144220 HEAD -- abx stealth-check skills DESIGN-abx.md is empty | pass | `review2/../r3vf1-verifier/integration.txt` |
| integration t_abx.py at this head | not-exercised | reviewer round, not rerun; code and tests are unchanged since the r3vf1 verifier's run at a6144220 (../r3vf1-verifier/integration.txt: 267 PASS, 1 FAIL ruled a flake, 11 not exercised, screen locked) |
| main-vs-branch regression run | not-exercised | reviewer round; code unchanged since the r4 verifier's main-vs-branch runs (../r4-verifier/repro-HEAD.txt, repro-main.txt). samename-*.txt is finding R4-B1's reproduction, not this check |

Findings:
- **R4-B1** (blocking) Severity (b), not a regression (main fails at the same rate). The 'same name means the control is the element' exemption compares innerText, which leaves out images, so a card whose only text is its own button's text, or a card and icon button that both have no text, counts its button as itself. abx then presses the button and prints ok. samename.html, 10 clicks per card on a fresh page each, at HEAD: an image card <div role=link> holding 'Add to cart' (snapshot: link "Red shoe Add to cart") pressed Add to cart 6 of 10; an image card holding an unnamed icon button (snapshot: link "Blue shoe", button "") pressed the icon button 7 of 10; a native <a href> image card holding 'Buy now' pressed Buy now 7 of 10. Every click printed ok. Main 319c655: 4, 7 and 7 of 10. This is the r1 verifier's V4 (blocking, an image tile whose text equals its icon button's), closed then only for a card with an aria-label. The PR title, DESIGN-abx.md and SKILL.md:254 ('abx never presses a control inside the element you named') promise these cards are safe. — samename-HEAD.txt (RESULT lines), samename-main.txt; page tools/samename.html; tool tools/samename.py
