# #165 A click on a card ref never presses the card's own button

**What changed.** `abx click <card ref>` hit-tested a random point in the card and accepted any node inside it. A click
on a product card (`- link "Red shoe"`) could therefore press the card's own `Add to cart` button while abx printed `ok`.
Now (rf2, HEAD 33c90bf):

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

`t_abx.py` 129 PASS, 0 FAIL. Checks 115-129 pin each shape on `card.html` (`rf2-coder/integration.txt`).
`t_upload.py` passed 28 of 28. Unit suite: 589 passed in 5 of 5 runs. The 4 unit tests rf2 adds fail at 79acbab
(`rf2-coder/red.txt`).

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
- `abx/tests/test_frames.py:222-223` (int to round, rf1) were ruled accepted by the r2 verifier. rf2 changes no test
  line (`rf2-coder/tests-diff.txt`).

**Unproven / not exercised.** The 3 focus/frontmost checks were not exercised because the screen was locked
(`rf2-coder/screen-state.txt`). This change does not touch focus. Device pixel ratio 1 was not measured, and the rule
does not depend on it. The following are inferred from the rule and were not run:
- A card with no `aria-label` whose only text is its button's is pressed, as on main.
- A handler attached by script, with no role and no `onclick` attribute, is not seen, as on main.
- A heading or row holding a link and other text is pressed beside the link. Main sometimes followed the link.

t_abx check 129 (the `card.html` checkbox) refused 1 of 6 clicks, naming the link. The check accepts that by design.
The measured rects predict about 0.3% per click, and 30 more clicks gave 0 refusals (`rf2-coder/acc-rate.txt`). The
menu item's hint is pressed about one click in six, on main and on the branch alike (proposed as a new issue).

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
