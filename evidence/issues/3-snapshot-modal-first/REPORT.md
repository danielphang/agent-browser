Closes #3
Closes #40

# #3: snapshot lists an open modal dialog first

**Outcome:** merged at the loop cap. The last verifier (`rvf1-verifier`) and the last reviewer (`r2-review2`, who read
the final rebased diff) both gate `pass`. The remaining nits and the not-exercised focus checks are deferred to
**#138**. The branch is rebased on origin/main 7ef6733. The unit suite on the rebased branch is in `rebased-tests.txt`.

## What changed
- `abx/abx/page.py` `format_snapshot`: modal nodes that are **on screen** come right after the `<url> · <title>` line,
  with their contents. A modal node is one with the AX `modal` property (`aria-modal="true"` or `showModal()`). Next
  comes `--- (dialog open: the rest of the page is behind it) ---`, then the rest of the page. Contents are not listed
  twice. These keep their place in the page: an off-screen modal (a closed drawer that keeps `aria-modal`) and
  non-modal `dialog`/`alertdialog` nodes. Non-modal dialogs now always get their role line. Only the whole output is
  capped; the moved block has no cap of its own. With `--find`, the note stays only when a moved line matches.
- `Tab.on_screen` and `modal_ids` (`cli.py` calls them only when the page has a modal node): a modal is on screen when
  its `DOM.getContentQuads` box overlaps the viewport (`Page.getLayoutMetrics`). A zero-area box is judged by its
  first descendant box with area; with none, it counts as on screen. Headless UI is that case: a relative wrapper
  whose children are `position:fixed`. Both CDP methods were already allowlisted, so there is no new method and
  nothing runs in the page.
- Tests: `abx/tests/test_snapshot.py`; `stealth-check/www/dialog.html`, `drawermodal.html`, `headlessmodal.html`;
  integration checks `ALL_CHECKS[69]`-`[71]` in `stealth-check/t_abx.py`.
- Docs: `skills/browser/SKILL.md`, `DESIGN-abx.md`, `DECISIONS.md`.

## Proof (final code)
All paths are relative to `evidence/issues/3-snapshot-modal-first/`. Rows come from the independent verifier unless noted.

| check | result | evidence file |
|---|---|---|
| Issue's Done-when: on a long local page with the modal at the end of the DOM, `snapshot --max 2000` prints `dialog "Sign up for offers"` on line 2 and its Close button (`ALL_CHECKS[69]`) | pass | rvf1-verifier/integration.txt (line 52) |
| #40: a closed aria-modal drawer earlier in the DOM stays in the page, and the open modal is listed first at `--max 12000` and `4000` | pass | rvf1-verifier/integration.txt (lines 53-54) |
| Headless UI shapes: the closed zero-area drawer stays in the page and the open modal is listed first (`ALL_CHECKS[71]`) | pass | rvf1-verifier/integration.txt (line 55) |
| Integration t_abx.py: 71 PASS; the only 3 FAILs are lock-forced `NOT EXERCISED` | pass | rvf1-verifier/integration.txt |
| Main vs branch, 8 local pages x 2 caps (throwaway Chromes): the branch lists the Close button on every open-modal page where main does, and in 5 cases where main does not; closed drawers match main | pass | rvf1-verifier/regression.txt |
| New tests fail on the previous code | pass | rvf1-verifier/red-recheck.txt |
| Unit suite, 295 passed (reviewer, final diff) | pass | r2-review2/pytest.txt |
| Unit suite on the rebased branch (gatekeeper) | pass | rebased-tests.txt |
| No test line removed or changed vs origin/main; the one removal vs the tests commit is ruled in DECISIONS.md | pass | r2-review2/tests-diff.txt |
| No new CDP method; cdp.py, test_allowlist.py, TELLS.md untouched | pass | r2-review2/no-new-cdp.txt |
| Gate of every verdict (none invalid) | see file | gates.txt |

## Unproven / not-exercised
- The integration focus checks were not exercised because the screen was locked
  (`rvf1-verifier/screen-state-integration.txt`; `integration.txt` lines 4, 77, 80). They cover the frontmost app
  restored after launch, no focus steal, and restore after a new-tab click. The diff does not touch chrome.py or the
  launch/focus code; `cli.py` only adds the `on_screen` call in `cmd_snapshot`. Deferred to #138.
- No real-site run was done; the Baylands page from the issue was not re-run.

## Deferred (follow-up #138)
- RR2-1 (nit): `Tab.on_screen` accepts a list or a dict, but only the dict is used outside tests.
- RR2-2 (nit): the `modal_ids` docstring says "DOM order"; the walk is in AX tree order.
- RR2-3 (nit, assumption, not reproduced): an aria-modal wrapper with area off screen whose fixed panel is on screen
  stays in page order. main behaves the same.
- RV-3 (nit): with `--find`, the note is dropped when no moved line matches. main behaves the same.
- RV-4 (nit): an unnamed non-modal dialog prints `- dialog ""`, and SKILL.md does not say dialogs are listed.
- The not-exercised focus checks above.
- Accepted costs, not deferred (DECISIONS.md): a closed modal hidden only by `opacity:0` while on screen is still moved
  up (#39). At small caps the moved modal takes room from page buttons behind it (V4-2).

## Decisions made without the user
- Only AX-modal nodes are moved to the top, and only when they are on screen. This narrows the issue's literal
  "dialog/alertdialog" wording, because closed drawers used up the cap (DECISIONS.md, #3 fix wave 1 and loop 3).
- The snapshot measures modal boxes with `DOM.getContentQuads`, which is allowlisted and already used by every click.
  It runs only when the page has a modal node. For a zero-area box, descendants are measured until one has area
  (DECISIONS.md, rf4 and rvf1).
- Test rulings: the round-4 verifier ruled the removed `test_alertdialog_and_aria_modal_also_hoisted` and the
  replaced half-cap test `accepted` (DECISIONS.md, "Test-change rulings for #3").
- Gatekeeper: merged at the cap with nits deferred to #138, and this PR also closes #40. The two verifier-proposed
  issues (V4-1, V5-1) were not filed because this branch fixed both (DECISIONS.md, "Gatekeeper for #3").

## All verdicts (generated by scripts/report.py)
### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-3-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["full integration suite stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red: new snapshot dialog tests fail on main code (3 failed, 114 passed) | pass | `r1-coder/red.txt` |
| unit suite green after implementation (117 passed) | pass | `r1-coder/pytest.txt` |
| tests unchanged since tests commit 5908782 | pass | `r1-coder/tests-diff.txt` |
| no new CDP method in production diff | pass | `r1-coder/no-new-cdp.txt` |
| real Chrome (throwaway, CDP 9345): snapshot --max 2000 of dialog.html — before: no modal; after: dialog + Close modal right after header, note line, closed <dialog> not listed | pass | `r1-coder/local-proof.txt` |
| t_abx.py dialog check condition evaluated on the real before/after outputs (False/True) | pass | `r1-coder/check-logic.txt` |
| full integration suite stealth-check/t_abx.py | not-exercised | Not run by this coder: the brief reserves integration runs for lane A, one at a time; the change is output formatting only (no input/stealth behaviour). The new check was evaluated against real outputs instead (check-logic.txt). |

### r1-review — code-reviewer round 1

gate: `{"gate": "fail", "stage": "issue-3-review", "round": 1, "role": "code-reviewer", "failed_checks": ["cap budget with a closed non-modal drawer (role=dialog, modal=false, 299 links, last in DOM), default cap: branch shows 0 of 160 page buttons, main shows 160 of 160"], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at bae28ed: 119 passed | pass | `r1-review/pytest.txt` |
| no CDP method token added/removed in abx/abx production diff | pass | `r1-review/no-new-cdp.txt` |
| issue proof present: stealth-check/www/dialog.html + t_abx.py check 'snapshot: open dialog listed first, survives --max 2000' (line 2 = dialog, Close modal, note, truncated); r2-verifier e2e.txt before/after on throwaway Chrome | pass | `r1-review/../r2-verifier/e2e.txt` |
| cap budget with a closed non-modal drawer (role=dialog, modal=false, 299 links, last in DOM), default cap: branch shows 0 of 160 page buttons, main shows 160 of 160 | fail | `r1-review/drawer-budget.txt` |

Findings:
- **R1** (should-fix) Every non-ignored role=dialog/alertdialog is hoisted, including non-modal ones Chrome reports modal=false: closed off-canvas nav drawers (common: menu drawers, cart/filter panels marked role=dialog, hidden only by transform). Hoisted first, such a drawer spends the cap before any page content. Repro (unit-level, real format_snapshot): a 299-link closed drawer at the end of the DOM -> branch prints 0 of 160 page buttons at the default 12000 cap, main printed all 160. Real Chrome confirms the closed drawer is hoisted above the page heading (r2-verifier/e2e-r1pages.txt offscreen.html lines 66-70). The issue asked for *open* dialogs to come first; for a closed drawer this regresses snapshots on long pages, the exact failure mode the issue was filed for, now hitting the page instead of the modal. DECISIONS.md #3 r2 accepts listing non-modal ones first but does not weigh the cap cost. — drawer-budget.txt; drawer_budget.py; ../r2-verifier/e2e-r1pages.txt (offscreen.html block); ../r1-verifier/ax-props.txt (offscreen drawer modal=false)

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-3-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore)"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite re-run: 117 passed | pass | `r1-verifier/pytest.txt` |
| tests untouched since tests commit 5908782 (empty name-only diff; tests commit is additions only) | pass | `r1-verifier/tests-diff.txt` |
| no CDP method string added/removed in production diff | pass | `r1-verifier/no-new-cdp.txt` |
| integration t_abx.py: 42 PASS incl. new 'snapshot: open dialog listed first, survives --max 2000' (line2 = dialog, Close modal present, truncated last line) | pass | `r1-verifier/integration.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | Screen locked: frontmost=loginwindow (integration.txt lines 4, 48, 50 report NOT EXERCISED); output-formatting change does not touch focus code. |
| issue proof, real throwaway Chrome (9347): dialog.html snapshot --max 2000 BEFORE (main 8491e01) has no modal / no Close modal; AFTER (8d35ab7) lists dialog + heading + Close modal right after header, then the note | pass | `r1-verifier/e2e.txt` |
| native <dialog>.showModal() hoisted with its Close button (AX modal=true) | pass | `r1-verifier/e2e.txt` |
| aria-hidden ancestor modal and visibility:hidden dialog NOT hoisted, no note | pass | `r1-verifier/e2e.txt` |
| two open dialogs + nested alertdialog: each listed once, nested button not duplicated | pass | `r1-verifier/e2e.txt` |
| hoisted Close modal ref is clickable (abx click exit 0); screenshot shows the modal over the page | pass | `r1-verifier/dialog-open.png` |
| probe: no automation tells on the verifier pages (12 rows: webdriver/cdpEver/untrustedInput all false) | pass | `r1-verifier/probe.jsonl` |
| Chrome AX 'modal' property distinguishes modal from non-modal/offscreen dialogs (showModal/aria-modal true; show()/offscreen drawer/cookie alertdialog false) | pass | `r1-verifier/ax-props.txt` |

Findings:
- **V1** (should-fix) The '--- (dialog open: the rest of the page is behind it) ---' line is printed for non-modal dialogs too: a non-modal <dialog>.show() chat box and a closed off-canvas drawer (role=dialog, transform:translateX(-110%)) both produce it, and SKILL.md then tells the agent to deal with that dialog before clicking things behind it. For the closed drawer this asserts a dialog is open when none is visible, steering the agent to an offscreen Close button. Chrome already reports AX modal=false for both, so this is distinguishable without any new CDP call. — e2e.txt (nonmodal.html and offscreen.html AFTER blocks: note printed); ax-props.txt (modal=false for nonmodal/offscreen/cookie, true for dialog.html/native/Outer); pages in www/

### r2-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-3-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V1 and V2 reproduced before the fix at aa7110e: note printed for modal=false show() dialog and closed drawer; nested alertdialog 'Inner confirm' has no line | pass | `r2-coder/repro-before.txt` |
| after the fix: no note for modal=false dialogs (still listed first), note kept for modal=true, nested alertdialog has its own indented line | pass | `r2-coder/repro-after.txt` |
| new/changed tests are red against r1 page.py (3 failed) | pass | `r2-coder/red-new-tests.txt` |
| fix alone vs the tests-commit test: test_alertdialog_and_aria_modal_also_hoisted fails on its modal=false note assertion (the V1 defect it encoded) | pass | `r2-coder/pytest-before-test-ruling.txt` |
| unit suite green: 119 passed | pass | `r2-coder/pytest.txt` |
| test diff vs tests commit 5908782: one assertion changed (note present -> note present iff modal), two tests added, nothing removed | pass | `r2-coder/tests-diff.txt` |
| no CDP method string in production diff | pass | `r2-coder/no-new-cdp.txt` |
| real throwaway Chrome (CDP 9348, local pages on 8788): dialog/native show the note; nonmodal/offscreen listed first without it; two.html shows 'alertdialog "Inner confirm"' nested under Outer, note present; inert not hoisted | pass | `r2-coder/e2e.txt` |
| integration t_abx.py: 42 PASS incl. 'snapshot: open dialog listed first, survives --max 2000' | pass | `r2-coder/integration.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | Screen locked: frontmost=com.apple.loginwindow (integration.txt INFO line and the 3 NOT EXERCISED lines). Change is output formatting only. |

### r2-review — code-reviewer round 2

gate: `{"gate": "fail", "stage": "issue-3-review", "round": 2, "role": "code-reviewer", "failed_checks": ["transform-only closed off-canvas drawer with static role=dialog aria-modal=true and 150 links, default cap 12000 (throwaway Chrome 9351, local page): hoisted with the 'behind it' note, only 46 of 80 page buttons listed"], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 96cea0e: 120 passed | pass | `r2-review/pytest.txt` |
| no CDP method token added/removed in abx/abx diff vs origin/main (0 matches) | pass | `r2-review/no-new-cdp.txt` |
| issue proof: dialog.html --max 2000 lists dialog + Close modal on line 2 (t_abx.py check PASS in rf1-verifier integration; e2e dialog/native/two pages first, nonmodal/offscreen in DOM order) | pass | `r2-review/../rf1-verifier/integration.txt` |
| visibility:hidden closed drawer with static aria-modal=true (throwaway Chrome 9351, local page): not hoisted, 80 of 80 page buttons, no note | pass | `r2-review/counts.txt` |
| transform-only closed off-canvas drawer with static role=dialog aria-modal=true and 150 links, default cap 12000 (throwaway Chrome 9351, local page): hoisted with the 'behind it' note, only 46 of 80 page buttons listed | fail | `r2-review/counts.txt` |

Findings:
- **R3** (should-fix) R1's fix keys on AX modal, but Chrome reports modal=true from a static aria-modal attribute even when the dialog is a closed off-canvas drawer hidden only by transform (not ignored). Such a drawer is hoisted with the note 'the rest of the page is behind it' (false: the page is fully usable) and its links spend the cap before the page: in a real throwaway Chrome at the default 12000 cap only 46 of 80 page buttons are listed (on main the drawer sits last in DOM order). This is the R1 regression narrowed, not gone, and the false note steers the agent to an off-screen close button. A visibility:hidden drawer is correctly skipped. — counts.txt; e2e.txt lines 11-12, 164, 259 (ariadrawer.html: dialog "Menu drawer" on line 1, note after 150 links, truncated); www/ariadrawer.html; www/hiddendrawer.html

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-3-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore)"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite re-run at 41f9f9f: 119 passed | pass | `r2-verifier/pytest.txt` |
| tests vs tests commit 5908782: one assertion changed (note always -> note iff modal; hoisting still asserted for all 3 cases), 2 tests added, no test removed, t_abx.py unchanged; ruling recorded in DECISIONS.md | pass | `r2-verifier/tests-diff.txt` |
| no CDP-method token added or removed in abx/abx production diff | pass | `r2-verifier/no-new-cdp.txt` |
| ISSUE PROOF, real throwaway Chrome (CDP 9349), stealth-check/www/dialog.html, snapshot --max 2000: BEFORE (main 8491e01) no dialog and no Close modal, truncated; AFTER: line 2 = dialog "Sign up for offers", Close modal [e331] on line 5, then the behind note, then the page, truncated | pass | `r2-verifier/e2e.txt` |
| --all --max 2000 on dialog.html: dialog first, Close modal listed exactly once | pass | `r2-verifier/e2e.txt` |
| dynamic modal: no dialog/no note before; after abx click on Open offers the new aria-modal dialog is first with note; clicking its hoisted Close ref removes it and the next snapshot has no dialog/no note | pass | `r2-verifier/e2e.txt` |
| screenshot confirms the dynamic modal is visible over the page when snapshot hoists it | pass | `r2-verifier/dynamic-open.png` |
| aria-modal dialog inside an open shadow root is hoisted with its button | pass | `r2-verifier/e2e.txt` |
| closed Bootstrap-style modals (display:none + aria-hidden, and aria-hidden only) not hoisted, no note | pass | `r2-verifier/e2e.txt` |
| mixed page: non-modal show() chat + late aria-modal cookie dialog: both hoisted, note printed (one is modal) | pass | `r2-verifier/e2e.txt` |
| r1 V1/V2 independently re-checked on HEAD: show() and closed drawer hoisted without note; showModal hoisted with note; nested alertdialog 'Inner confirm' has its own indented line; aria-hidden/visibility:hidden dialogs not hoisted | pass | `r2-verifier/e2e-r1pages.txt` |
| probe: 31 rows on verifier pages, webdriver/cdpEver/untrustedInput all false | pass | `r2-verifier/probe-summary.txt` |
| integration t_abx.py at 41f9f9f: 42 PASS incl. 'snapshot: open dialog listed first, survives --max 2000' | pass | `r2-verifier/integration.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | Screen locked: frontmost=com.apple.loginwindow (integration.txt lines 2, 4, 48, 50 report NOT EXERCISED). Change is snapshot formatting only; no focus code touched. |

### r3-review — correctness-reviewer round 3

gate: `{"gate": "fail", "stage": "07-review", "round": 3, "role": "correctness-reviewer", "failed_checks": ["moved modal block not truncated when the whole snapshot fits the cap (no regression vs origin/main)"], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at 41a9993 | pass | `r3-review/pytest.txt` |
| no new CDP method in abx/abx; cdp.py, test_allowlist.py, TELLS.md untouched | pass | `r3-review/no-new-cdp.txt` |
| moved modal block not truncated when the whole snapshot fits the cap (no regression vs origin/main) | fail | `r3-review/half-cap-under-cap.txt` |
| closed aria-modal drawer before the real modal: branch no worse than origin/main (both drop the modal; R3-2 nit, new issue) | pass | `r3-review/two-modals.txt` |
| candidate fix for R3-1 keeps all 121 unit tests green (scratch copy, not applied) | pass | `r3-review/candidate-fix.txt` |
| issue proof: integration check 'open dialog listed first, survives --max 2000' (verifier rf2 run, spot-checked) | pass | `r3-review/../rf2-verifier/integration.txt` |

Findings:
- **R3-1** (should-fix) The moved modal block is always cut at max_chars // 2, even when the whole snapshot fits within max_chars. A real open modal longer than half the cap (e.g. a cookie-preferences or store-picker modal with ~150 options, Close button last) on a short page loses its Close button and gets a '… truncated' line, although the full output is 7171 chars under a 12000 cap; origin/main shows it in full. This is a regression against main on exactly the button the issue is about. The half-cap only needs to apply when the output would overflow the cap (the R3 drawer case). DECISIONS.md fix-wave-2 'cost accepted' frames the tail cut as the price of the drawer guard, but in the fits case it buys nothing. — half-cap-under-cap.txt: branch '6442 chars (cap 12000); Close modal lines: 0; truncated: True' vs origin/main page.py on the same nodes '7171 chars (cap 12000); Close modal lines: 1; truncated: False'

### rf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-3-review-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| new/changed tests red against bce0ea0 page.py (2 failed: non-modal stays in page order; closed drawer does not spend the cap -> 0 == 160) | pass | `rf1-coder/red.txt` |
| unit suite green with the fix: 120 passed | pass | `rf1-coder/pytest.txt` |
| R1 repro (reviewer's drawer_budget.py) after the fix: line1 is a page button, 160 of 160 page buttons shown at the default cap, no note | pass | `rf1-coder/drawer-budget.txt` |
| real throwaway Chrome (CDP 9350, local r2-coder/www pages on 8790): dialog/native/two still moved to the top with the note (nested alertdialog line kept); nonmodal (show()) and offscreen (closed drawer) start with page content, no note; inert not listed | pass | `rf1-coder/e2e.txt` |
| no CDP method token added or removed in abx/abx | pass | `rf1-coder/no-new-cdp.txt` |
| test diff vs bce0ea0: two tests that asserted hoisting of modal=false dialogs replaced by tests asserting DOM order/no note; one test added | pass | `rf1-coder/tests-diff.txt` |
| integration t_abx.py | not-exercised | This coder was not assigned lane A (only lane A runs integration). Its issue-#3 check uses an aria-modal dialog, the path this fix keeps; covered instead by the real-Chrome e2e.txt. |

### rf1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-3-review-fix", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal via lsappinfo, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1 fixed: reviewer's own drawer_budget.py against HEAD 28cd104 -> line1 is a page button, 160 of 160 page buttons at the default cap, no note (was 0 of 160) | pass | `rf1-verifier/drawer-budget.txt` |
| R1 in real throwaway Chrome (CDP 9350, local r2-coder/www on 8790): offscreen.html (closed drawer) and nonmodal.html (show()) start with page content and no note; dialog.html, native.html (showModal) and two.html (nested alertdialog kept) still listed first with the note; inert.html dialog not listed | pass | `rf1-verifier/e2e.txt` |
| R1 uncapped: closed drawer and show() dialog keep their role line in DOM order (line 164, after the last page button at 163), no note | pass | `rf1-verifier/e2e-drawer-full.txt` |
| regression: unit suite 120 passed | pass | `rf1-verifier/pytest.txt` |
| regression: integration t_abx.py 42 PASS incl. 'snapshot: open dialog listed first, survives --max 2000 [issue #3]' and all probe checks (no Runtime/input tells) | pass | `rf1-verifier/integration.txt` |
| integration focus checks (launch restore, no focus steal via lsappinfo, restore after new-tab click) | not-exercised | integration.txt: the 3 FAIL lines all say 'NOT EXERCISED: screen locked (frontmost=loginwindow)'; identical in r1-verifier and r2-verifier; the fix touches only format_snapshot (pure formatting), not focus code |
| no CDP method token added/removed in abx/abx vs origin/main or vs bce0ea0 | pass | `rf1-verifier/no-new-cdp.txt` |

### rf2-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-3-review-fix", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| new test test_modal_block_leaves_half_the_cap_to_the_page red against HEAD 3f56dfe page.py (note cut off by the cap) | pass | `rf2-coder/red.txt` |
| unit suite green with the fix: 121 passed | pass | `rf2-coder/pytest.txt` |
| real throwaway Chrome (CDP 9352, local pages on 8792): ariadrawer 80 of 80 page buttons (was 46), drawer block cut with truncation line before the note; hiddendrawer unchanged; dialog/native/two still moved to the top with the note | pass | `rf2-coder/e2e.txt` |
| per-page counts from e2e.txt: ariadrawer page buttons 80 of 80, behind-note 1; hiddendrawer 80 of 80, no note | pass | `rf2-coder/counts.txt` |
| no CDP method token added or removed in abx/abx vs origin/main | pass | `rf2-coder/no-new-cdp.txt` |
| tests only added (no test edited, skipped or deleted) | pass | `rf2-coder/tests-diff.txt` |
| integration t_abx.py | not-exercised | Not lane A (only lane A runs integration). The change only bounds the moved block; real-Chrome e2e.txt covers modal and drawer pages. |

### rf2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-3-review-fix", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal via lsappinfo, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R3 fixed in real throwaway Chrome (CDP 9353, local pages on 8793, HEAD 799358d, clean abx): ariadrawer.html (transform-hidden drawer with static aria-modal, same file as r2-review) at the default cap lists 80 of 80 page buttons (was 46 of 80 in r2-review); moved block 5982 chars <= 6000 with its own '… truncated' line before the note (raw snapshot: e2e.txt lines 2-276) | pass | `rf2-verifier/counts.txt` |
| R3 at --max 2000: moved drawer block 942 chars <= 1000, page keeps the rest (14 page buttons listed) | pass | `rf2-verifier/counts.txt` |
| issue #3 behaviour kept: dialog.html, native.html (showModal), two.html (nested) still list the dialog first with the note, untruncated, at default and --max 2000; hiddendrawer.html not moved, no note, 80 of 80 | pass | `rf2-verifier/counts.txt` |
| new unit test test_modal_block_leaves_half_the_cap_to_the_page (modal=True drawer) fails on pre-fix page.py (3f56dfe) and passes at HEAD | pass | `rf2-verifier/red.txt` |
| e2e raw output: committed abx snapshot on all five local pages, every command exit 0 | pass | `rf2-verifier/e2e.txt` |
| DECISIONS.md records that a static-aria-modal closed drawer still gets the false note and up to half the cap; DESIGN-abx.md and SKILL.md updated to match (note visible on ariadrawer.html: e2e.txt line 113) | pass | `rf2-verifier/docs-diff.txt` |
| regression: unit suite 121 passed | pass | `rf2-verifier/pytest.txt` |
| regression: integration t_abx.py 42 PASS incl. 'snapshot: open dialog listed first, survives --max 2000 [issue #3]' and probe checks | pass | `rf2-verifier/integration.txt` |
| integration focus checks (launch restore, no focus steal via lsappinfo, restore after new-tab click) | not-exercised | integration.txt lines 4, 48, 50: 'NOT EXERCISED: screen locked (frontmost=loginwindow)'; same as rf1-verifier; the fix touches only format_snapshot text, not focus code |
| no CDP method token added/removed in abx/abx vs origin/main or vs 3f56dfe | pass | `rf2-verifier/no-new-cdp.txt` |

### c2-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-3-code (loop 3 carry-over)", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore)", "main-vs-branch regression run on the local pages in real Chrome"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q), rebased on origin/main 7ef6733: 292 passed | pass | `c2-coder/pytest.txt` |
| new tests red for the right reason: on-screen filter undone -> #40/off-screen/CLI tests fail; half-cap restored -> R3-1 test fails (scratch copies) | pass | `c2-coder/red.txt` |
| R3-1 repro (r3-review/half_cap_under_cap.py): Close modal kept, not truncated, 7564 of 12000 chars | pass | `c2-coder/half-cap-under-cap.txt` |
| integration t_abx.py: 70 PASS incl. 'open dialog listed first, survives --max 2000' and the new drawermodal.html check at --max 12000 and 4000 (#40: open modal on line 2, off-screen aria-modal drawer after the note) | pass | `c2-coder/integration.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen locked: screen-state.txt (com.apple.loginwindow); integration.txt FAIL lines say NOT EXERCISED: screen locked |
| tests diff vs rebased tests commit 90aa81f: only the previously ruled test_alertdialog_and_aria_modal_also_hoisted removed; nothing removed vs origin/main | pass | `c2-coder/tests-diff.txt` |
| no CDP method token added in abx/abx; cdp.py, test_allowlist.py, TELLS.md untouched | pass | `c2-coder/no-new-cdp.txt` |
| main-vs-branch regression run on the local pages in real Chrome | not-exercised | left to the verifier this round (coder ran only the branch) |

### r4-verifier — verifier round 4

gate: `{"gate": "pass-with-fixes", "stage": "issue-3-verify (loop 3 carry-over, narrowed)", "round": 4, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore)"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at 61e051d: 292 passed | pass | `r4-verifier/pytest.txt` |
| integration t_abx.py at 61e051d: 70 PASS incl. 'open dialog listed first, survives --max 2000' and the drawermodal check at --max 12000 and 4000; the only 3 FAILs are lock-forced NOT EXERCISED | pass | `r4-verifier/integration.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen locked: screen-state.txt (com.apple.loginwindow); integration.txt FAIL lines say NOT EXERCISED: screen locked |
| tests-untouched diff: nothing removed vs origin/main; rebased tests commit 90aa81f = original 5908782 except the t_abx.py check name moved into ALL_CHECKS; removed/changed lines ruled in DECISIONS.md by this verifier | pass | `r4-verifier/tests-diff.txt` |
| issue proof end to end (throwaway Chrome, local dialog.html, abx snapshot --max 2000): dialog on line 2, button "Close modal" on line 4, note on line 5, then the page, then '… truncated' | pass | `r4-verifier/e2e-branch.txt` |
| main-vs-branch regression run (same 4 local pages x default/2000 cap, origin/main 7ef6733 export vs branch): the Close button is listed by the branch in every case main lists it, and in 3 more (dialog 2000, drawermodal default and 2000); main is never better on the issue's button | pass | `r4-verifier/regression.txt` |
| R3-1 fixed: r3-review/half_cap_under_cap.py at HEAD: 7564 chars, Close modal listed, not truncated (was 6442/0/truncated); in real Chrome longmodal.html default cap: Close on line 153, note after it | pass | `r4-verifier/r3-findings.txt` |
| #40 / closed aria-modal drawer: drawermodal.html in real Chrome, open modal on line 2 with Close, note, then the off-screen drawer in page order, at default and --max 2000 | pass | `r4-verifier/e2e-branch.txt` |
| R3-3: _modal(node) evaluated once per node (page.py:125) | pass | `r4-verifier/r3-findings.txt` |
| no new CDP method: no method token added in abx/abx; DOM.getContentQuads and Page.getLayoutMetrics already allowlisted; cdp.py, test_allowlist.py, TELLS.md untouched | pass | `r4-verifier/no-new-cdp.txt` |

Findings:
- **V4-1** (should-fix) The fix wave's on-screen filter skips an open modal whose role=dialog aria-modal element has a zero-height box: the Headless UI shape, a relative wrapper whose backdrop and panel are position:fixed children, portalled to the end of a long body. Its own box is (16, 3079.9, 1153, 0) against a 1185x1459 viewport, so on_screen() returns an empty set and the modal stays at the end of the DOM; at --max 2000 its Close button is cut off, the exact failure #3 is about. Not a regression against main (main drops it the same way), and the issue's own proof page passes, so not blocking; but the pre-fix-wave branch moved this modal up and the fix wave lost that. — headless-diag.txt (box and on_screen); regression.txt rows headless.html (branch close_line=None at max 2000, same as main); page www/headless.html

### rf4-coder — coder round 4

gate: `{"gate": "pass", "stage": "issue-3-fix-wave (loop 3, after verify r4)", "round": 4, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V4-1 reproduced first: new unit test test_tab_on_screen_keeps_a_zero_area_modal_box fails before the fix (set() == {1}) | pass | `rf4-coder/red.txt` |
| unit suite (cd abx && uv run pytest -q): 293 passed | pass | `rf4-coder/pytest.txt` |
| integration t_abx.py: 70 PASS incl. 'open dialog listed first, survives --max 2000' and both drawermodal checks; the only 3 FAILs are lock-forced NOT EXERCISED | pass | `rf4-coder/integration.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen locked: screen-state.txt (com.apple.loginwindow); integration.txt FAIL lines say NOT EXERCISED: screen locked |
| tests-untouched: this wave only adds one test (no removed or changed line); full diff vs tests commit 90aa81f shows only the 5 removed lines already ruled in DECISIONS.md by the r4 verifier | pass | `rf4-coder/tests-diff-this-wave.txt` |
| main-vs-branch regression run (r4 verifier's e2e.sh on the same 4 local pages, throwaway Chrome 9363, branch with fix vs r4's origin/main 7ef6733 run): headless.html Close modal now on line 3 at default and --max 2000 (main: line 163 / cut); dialog, drawermodal, longmodal rows identical to r4; main never better on the Close button | pass | `rf4-coder/regression.txt` |
| no new CDP method: only Accessibility.getFullAXTree and Page.getLayoutMetrics tokens in the branch's abx/abx diff, both allowlisted | pass | `rf4-coder/cdp-methods-added.txt` |

### r5-verifier — verifier round 5

gate: `{"gate": "pass-with-fixes", "stage": "issue-3-verify (loop 3 carry-over, narrowed, after fix wave rf4)", "round": 5, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore)"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at a04216b: 293 passed | pass | `r5-verifier/pytest.txt` |
| integration t_abx.py at a04216b: 70 PASS incl. 'open dialog listed first, survives --max 2000' and both drawermodal checks (12000/4000); the only 3 FAILs are lock-forced NOT EXERCISED | pass | `r5-verifier/integration.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen locked: screen-state.txt (com.apple.loginwindow); integration.txt FAIL lines say NOT EXERCISED: screen locked |
| tests-untouched: fix wave rf4 adds one test and removes/changes 0 test lines; 0 test lines removed vs origin/main; the 5 removed vs tests commit 90aa81f were ruled by the r4 verifier in DECISIONS.md, so no new ruling is needed | pass | `r5-verifier/tests-diff.txt` |
| issue proof end to end (throwaway Chrome 9371, local dialog.html, abx snapshot --max 2000): dialog first, button "Close modal" on outline line 4, note on line 5; main at the same cap does not list Close | pass | `r5-verifier/regression.txt` |
| main-vs-branch regression run, run by this verifier on both sides (origin/main 7ef6733 export on Chrome 9372 vs branch a04216b on 9371, same 5 local pages x default/2000): on the open-modal pages (dialog, drawermodal, headless, longmodal) the branch lists the Close button whenever main does and in 5 more cases; main better only on headlessclosed.html (finding V5-1) and on page-button count at longmodal 2000 (accepted trade-off V4-2) | pass | `r5-verifier/regression.txt` |
| V4-1 fixed: headless.html (Headless UI open modal, zero-height aria-modal wrapper) Close modal on line 3 at default and --max 2000 (main: line 163 / cut) | pass | `r5-verifier/regression.txt` |
| V4-1 test is a real guard: with the pre-fix-wave on_screen condition restored, test_tab_on_screen_keeps_a_zero_area_modal_box fails | pass | `r5-verifier/red-recheck.txt` |
| no new CDP method in the fix wave: no method token on added abx/abx lines; cdp.py, test_allowlist.py, TELLS.md untouched | pass | `r5-verifier/fixwave-code-diff.txt` |

Findings:
- **V5-1** (should-fix) The fix wave's own diff reopens the #38/#40 false positive for a CLOSED drawer in the same Headless shape: a static role=dialog aria-modal wrapper with a zero-area box whose only child is a position:fixed panel moved off screen by transform. Every zero-area box now counts as on screen, so abx moves the closed drawer to the top and prints '--- (dialog open: the rest of the page is behind it) ---' although no modal is open; at --max 2000 it also displaces 3 page buttons (branch 27, main 30). Main and the pre-fix-wave branch list it in page order with no note. Classified should-fix, not blocking under Severity (a), following the recorded precedent for this heuristic family (#39 opacity:0 closed modal accepted as a cost in DECISIONS.md; r4's V4-2 page-button trade-off ruled nit): the issue's reproduction and every open-modal page are as good or better than main, and a static closed aria-modal wrapper of this shape is uncommon (Headless UI and Radix unmount closed dialogs). The orchestrator may rule otherwise. — regression.txt rows headlessclosed.html; e2e-branch.txt block 'branch headlessclosed.html max=2000' (dialog "Menu drawer" on line 2, note after it); e2e-main.txt same page; page www/headlessclosed.html

### r1-review2 — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-3-review (burn-down loop 3, round 1 code review of the rebased branch)", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore)"], "blocking": 0, "should_fix": 2, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at dc4d651: 293 passed | pass | `r1-review2/pytest.txt` |
| tests-untouched: 0 test lines removed or changed vs origin/main in abx/tests, t_abx.py, stealth-check/www (removals vs the tests commit ruled by the r4 verifier in DECISIONS.md) | pass | `r1-review2/tests-removed-lines-vs-main.txt` |
| no new CDP method: no method token on added abx/abx lines (on_screen reuses Tab.box -> DOM.getContentQuads and Tab.viewport -> Page.getLayoutMetrics, both allowlisted); test_allowlist.py, cdp.py, TELLS.md untouched | pass | `r1-review2/no-new-cdp.txt` |
| issue proof (opened, not re-run by this reviewer): integration at a04216b 'open dialog listed first, survives --max 2000' PASS with Close modal ref and truncation, plus both drawermodal checks | pass | `r1-review2/../r5-verifier/integration.txt` |
| main-vs-branch regression run (opened, not re-run): on every open-modal page the branch lists Close whenever main does; main better only on headlessclosed.html (V5-1) and page-button counts | pass | `r1-review2/../r5-verifier/regression.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen locked in the r5 run: ../r5-verifier/screen-state.txt, ../r5-verifier/integration.txt lines 4, 76, 79 'NOT EXERCISED: screen locked'; this change touches no focus code |

Findings:
- **RV-1** (should-fix) REPORT.md describes the superseded old-branch code, not this diff: it says the PR is a draft blocked by R3-1, that the moved block is cut to max_chars // 2 by a new `_cap` helper, cites 'Unit suite, 121 passed (HEAD 799358d)', a failing half-cap row, and 'No new CDP method ... (for example DOM.getBoxModel)'. The code at HEAD has no half-cap and no _cap (grep exit 1), the suite is 293, and the snapshot now calls DOM.getContentQuads/Page.getLayoutMetrics per modal. Its table does not cite the rebased-branch evidence (c2-coder, rf4-coder, r4/r5-verifier), so merge rule (4) ('REPORT.md exists and its table proves the Done-when') does not hold as written; pasted into the PR it would mislead the user. — report-stale.txt
- **RV-2** (should-fix) Concur with r5-verifier V5-1, still open at HEAD (only evidence changed after a04216b): every zero-area modal box counts as on screen, so a closed drawer in the Headless shape (zero-area aria-modal wrapper, position:fixed panel transformed off screen) is moved to the top with a false '--- (dialog open: the rest of the page is behind it) ---' note, where main lists it in page order. Not blocking (no open modal loses its Close button vs main), but it is a case where main does better on the same page. — ../r5-verifier/regression.txt (headlessclosed.html rows), ../r5-verifier/e2e-branch.txt, ../r5-verifier/www/headlessclosed.html

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-3-review-fix (burn-down loop 3, review fix wave 1: RV-1, RV-2)", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| new unit tests fail on HEAD's page.py (red): test_modal_ids_lists_each_modals_descendants_in_dom_order, test_tab_on_screen_judges_a_zero_area_modal_by_its_first_descendant_box | pass | `rvf1-coder/red.txt` |
| unit suite (cd abx && uv run pytest -q): 295 passed | pass | `rvf1-coder/pytest.txt` |
| integration t_abx.py: 71 PASS incl. issue #3 'open dialog listed first, survives --max 2000', both drawermodal caps and the new ALL_CHECKS[71] Headless closed drawer + open modal check; the only 3 FAILs are lock-forced NOT EXERCISED | pass | `rvf1-coder/integration.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen locked: screen-state.txt (com.apple.loginwindow); integration.txt lines 4, 77, 80 'NOT EXERCISED: screen locked'; this wave touches no focus code |
| tests-untouched: this wave removes or changes 0 test lines (2 unit tests, 1 integration check and one www page added); 0 test lines removed vs origin/main | pass | `rvf1-coder/tests-diff.txt` |
| main-vs-branch regression on the r5 page set (branch rerun here on throwaway Chrome 9381; main = r5 verifier's origin/main 7ef6733 run, copied): headlessclosed.html now has no note and 30 page buttons at --max 2000, same as main (was note + 27); every other row is identical to r5-verifier/regression.txt | pass | `rvf1-coder/regression.txt` |
| no new CDP method: no method token on added abx/abx lines; cdp.py, test_allowlist.py, TELLS.md untouched | pass | `rvf1-coder/no-new-cdp.txt` |

### rvf1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-3-verify (burn-down loop 3, re-check after review fix wave 1: RV-1, RV-2)", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 57c4528 (cd abx && uv run pytest -q): 295 passed | pass | `rvf1-verifier/pytest.txt` |
| integration t_abx.py at HEAD: 71 PASS incl. 'open dialog listed first, survives --max 2000' (issue proof), both drawermodal caps and 'Headless-shaped (zero-area wrapper) closed drawer stays in the page; open modal listed first'; the only 3 FAILs are lock-forced NOT EXERCISED | pass | `rvf1-verifier/integration.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen locked: screen-state-integration.txt (com.apple.loginwindow); integration.txt lines 4, 77, 80 'NOT EXERCISED: screen locked' |
| RV-2 / V5-1: main-vs-branch regression, both run here on throwaway Chromes (branch 9383, origin/main 7ef6733 export 9384), 8 local pages x 2 caps: headlessclosed.html now has no note and the drawer in page order with 80/30 page buttons, same as main (r5 had note + 27); headlessmodal.html lists the open modal first with the closed drawer left in page order; ariadrawer/hiddendrawer stay in page order with no note as on main; every other row identical to r5-verifier/regression.txt | pass | `rvf1-verifier/regression.txt` |
| RV-2 tests are real guards: both new unit tests fail with the pre-fix page.py (64cec25) under HEAD's tests | pass | `rvf1-verifier/red-recheck.txt` |
| RV-1: REPORT.md prose and proof table describe the on-screen design (no '_cap', '121 passed', R3-1 'left open', 799358d or DOM.getBoxModel; 'half-cap' only as 'is gone'/historical ruling); every cited evidence file exists; spot-checked claims (295 passed, integration lines 52-55, headlessclosed regression rows) match the raw files; page.py has no half-cap code | pass | `rvf1-verifier/report-check.txt` |
| tests-untouched: fix wave (64cec25..HEAD) removes or changes 0 test lines; 0 test lines removed vs origin/main | pass | `rvf1-verifier/tests-diff.txt` |
| no new CDP method: no method token on added abx/abx lines in the fix wave; cdp.py, test_allowlist.py, TELLS.md unchanged vs origin/main | pass | `rvf1-verifier/no-new-cdp.txt` |

### r2-review2 — code-reviewer round 2

gate: `{"gate": "pass", "stage": "issue-3-review (burn-down loop 3, round 2 code review of the final rebased diff)", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore)"], "blocking": 0, "should_fix": 0, "nit": 5, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at HEAD 785a0ac: 295 passed | pass | `r2-review2/pytest.txt` |
| tests-untouched: 0 test lines removed or changed vs origin/main; vs tests commit 90aa81f the only removal is test_alertdialog_and_aria_modal_also_hoisted, ruled accepted by the round-4 verifier in DECISIONS.md ('Test-change rulings for #3') | pass | `r2-review2/tests-diff.txt` |
| no new CDP method: no method literal on added abx/abx lines; on_screen uses Tab.viewport (Page.getLayoutMetrics) and Tab.box (DOM.getContentQuads), both allowlisted; cdp.py, test_allowlist.py, TELLS.md untouched | pass | `r2-review2/no-new-cdp.txt` |
| issue proof (opened, not re-run by this reviewer): integration at the code of HEAD 'snapshot: open dialog listed first, survives --max 2000' PASS, line2 = dialog 'Sign up for offers', Close modal ref, truncated last line; drawermodal x2 and headless checks PASS | pass | `r2-review2/../rvf1-verifier/integration.txt` |
| integration run (opened): 71 PASS, the only 3 FAILs are lock-forced 'NOT EXERCISED: screen locked' focus checks | pass | `r2-review2/../rvf1-verifier/integration.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen locked during the rvf1 run: ../rvf1-verifier/screen-state-integration.txt (com.apple.loginwindow); integration.txt lines 4, 77, 80. The diff touches no launch or focus code. |
| main-vs-branch regression run (opened, not re-run): on every open-modal page the branch lists Close whenever main does; closed drawers (ariadrawer, hiddendrawer, headlessclosed) match main (no note, same page buttons). Main lists more page buttons only behind an open modal (dialog/headless/longmodal at --max 2000, drawermodal default), covered content; accepted cost V4-2 | pass | `r2-review2/../rvf1-verifier/regression.txt` |
