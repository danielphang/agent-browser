Closes #3

# #3: snapshot lists an open modal dialog first

**Status: left open as a draft, not merged.** The last review (r3-review) gate is `fail`. One should-fix finding
(R3-1) is still open: the half-cap cuts a long real modal even when the whole snapshot fits the cap, which is a
regression against main. The review loop has run 3 rounds (the cap), so the orchestrator stopped here and leaves the fix
to the next pass. No blocking finding is open.

## What changed
- `abx/abx/page.py` `format_snapshot`: rendered nodes with the AX `modal` property (from `aria-modal="true"` or
  `showModal()`) and their contents are listed right after the `<url> · <title>` line, then
  `--- (dialog open: the rest of the page is behind it) ---`, then the rest of the page. Contents are not listed twice.
  Non-modal `dialog`/`alertdialog` nodes stay in DOM order but now always get their role line. The moved block is cut
  to `max_chars // 2` (with its own `… truncated` line), and the whole output is still capped at `max_chars`.
  A new `_cap` helper does the whole-line cut. No new CDP method.
- Tests: `abx/tests/test_snapshot.py` (tests commit 5908782, later changed under recorded rulings, see below);
  `stealth-check/www/dialog.html` (80 rows, aria-modal dialog last in the DOM, closed `<dialog>`); a new check in
  `stealth-check/t_abx.py`.
- Docs: `skills/browser/SKILL.md`, `DESIGN-abx.md`, three entries in `DECISIONS.md`.

## Proof
All paths are relative to `evidence/issues/3-snapshot-modal-first/`.

| check | result | evidence file |
|---|---|---|
| New tests fail on main's page.py (red) | pass | r1-coder/red.txt |
| Integration: `snapshot --max 2000` on dialog.html lists `dialog "Sign up for offers"` on line 2 plus its Close button (`[issue #3]` check) | pass | rf2-verifier/integration.txt (line 36) |
| Real throwaway Chrome, local pages: dialog.html, native.html (`showModal`) and two.html (nested) list the dialog first with the note, uncut, at the default cap and `--max 2000` | pass | rf2-verifier/counts.txt, rf2-verifier/e2e.txt |
| Closed `visibility:hidden` drawer is not moved and gets no note; 80 of 80 page buttons listed | pass | rf2-verifier/counts.txt |
| Closed transform-hidden drawer with static `aria-modal=true`: page keeps 80 of 80 buttons (46 of 80 before fix wave 2) | pass | rf2-verifier/counts.txt, r2-review/counts.txt |
| Closed non-modal `role=dialog` drawer no longer eats the cap: 160 of 160 page buttons (0 of 160 before fix wave 1) | pass | rf1-coder/drawer-budget.txt, r1-review/drawer-budget.txt |
| Half-cap test fails on the pre-fix code and passes at HEAD | pass | rf2-verifier/red.txt |
| Unit suite, 121 passed (HEAD 799358d) | pass | rf2-verifier/pytest.txt, r3-review/pytest.txt |
| Integration t_abx.py: all checks pass except the 3 focus checks below | pass | rf2-verifier/integration.txt |
| No CDP method added; cdp.py, test_allowlist.py and TELLS.md untouched | pass | rf2-verifier/no-new-cdp.txt, r3-review/no-new-cdp.txt |
| Long real modal on a short page that fits the 12000 cap: Close button kept | **fail**: the branch drops it with `… truncated` at 6442 chars; main shows it at 7171 | r3-review/half-cap-under-cap.txt |
| Gate of every verdict | see file | gates.txt |

## Unproven / not-exercised
- Integration focus checks (frontmost app restored after launch, no focus steal during commands, restore after a
  new-tab click): not exercised because the screen was locked (frontmost=loginwindow) in every run
  (rf2-verifier/integration.txt lines 4, 48, 50). The change touches only snapshot text, not focus code.
- No real-site run (out of scope for this loop). The site in the issue was not re-run.

## Open and deferred findings
- **R3-1 (should-fix, open, blocks merge):** apply the half-cap only when the uncapped output exceeds `max_chars`.
  A 2-line candidate fix that keeps all 121 tests green is in r3-review/candidate-fix.txt. It also needs a unit test
  (short page, modal longer than half the cap, total under the cap: no `truncat`, Close button present) and the
  DECISIONS.md cost line narrowed to "when the page does not fit".
- R3-3 (nit): `_modal(node)` is evaluated twice per node (page.py:74 and 77); compute it once.
- R3-2 (nit, not a regression): a closed aria-modal drawer earlier in the DOM crowds the real open modal out of the
  moved block. Filed as a new issue.
- Also filed as new issues: a closed off-canvas `role=dialog` drawer (r1-verifier/e2e.txt) and a modal hidden only
  by opacity that is listed as open (r2-verifier/e2e.txt, r2-verifier/opacity.png).

## Decisions made without the user
- Only AX-modal nodes are moved to the top. This narrows the issue's literal "dialog/alertdialog" wording, because a
  closed off-canvas `role=dialog` drawer used up the whole cap (DECISIONS.md, fix wave 1).
- The moved block gets at most half the cap, because Chrome reports a closed drawer with a static `aria-modal=true` as
  modal. Such a drawer still gets the false "behind it" note; SKILL.md tells the agent to check with `abx screenshot`
  (DECISIONS.md, fix wave 2).
- Test rulings: `test_alertdialog_and_aria_modal_also_hoisted` (tests commit 5908782) was replaced, because it asserted
  that modal=false dialogs are moved to the top, which is the R1 defect. The replacement tests assert the new behaviour
  and add the closed-drawer and half-cap cases (DECISIONS.md, round 2 and fix wave 1). The coder recorded these rulings
  as "orchestrator to confirm", and they are **not yet confirmed**. That is a second reason this PR is not merged.
- No new CDP method was added (for example `DOM.getBoxModel`, to tell a closed drawer from an open one).
