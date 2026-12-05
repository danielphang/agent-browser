# #165 A click on a card ref never presses the card's own button

**What changed.** `abx click <card ref>` hit-tested a random point in the card and accepted any node inside it. A click
on a product card (`- link "Red shoe"`) could therefore press the card's own `Add to cart` button while abx printed `ok`.
Now (rf1, HEAD 22b9397):

- `COVER_JS` walks from the hit node up to the clicked element. If it crosses another control on the way (`a[href]`,
  button, input, select, textarea, summary, `[onclick]`, or an ARIA role the snapshot lists), the point belongs to
  that control: `covered by its own <role> "<name>"`. Three exceptions follow.
  1. A control with the element's name (`aria-label` first, else its text) is the element, like a link that only
     wraps its button.
  2. An element that is not itself a link or a button (a menu item, tab or combobox) stands for its link or field,
     or for a button whose name begins its own. Any other button inside it, like a tab's close button, is separate.
  3. A user-agent or closed shadow tree counts as its host.
- `click_node` draws another point for a press, up to 10 points, then refuses and presses nothing. A hover takes the
  first point, because the pointer is still on the element.
- `cover()` now hit-tests the nearest whole pixel, because Chrome presses there (`rf1-coder/edge.txt`). Before, it
  truncated, so a point less than half a pixel above a button pressed the button and printed `ok`
  (`rf1-coder/trace-after-60.txt`).

There is no new CDP method, and TELLS.md is unchanged. SKILL.md, DESIGN-abx.md and DECISIONS.md ("#165") describe the
rule.

**Proof.** Every shape uses the same reproduction on main 8495ad2 and on the branch (`rf1-coder/main-vs-branch.txt`):

| shape | main 8495ad2 | branch 22b9397 |
|---|---|---|
| card, its button the bottom half (20 clicks) | Add to cart 15, all `ok` | card 20 |
| card its button fills | Buy now 3 of 3, `ok` | refused by name, nothing pressed |
| the inner button by its own ref | pressed 3 of 3 | pressed 3 of 3 |
| hover on the filled card | `ok` 3 of 3 | `ok` 3 of 3 |
| menu item: link + hint (40) | link 33, hint 7 | link 32, hint 8 |
| menu item wrapping its button + hint (20) | button 20 | button 20 |
| icon-only image tile (10) | cart pressed 6 | tile 10 |
| row with an `onclick` Delete span (10) | Delete pressed 5 | row 10 |
| tab: link + close (10) | close pressed 2 | link 10 |
| closable tab (20) | close pressed 4 | tab 20 |
| `type` into an ARIA 1.1 combobox wrapper (3) | typed 3 | typed 3 |

`t_abx.py` 126 PASS, 0 FAIL. Checks 115-126 pin each shape on `card.html` (`rf1-coder/integration.txt`).
`t_upload.py` passed 28 of 28. Unit suite: 585 passed in 5 of 5 runs. The two added unit tests fail on 8249263
(`rf1-coder/red.txt`).

**Decisions made without you** (DECISIONS.md, "#165"):

- Which inner control counts as the element (name, then kind). r1's text rule failed four shapes in the r1 verifier's
  hunt (`r1-verifier/main-vs-branch.txt`).
- `[onclick]` and `summary` count as controls. The issue listed them, and they are read as markup, which the page
  cannot see.
- A hover does not redraw.
- The hit test rounds. Pressing at whole pixels instead would be a tell, because `pointerdown` carries the fraction
  (`rf1-coder/coords.txt`).
- **Test change for the r2 verifier to rule:** `abx/tests/test_frames.py:222-223` now assert `round(...)` instead of
  `int(...)` (`rf1-coder/tests-removed-lines.txt`).
- 10 points. A button that fills half the aimed area makes about 1 in 1000 clicks refused.

**Unproven / not exercised.** The 3 focus/frontmost checks were not exercised because the screen was locked
(`rf1-coder/screen-state.txt`). This change does not touch focus. The following are inferred from the rule and were
not run:
- A card with no `aria-label` whose only text is its button's is pressed, as on main.
- A handler attached by script, with no role and no `onclick` attribute, is not seen, as on main.
- The rounding was measured in the top frame only.
- On a menu item, the hint beside its link is pressed about one click in six, on main and on the branch alike. This
  is proposed as a new issue.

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
