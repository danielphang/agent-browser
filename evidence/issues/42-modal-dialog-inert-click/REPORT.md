# REPORT — #42: `abx click` reported ok behind a native showModal() dialog

Closes #42

## What changed
- `abx/abx/page.py`: one more isolated-world function (`BLOCKED_JS`, run via the already-allowlisted
  `Runtime.callFunctionOn`) runs before any pointer input in `Tab.click_node` (used by `click` and `type`). It refuses
  an element inside an `inert` subtree (`not clickable (inert)`) or outside an open `:modal` element that is not itself
  blocked by a higher modal (`not clickable (covered by dialog "<name>")`). A modal counts only when
  `elementFromPoint` at its centre lands inside it, so with stacked modals the topmost one stays usable and the lower
  one is refused with the top dialog's name.
- Tests: `abx/tests/test_click_guard.py` (+2 cases), `stealth-check/t_abx.py` checks [58..62] with local pages
  `stealth-check/www/showmodal.html` and `stackedmodal.html`.
- Docs: `skills/browser/SKILL.md`, `DESIGN-abx.md`, `DECISIONS.md` (#42 entry).
- No new CDP method and no new tell (allowlist test green in `rebased-tests.txt`).

## Proof
- Done-when on local pages (`r2-verifier/summary.txt` cases 1-3; `r2-verifier/integration.txt` [58..60] PASS):
  the link behind a `showModal()` dialog is refused `covered by dialog "Cookie choices"` and the URL is unchanged;
  the dialog's own button still clicks (`#inside`); an inert link is refused `inert`.
- Baseline note (r1 V2): on the current base cb442d8 (after #66), main no longer reports `ok` for case 1; it fails
  closed with the raw `CDPError: TypeError … toLowerCase` of #124. The branch turns that into a reason the agent can
  act on. On old main 1ec5375 the click was reported `ok` (`r1-coder/red-integration.txt`).
- Round-1 blocking regression V1 (topmost of two sibling modals refused on the branch, clicked on main) is fixed:
  `r2-verifier/summary.txt` cases 4, 12 (`#b` on both), lower modal refused with the top dialog's name (5, 7, 13),
  lower modal usable again after the top closes (14); `t_abx.py` [61], [62] PASS.
- Main-vs-branch regression, same 16-case driver: branch equal to or better than main on every case, main better on
  none (`r2-verifier/repro-main.txt`, `r2-verifier/repro-branch.txt`, `r2-verifier/summary.txt`).
- Unit suite on the final rebased branch (HEAD on origin/main cb442d8; rebase was a no-op,
  `gatekeeper-rebase.txt`): 244 passed (`rebased-tests.txt`).
- Tests diff: no test line removed or changed vs main or since the tests commit fcf57c5 (`r2-verifier/test-diff.txt`,
  `review2/test-diff.txt`). The round-1 rebase renumbering of the #42 check indices is ruled in `DECISIONS.md`.
- Gates for every verdict: `gates.txt` (r1-verifier fail, fixed in rf1-coder; every later verdict pass).

## Unproven / not-exercised
- The 3 focus/frontmost integration checks were not exercised in any round: the screen was locked
  (`r2-verifier/screen-state.txt`: `com.apple.loginwindow`), `t_abx.py` printed `NOT EXERCISED` for them. The diff
  does not touch launch or focus code (`chrome.py`, `cli.py` untouched).
- Modals inside shadow roots are not seen by `BLOCKED_JS`; a click behind one currently fails closed via the #124
  TypeError, as on main (`r2-verifier/summary.txt` case 8). Left to #124.
- No acceptance run on a real site (no real site in scope).

## Deferred
- #127 — Follow-up to #42: RV2-1 (aria-labelledby name lookup), RV2-2 (fullscreen `:modal` docs), RV2-3/V4
  (`live()` single-point edge docs), RV2-4 (optional merge of `BLOCKED_JS` into `STYLE_JS`). All nits.

## Decisions made without you
- Stacked modals: only modals not blocked by a higher modal count (centre `elementFromPoint` test) instead of the
  first version's "inside every modal" rule, which broke the topmost dialog (`DECISIONS.md` #42 entry).
- Rebase renumbering of the #42 `ALL_CHECKS` indices to [58..60] ruled acceptable by the r1 verifier (`DECISIONS.md`).
- Merged before the loop cap with four nits open and the focus checks not exercised; nits deferred to #127
  (`DECISIONS.md`).

## Tables

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-42-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red unit run on the tests commit: 2 new test_click_guard cases fail (DID NOT RAISE NotClickable), 192 pass | pass | `r1-coder/red.txt` |
| red integration on the tests commit (main's code): click behind showModal() dialog returns ok (exit 0) with the dialog open; inert link refused only as 'covered by body' | pass | `r1-coder/red-integration.txt` |
| unit suite green on the branch (194 passed, incl. CDP allowlist tests) | pass | `r1-coder/unit.txt` |
| integration t_abx.py on the branch: the three #42 checks pass (refused behind dialog with name, URL unchanged; inside button still clicked; inert refused); every other gating check passes | pass | `r1-coder/integration.txt` |
| integration focus/frontmost checks | not-exercised | screen locked (frontmost com.apple.loginwindow, screen-state.txt); t_abx.py printed 'FAIL ... NOT EXERCISED: screen locked' for the 3 focus/frontmost checks only, causing exit 1 (integration.txt) |
| tests untouched since the tests commit (git diff <tests-commit> -- abx/tests stealth-check/t_abx.py is empty) | pass | `r1-coder/test-diff.txt` |
| issue proof: abx click behind a native showModal() dialog no longer reports ok; it refuses with 'covered by dialog "Cookie choices"' and nothing is clicked | pass | `r1-coder/integration.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-42-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run by the reviewer", "focus/frontmost integration checks"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch, rerun by the reviewer (194 passed) | pass | `r1-review/unit.txt` |
| tests untouched since tests commit dcdc1a5 (abx/tests, stealth-check/t_abx.py): empty diff | pass | `r1-review/test-diff.txt` |
| issue's proof (coder's raw run, spot-checked): behind-dialog click refused with 'covered by dialog "Cookie choices"', URL unchanged; inside button clicked; inert link refused as 'inert' | pass | `r1-review/coder-evidence-spotcheck.txt` |
| main-vs-branch (coder's red-integration vs integration, spot-checked): only the two #42 checks change FAIL->PASS; every other check name/result identical; branch FAILs are only the 3 lock-forced NOT EXERCISED focus lines | pass | `r1-review/coder-evidence-spotcheck.txt` |
| integration run by the reviewer | not-exercised | reviewer role does not run t_abx.py (lane A only, fixed ports); coder's run read instead |
| focus/frontmost integration checks | not-exercised | screen locked during coder's run (r1-coder/screen-state.txt: com.apple.loginwindow); t_abx.py printed NOT EXERCISED for them |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-42-verify", "round": 1, "role": "verifier", "failed_checks": ["main-vs-branch regression run of the same 11-case reproduction: case 4 (button in the topmost of two sibling showModal() dialogs) is clicked on main (#b) and refused on the branch"], "not_exercised": ["focus/frontmost integration checks"], "blocking": 1, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch rebased onto origin/main cb442d8 (244 passed) | pass | `r1-verifier/unit.txt` |
| integration t_abx.py on the rebased branch: 59 PASS; the only 3 FAILs are lock-forced NOT EXERCISED focus lines | pass | `r1-verifier/integration.txt` |
| focus/frontmost integration checks | not-exercised | screen locked: screen-state.txt (com.apple.loginwindow); integration.txt prints NOT EXERCISED for the 3 focus/frontmost checks |
| tests untouched since tests commit fcf57c5 (empty diff); tests commit adds lines only vs main; rebase renumbering ruled in DECISIONS.md | pass | `r1-verifier/test-diff.txt` |
| issue's Done-when proof: link behind showModal() dialog refused 'covered by dialog "Cookie choices"', URL unchanged; inside button clicked (#inside); inert link refused 'inert' (t_abx.py [58..60] and repro case 1-3) | pass | `r1-verifier/repro-branch.txt` |
| main-vs-branch regression run of the same 11-case reproduction: case 4 (button in the topmost of two sibling showModal() dialogs) is clicked on main (#b) and refused on the branch | fail | `r1-verifier/repro-main.txt` |

Findings:
- **V1** (blocking) With two sibling modal dialogs open (dialog A opens a separate <dialog> B with showModal(), a common settings->confirm pattern), the branch refuses every element in the TOPMOST dialog B, because the element is not inside A. The snapshot lists only B's button, so the agent has no way to proceed: `abx click e42` -> exit 1 'not clickable (covered by dialog "Settings")', URL unchanged. Main clicks it (exit 0, URL #b). Main does better than the branch on the same reproduction. DECISIONS.md's rationale ('an element in a lower, sibling modal is refused rather than clicked into nothing') is also already true on main via hit-testing (case 5 and 7: main 'covered by dialog'), so the all-modals rule buys nothing and breaks the top dialog. — repro-main.txt lines 90-97 (case 4: exit 0, url ...sibling.html#b) vs repro-branch.txt lines 84-90 (case 4: exit 1 'not clickable (covered by dialog "Settings")', url unchanged); page pages/sibling.html; driver repro.py
- **V2** (should-fix) The coder's red run (old main 1ec5375) showed `ok` for the behind-dialog click; on current main cb442d8 (after #66/#108 fail-closed) the same click is no longer reported ok but fails with 'error: CDPError: TypeError: Cannot read properties of undefined (reading 'toLowerCase')' (the ::backdrop pseudo-element hit, #124). The branch's improvement on the rebased base is a correct message instead of a raw TypeError, not ok->refused. REPORT.md/DECISIONS should state the current baseline; it also shows #124's fix is the natural home for the modal case (see V1 fix 1). — repro-main.txt case 1 (=== main: 1 ...): 'error: CDPError: TypeError: ... toLowerCase'; repro-branch.txt case 1: 'error: not clickable (covered by dialog "Cookie choices")'

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-42-coder-fix", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost integration checks"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch (rebased on origin/main cb442d8) with the fix: 244 passed | pass | `rf1-coder/unit.txt` |
| integration t_abx.py with the fix: 61 PASS incl. all five #42 checks ([58..62], two new stacked-modal checks); the only 3 FAILs are lock-forced NOT EXERCISED focus lines. Run before a comment-only edit in page.py (BLOCKED_JS string unchanged) | pass | `rf1-coder/integration.txt` |
| focus/frontmost integration checks | not-exercised | screen locked: screen-state.txt (com.apple.loginwindow); integration.txt prints NOT EXERCISED for the 3 focus/frontmost checks |
| tests diff since tests commit fcf57c5: added lines only (two ALL_CHECKS names, one stacked-modal block), 0 removed/changed | pass | `rf1-coder/test-diff.txt` |
| issue proof: link behind a showModal() dialog refused 'covered by dialog "Cookie choices"', URL unchanged; inside button clicked; inert link refused 'inert' | pass | `rf1-coder/integration.txt` |
| main-vs-branch regression run, verifier's 11-case driver: branch equal to or better than main on every case (case 4 topmost sibling modal now clicked, #b, as on main) | pass | `rf1-coder/repro-after-branch.txt` |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-42-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost integration checks"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| branch on origin/main cb442d8 (rebase no-op: origin/main already an ancestor of HEAD 9c5a18b) | pass | `r2-verifier/rebase.txt` |
| unit suite on HEAD 9c5a18b, rerun by the verifier (244 passed) | pass | `r2-verifier/unit.txt` |
| integration t_abx.py on HEAD 9c5a18b (final code, incl. the comment-only page.py edit the coder ran before): 61 PASS incl. all five #42 checks [58..62]; the only 3 FAILs are lock-forced NOT EXERCISED focus lines | pass | `r2-verifier/integration.txt` |
| focus/frontmost integration checks | not-exercised | screen locked: screen-state.txt (com.apple.loginwindow, before both browser runs); integration.txt lines 4, 67, 69 print NOT EXERCISED |
| tests diff since tests commit fcf57c5: 0 removed/changed lines; fix wave adds 16 lines to t_abx.py only (no ruling needed) | pass | `r2-verifier/test-diff.txt` |
| issue Done-when proof on local pages: link behind showModal() dialog refused 'covered by dialog "Cookie choices"', URL unchanged; inside button clicked (#inside); inert link refused 'inert' (repro cases 1-3; t_abx.py [58..60]) | pass | `r2-verifier/summary.txt` |
| V1 re-check: topmost of two stacked modals clicked on branch as on main (cases 4, 12: #b); lower/outer modal refused with the top dialog's name (cases 5, 7, 13); lower modal usable again after top closed (case 14: #a); t_abx.py [61],[62] PASS | pass | `r2-verifier/summary.txt` |
| main-vs-branch regression run, same 16-case driver (r1's 11 cases + stackedmodal, close-top, shadow-host-at-centre): branch equal to or better than main on every case; main better on none | pass | `r2-verifier/repro-branch.txt` |

### review2 — code-reviewer round 2

gate: `{"gate": "pass", "stage": "issue-42-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run by the reviewer", "focus/frontmost integration checks"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| branch rebased on origin/main cb442d8 (rebase no-op: up to date) | pass | `review2/rebase.txt` |
| unit suite on HEAD 58ab9d0, rerun by the reviewer (244 passed) | pass | `review2/unit.txt` |
| tests diff since tests commit fcf57c5: 0 removed/changed lines (fix wave added 16 lines to t_abx.py only); tests commit adds lines only vs main | pass | `review2/test-diff.txt` |
| issue's Done-when proof (verifier's raw run, spot-checked): t_abx.py [58..62] PASS on 9c5a18b; behind-dialog link refused 'covered by dialog "Cookie choices"', URL unchanged; inside button clicked (#inside); inert link refused 'inert'; stacked modals top usable/lower refused. No non-evidence change between 9c5a18b and reviewed HEAD 58ab9d0 | pass | `review2/verifier-evidence-spotcheck.txt` |
| main-vs-branch regression (verifier's 16-case driver, spot-checked): branch equal or better on every case; main better on none | pass | `review2/verifier-evidence-spotcheck.txt` |
| integration run by the reviewer | not-exercised | reviewer role does not run t_abx.py (lane A only, fixed ports); verifier's r2 run read and spot-checked instead |
| focus/frontmost integration checks | not-exercised | screen locked during the verifier's run (r2-verifier/screen-state.txt: com.apple.loginwindow); t_abx.py printed NOT EXERCISED; diff does not touch launch or focus code |
