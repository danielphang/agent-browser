# #165 A click on a card ref never presses the card's own button

**What changed.** `abx click <card ref>` hit-tested a random point in the card and accepted any node inside it, so a
click on a product card (`- link "Red shoe"`) could press the card's own `Add to cart` button, and abx printed `ok`.
Now:

- `COVER_JS` walks from the hit node up to the clicked element. If it crosses another control on the way (`a[href]`,
  button, input, select, textarea, or an element whose first ARIA role is one the snapshot lists as interactive),
  the point is that control's: `covered by its own button "Add to cart"`. Two exceptions. A control that holds all
  of the element's text (a menu item that only wraps its link) counts as the element itself. A user-agent or closed
  shadow tree counts as its host. On Chrome 158, file and date inputs hit-test into user-agent nodes
  (`r1-coder/ua-shadow-hits.txt`).
- `click_node` draws another point for that answer, up to 10 points, then refuses with
  `not clickable (covered by its own button "<name>")` and presses nothing. A button the hover reveals under the
  pointer is avoided the same way. `cover` returns the answer unchanged; the AX lookup would have renamed it
  `covered by button ...`.
- `hover` and `type` share the path. A foreign cover (a banner over part of a link) is still refused at the first
  point, as on main.

No new CDP method, so TELLS.md is unchanged. The extra hit tests and isolated-world calls are invisible to the page.
SKILL.md, DESIGN-abx.md and DECISIONS.md ("#165") describe the rule.

**Proof.** Same fixture (`stealth-check/www/card.html`), same 8 clicks:

| run | presses on the card's own button | filled card | button by its own ref | menu item wrapping its link |
|---|---|---|---|---|
| main 8495ad2 repro (`r1-coder/repro-main.txt`) | 2 of 8, all `ok` | "Buy now" pressed, `ok` | pressed | link followed |
| main 8495ad2 t_abx (`r1-coder/integration-main.txt`) | 4 of 8, all `ok` (check 115 FAIL) | pressed (116 FAIL) | pressed (117 PASS) | followed (118 PASS) |
| branch repro (`r1-coder/repro-branch.txt`) | 0 of 8 | refused by name, nothing pressed | pressed | link followed |
| branch t_abx (`r1-coder/integration.txt`) | 0 of 8 (115 PASS) | refused (116 PASS) | pressed (117 PASS) | followed (118 PASS) |

The same `t_abx.py` on main and on the branch: no check passes on main and fails on the branch
(`r1-coder/main-vs-branch.txt`). Main's third FAIL, check 113 (#164 V1), comes from the harness: its key window
(+-300 ms) caught the last keyup of the previous command, `('u', 'e', 'latefield')`. That check passes on the branch,
and this change does not touch typing. It is proposed as a new issue. The upload paths that also go through
`COVER_JS` pass (`r1-coder/integration-upload.txt`).

**Decisions made without you** (DECISIONS.md, "#165"):

- A control that holds all the element's text is not "its own". Without this exception, a menu item that only wraps
  its link would refuse main's working click, or land on its padding and do nothing. Leftover case: a card whose only
  text is its button's is pressed, as on main.
- 10 points. A button that fills half the aimed area gets about 1 in 1000 clicks refused.
- `hover` keeps the same rule, so the path has one rule.

**Unproven / not exercised.** The 3 focus/frontmost checks in `t_abx.py` were not exercised: the screen was locked
(`r1-coder/screen-state.txt`), and this change does not touch focus. The wrapper rule has been run on one shape
(`<li role=menuitem><a href>`). Tabs holding a link and a close button are reasoned about but not run.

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
