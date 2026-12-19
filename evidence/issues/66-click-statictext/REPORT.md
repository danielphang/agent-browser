# #66 — click a StaticText ref

Closes #66

## What changed

`abx snapshot` gives refs to text (`- StaticText "..." [eN]`), but `abx click eN` on one always failed with
`not clickable (covered by <parent>)`: `DOM.getNodeForLocation` never returns a text node, so COVER_JS's ancestor walk
never found the ref. Now:

- **COVER_JS** (`abx/abx/page.py`): for a text-node ref, a hit exactly on its parent (element or shadow root) counts
  as the target. Any other hit, such as an overlay inside the same parent, is still `covered by …`.
- **STYLE_JS**: measures a text node with a Range and reads visibility and opacity from its parent element, so
  hidden (opacity 0, too small, `visibility: hidden`) text is still refused as `hidden`.
- **`abx type`** still refuses a StaticText ref (`not clickable (not an element)`, as on main): `click_node(…,
  text=False)`. Without this, typing on paragraph text reported `ok` and sent the keys to BODY (review2 R2-B1).
- No new CDP method. `skills/browser/SKILL.md` (click works on StaticText lines) and `TELLS.md` D9 are updated.
- Tests: 5 added t_abx.py checks and a probe-page fixture (`stealth-check/www/index.html`). Only added lines vs main.

## Proof (local probe page, throwaway Chrome on 9335)

Final code (HEAD 8420030, unchanged since; only evidence has been added after it), from
`rvf1-verifier/integration.txt` lines 24-28:

- clicking the StaticText `I agree to terms` exits 0, sends a trusted mousedown on the label, and the checkbox becomes
  checked (the issue's Done-when);
- covered StaticText is refused `covered by div` and opacity-0 StaticText is refused `hidden`, with no click on
  either;
- text directly under a shadow root clicks (r1 verifier V1-1);
- `abx type` on a StaticText ref is refused with no click or keys (R2-B1).

The main-vs-branch runs (`r1-verifier/main-vs-branch.txt`, `rvf1-verifier/main-vs-branch.txt`) show no case where
main does better. Unit suite: 241 passed on the branch rebased onto origin/main a01f33e (`rebased-tests.txt`). That rebase brought in
#110 (spike scripts deleted, no abx code); only `DECISIONS.md` had conflicts, from both sides appending, and both
sides were kept.

## Unproven / not exercised

- **Focus/frontmost checks** (launch restore, no focus steal, restore after a new-tab click) were not exercised in any
  round. The screen was locked (`screen-state.txt`: com.apple.loginwindow), so t_abx.py reports them as lock-forced
  `NOT EXERCISED` FAILs. The diff does not touch launch or focus code.
- The gatekeeper did not re-run integration. The code tree is identical to the one rvf1-verifier ran
  (`git diff 8420030 HEAD -- abx skills stealth-check` was empty before the last rebase). The last rebase added only
  main's #110 deletions of unused spike scripts.

## Deferred

- **#124**: when the hit is a CSS pseudo-element, COVER_JS throws a raw `TypeError … toLowerCase` instead of `not
  clickable (covered by …)` (R2-S1 / R3-S2). This already happens on main for element refs, and the click is still
  refused.
- **#125**: text or an element covered by its own `::before`/`::after` overlay is clicked (r1 verifier edge case).
  Main clicks it too.
- **#126** (Follow-up to #66): reviewer nits R3-N1..N5 (cover docstring, build the Range only for text,
  `text`→`allow_text`, SKILL.md wrap, DECISIONS line for the fixture's aria-label).

## Decisions made without you

All are in `DECISIONS.md` under "Click StaticText refs (2026-12-04, #66)":

- r1 rebase: renumbering of the t_abx.py check indexes was ruled accepted (index only, no check changed).
- r2 rebase: the STYLE_JS conflict with #113's fail-closed line was resolved keeping both: text nodes are handled,
  and any other non-element is still refused.
- r3 rebase: kept both sides of a DECISIONS.md append conflict.
- Fix wave 1: `abx type` keeps refusing text refs, instead of checking `document.activeElement` after the click (the
  conservative option).
- Gatekeeper: merged before the loop cap with the two open should-fix findings handled outside a fix wave. R3-S1
  (stale PR head, no REPORT.md) was fixed by pushing the branch and replacing the PR body. R2-S1/R3-S2 is
  pre-existing and out of scope, so it is filed as #124.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-66-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests-first red run on the tests commit (production code = main): label-text click fails 'not clickable (covered by label)' (the issue's symptom); opacity-0 text refused for the wrong reason ('covered by span'); covered-text check passes on main too (guards against over-accepting). Other FAILs are lock-forced NOT EXERCISED only | pass | `r1-coder/red.txt` |
| issue proof: clicking StaticText 'I agree to terms' exits 0, trusted mousedown on the label (agreelbl, 23 moves, buttons 1), checkbox becomes checked | pass | `r1-coder/integration.txt` |
| guard kept for text: covered StaticText refused 'covered by div', opacity-0 StaticText refused 'hidden', no mousedown on either | pass | `r1-coder/integration.txt` |
| integration run stealth-check/t_abx.py on the fix: 52 PASS; the only 3 FAILs are 'NOT EXERCISED: screen locked' focus checks; probe: no untrusted input PASS (label's simulated click on the checkbox is trusted) | pass | `r1-coder/integration.txt` |
| focus/frontmost checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen-state.txt: frontmost was com.apple.loginwindow (screen locked) before every run |
| full unit suite (191 passed, includes CDP allowlist test; no new CDP method) | pass | `r1-coder/unit.txt` |
| tests untouched since the tests commit (empty diff) and the tests commit only adds lines vs origin/main | pass | `r1-coder/tests-diff.txt` |
| tests commit adds no removed lines to abx/tests or t_abx.py | pass | `r1-coder/tests-commit-removed-lines.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-66-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["issue proof re-run (integration t_abx.py) by the reviewer", "focus/frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on branch HEAD e944271 (191 passed, includes CDP allowlist test) | pass | `r1-review/unit.txt` |
| tests untouched since tests commit c5ddbd8; tests commit only adds lines vs origin/main | pass | `r1-review/tests-diff.txt` |
| main-vs-branch: coder's red run (main production code) vs green run (fix) differ only in the two intended checks flipping FAIL->PASS (label-text click; opacity-0 text refused as hidden); no other check changed. Re-read of the coder's raw runs, not a new integration run | pass | `r1-review/main-vs-branch-outcomes.txt` |
| issue proof re-run (integration t_abx.py) by the reviewer | not-exercised | reviewer role: the integration lane belongs to the verifier; the coder's integration.txt lines 25-27 were read and show PASS for label-text click (trusted mousedown on agreelbl, agree='checked'), covered text refused 'covered by div', opacity-0 text refused 'hidden' |
| focus/frontmost checks | not-exercised | r1-coder/screen-state.txt: frontmost com.apple.loginwindow (screen locked) during the coder's runs; the PR diff does not touch launch or focus code |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-66-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the branch rebased onto origin/main 0fecf9a (220 passed, includes the CDP allowlist test; the diff adds no CDP method) | pass | `r1-verifier/rebased-tests.txt` |
| integration stealth-check/t_abx.py on the rebased branch: 54 PASS; the only FAILs are the 3 lock-forced 'NOT EXERCISED: screen locked' focus checks | pass | `r1-verifier/integration-branch.txt` |
| issue proof (Done-when 1-3): StaticText 'I agree to terms' click exits 0 with a trusted mousedown on the label (agreelbl) and the checkbox checked; covered StaticText refused 'covered by div' with no mousedown; opacity-0 StaticText refused 'hidden' with no mousedown | pass | `r1-verifier/integration-branch.txt` |
| main-vs-branch, same reproduction (branch t_abx.py + probe page run against main 0fecf9a abx code): no check passes on main and fails on the branch; label-text click and opacity-0-hidden flip FAIL->PASS (main: 'not clickable (covered by label)', the issue's symptom) | pass | `r1-verifier/main-vs-branch.txt` |
| main-vs-branch, verifier edge page (v66-edge.html): wrapped multi-line text, a span acting as a link and a for= label's text now click (main refused all three 'covered by <parent>'); sibling-overlay and overflow-clipped text still refused; no case regresses | pass | `r1-verifier/edge/edge-branch.txt` |
| tests untouched since the tests commit; tests commit adds only lines vs origin/main (index renumbering from the rebase ruled in DECISIONS.md) | pass | `r1-verifier/tests-diff.txt` |
| focus/frontmost checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen-state.txt and screen-state-main-run.txt: frontmost com.apple.loginwindow (screen locked); the diff does not touch launch or focus code |

Findings:
- **V1-1** (should-fix) Text that is a direct child of a shadow root is still refused: DOM.getNodeForLocation's hit is the ShadowRoot itself, not the host, so the new `h === (this.parentElement || this.getRootNode().host)` branch never matches and abx answers 'not clickable (covered by #document-fragment)', the same as main. The shadow-host half of the new line is dead code with no test, and the r1 reviewer's summary that it 'accepts a hit ... or shadow host' is not supported by a run. — edge/edge-branch.txt: 'Shadow root text': exit=1 out=error: not clickable (covered by #document-fragment); edge/edge-main.txt same; page edge/v66-edge.html (#host shadow root appended 'Shadow root text')

### rf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-66-fix-wave", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite with the fix (220 passed; includes the CDP allowlist test, no CDP method added) | pass | `rf1-coder/unit.txt` |
| integration t_abx.py with the fix: 55 PASS; the new shadow-root text check passes (exit 0, trusted mousedown on shadowtext); the three existing #66 checks still pass; only FAILs are the 3 lock-forced 'NOT EXERCISED: screen locked' focus checks | pass | `rf1-coder/integration.txt` |
| tests untouched since the rf1 tests commit d4d54c6; that commit adds only lines (0 removed) | pass | `rf1-coder/tests-diff.txt` |
| focus/frontmost checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen-state.txt and screen-state-red.txt: frontmost com.apple.loginwindow (screen locked); the fix does not touch launch or focus code |

### r2-verifier — verifier round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-66-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the branch rebased onto origin/main 209e643 (225 passed, includes the CDP allowlist test; no CDP method added) | pass | `r2-verifier/rebased-tests.txt` |
| integration stealth-check/t_abx.py on the rebased branch 45e4eb7: 55 PASS; the only FAILs are the 3 lock-forced 'NOT EXERCISED: screen locked' focus checks | pass | `r2-verifier/integration-branch.txt` |
| issue proof (Done-when 1-3) plus V1-1: label StaticText click exit 0, trusted click on agreelbl, agree='checked'; covered StaticText refused 'covered by div', no click; opacity-0 StaticText refused 'hidden', no click; text directly under a shadow root clicked (exit 0, trusted click on shadowtext) | pass | `r2-verifier/integration-branch.txt` |
| V1-1 fix, verifier edge page on the rebased branch: shadow-root text clicked; shadow-root text under an overlay in the same shadow root refused 'covered by i'; opacity-0 host refused 'hidden'; shadow text under a light-DOM overlay refused 'covered by div'; slotted and nested-shadow text clicked | pass | `r2-verifier/edge/edge-branch.txt` |
| main-vs-branch, same t_abx.py + probe page (branch stealth-check/) against main 209e643 abx code: no check passes on main and fails on the branch; the 4 #66 checks flip FAIL->PASS (main refuses every StaticText ref 'not an element') | pass | `r2-verifier/main-vs-branch.txt` |
| main-vs-branch, verifier edge page: main refuses all 6 shadow cases 'not an element'; the branch clicks only the 3 uncovered visible ones and refuses the 3 covered/hidden ones | pass | `r2-verifier/edge/edge-main.txt` |
| tests untouched since the rf1 tests commit (rebased 4d40d7e); tests vs main are additions only (t_abx.py 25/0, index.html 15/0) | pass | `r2-verifier/tests-diff.txt` |
| focus/frontmost checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen-state.txt and screen-state-main-run.txt: frontmost com.apple.loginwindow (screen locked); the diff does not touch launch or focus code |

Findings:
- **R2V-1** (should-fix) After the rebase onto #113, the shipped skill contradicts itself: line 119 (this PR) says `abx click` works on a StaticText line, while line 122 (from #113) says '`(not an element)` means the ref is a `StaticText`: click the link or button that contains that text instead'. With #66 a StaticText ref no longer yields 'not an element' (edge/edge-branch.txt), so line 122 is stale and steers agents away from a working click. — rebase.txt; skills/browser/SKILL.md lines 119 and 122 on HEAD 45e4eb7; edge/edge-branch.txt vs edge/edge-main.txt

### rf2-coder — coder round 3

gate: `{"gate": "pass", "stage": "issue-66-fix", "round": 3, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the branch rebased onto origin/main ecb0f2d (#115) with the fix: 234 passed | pass | `rf2-coder/rebased-tests.txt` |
| integration stealth-check/t_abx.py on rebased HEAD: 55 PASS incl. the 4 #66 checks; only FAILs are the 3 lock-forced 'NOT EXERCISED: screen locked' focus checks | pass | `rf2-coder/integration-branch.txt` |
| tests untouched since rf1 tests commit (7d59819 after rebase); vs origin/main additions only (t_abx.py 25/0, index.html 15/0) | pass | `rf2-coder/tests-diff.txt` |
| focus/frontmost checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); this fix is a one-line docs deletion and the diff does not touch launch or focus code |

### r3-verifier — verifier round 3

gate: `{"gate": "pass", "stage": "issue-66-verify", "round": 3, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the branch rebased onto origin/main f9f4d38 (241 passed, includes the CDP allowlist test; no CDP method added) | pass | `r3-verifier/rebased-tests.txt` |
| integration stealth-check/t_abx.py on rebased HEAD 63918c8: 55 PASS; the only FAILs are the 3 lock-forced 'NOT EXERCISED: screen locked' focus checks | pass | `r3-verifier/integration-branch.txt` |
| issue proof (Done-when 1-3) plus V1-1: label StaticText click exit 0, trusted click on agreelbl, agree='checked'; covered StaticText refused 'covered by div', no click; opacity-0 StaticText refused 'hidden', no click; text directly under a shadow root clicked (exit 0, click on shadowtext) | pass | `r3-verifier/integration-branch.txt` |
| main-vs-branch, same t_abx.py + probe page (branch stealth-check/) against main f9f4d38 abx code: 58 vs 58 gated checks, no check passes on main and fails on the branch; the 4 #66 checks flip FAIL->PASS (main refuses every StaticText ref 'not an element') | pass | `r3-verifier/main-vs-branch.txt` |
| R2V-1 re-check: the stale SKILL.md line is gone; no doc says '(not an element)' means StaticText; fix-wave diff is a one-line deletion only | pass | `r3-verifier/R2V-1-check.txt` |
| tests untouched since the rf1 tests commit (55671fd after rebase); tests vs main are additions only (t_abx.py 25/0, index.html 15/0) | pass | `r3-verifier/tests-diff.txt` |
| focus/frontmost checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen-state.txt and screen-state-main-run.txt: frontmost com.apple.loginwindow (screen locked); the diff does not touch launch or focus code |

### review2 — code-reviewer round 2

gate: `{"gate": "fail", "stage": "issue-66-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["focus/frontmost checks"], "blocking": 1, "should_fix": 1, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on branch HEAD b7ac94f, already rebased on origin/main f9f4d38 (241 passed, includes CDP allowlist test; no CDP method added) | pass | `review2/unit.txt` |
| tests untouched since the last tests commit 55671fd; tests vs main are additions only (t_abx.py 25/0, index.html 15/0) | pass | `review2/tests-diff.txt` |
| issue proof (Done-when): label StaticText click exit 0 + checkbox checked, covered/opacity-0 StaticText refused, shadow-root text clicked. Reviewer re-read the r3 verifier's raw run on 63918c8 (= HEAD minus one evidence-only commit) lines 24-27, not a new t_abx.py run | pass | `review2/../r3-verifier/integration-branch.txt` |
| main-vs-branch regression run on t_abx.py (r3 verifier, same code): no check passes on main and fails on the branch. Note: the reviewer's own repro below finds a main-better case t_abx.py does not cover (R2-B1) | pass | `review2/../r3-verifier/main-vs-branch.txt` |
| focus/frontmost checks | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) at 17:00 PST; the diff does not touch launch or focus code |

Findings:
- **R2-B1** (blocking) Severity (a)+(b): `abx type <StaticText ref> "hi"` on plain paragraph text now exits 0 'ok' while the keys go to BODY (nothing typed); main f9f4d38 refuses the same command with 'error: not clickable (not an element)'. The PR widened STYLE_JS for clicks, but cmd_type reuses click_ref, so type inherits it. (Typing into a non-field element ref such as a button already reports ok on main - edge-main.txt case 2 - that general gap is pre-existing and out of scope; the StaticText case is new in this PR.) — review2/edge/edge-branch.txt line 2 ('type StaticText "Plain paragraph text": exit=0 out=ok | page saw: click(para) key(BODY) key(BODY)') vs review2/edge/edge-main.txt line 2 ('exit=1 out=error: not clickable (not an element)'); full transcripts in edge/branch/transcript.txt, edge/main/transcript.txt; repro edge/repro_type.py on edge/rv66-type.html
- **R2-S1** (should-fix) When the hit-test returns a CSS pseudo-element (e.g. the text's parent has an ::after overlay), the resolved object has no nodeName, so COVER_JS throws and the user sees 'error: CDPError: TypeError: Cannot read properties of undefined (reading 'toLowerCase')' instead of 'not clickable (covered by …)'. Fails closed (exit 1, no click), so no honeypot is clicked. Pre-existing for element refs on main (a button covered by its own ::after is wrongly refused with the same TypeError), so this is out of scope for #66; proposed as a new issue. — review2/edge/edge-branch.txt line 4 (StaticText 'Pseudo covered text' -> CDPError TypeError); review2/edge/edge-main-pseudo-button.txt (main: button 'Pseudo covered button' -> same TypeError). Page/script were extended with the pbtn case after the branch/main runs; the earlier cases are unchanged.

### rvf1-coder — coder round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-66-review-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on HEAD d8f5bae rebased onto origin/main 2ce2794: 241 passed | pass | `rvf1-coder/rebased-tests.txt` |
| integration t_abx.py with the fix: 56 PASS incl. new 'StaticText: type on a text ref is refused' and the 4 earlier #66 checks; only FAILs are the 3 lock-forced NOT EXERCISED focus checks | pass | `rvf1-coder/integration.txt` |
| new check is red before the fix (type on label text: exit 0 ok, label clicked, keys to the checkbox) | pass | `rvf1-coder/integration-red.txt` |
| tests untouched since this wave's tests commit 0bb2906; vs origin/main no removed test lines | pass | `rvf1-coder/tests-diff.txt` |
| main-vs-branch on the reviewer's repro: type on StaticText now 'error: not clickable (not an element)', page saw nothing (same as main edge-main.txt line 2); button type unchanged | pass | `rvf1-coder/repro-type.txt` |
| focus/frontmost checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); the diff does not touch launch or focus code |

Findings:
- **R2-S1** (should-fix) Pre-existing on main, out of scope for #66: when the hit-test returns a CSS pseudo-element, h.nodeName is undefined and abx prints 'error: CDPError: TypeError ... toLowerCase'. Fails closed (no click), but a button covered by its own ::after is wrongly refused. Not fixed here; proposed as a new issue (dedup search 'pseudo' found none). — repro-type.txt line 4 (still reproduces on this branch); ../review2/edge/edge-main-pseudo-button.txt (main)

### rvf1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-66-review-fix-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on HEAD 8420030 (rebased on origin/main 2ce2794, current): 241 passed | pass | `rvf1-verifier/rebased-tests.txt` |
| integration t_abx.py: 56 PASS incl. 'StaticText: type on a text ref is refused' and the 4 earlier #66 StaticText click checks; the only FAILs are the 3 lock-forced NOT EXERCISED focus checks | pass | `rvf1-verifier/integration.txt` |
| R2-B1 / main-vs-branch on the reviewer's repro: type on StaticText paragraph -> exit 1 'not clickable (not an element)', page saw nothing, identical to main 2ce2794; type on button unchanged (ok, keys to btn) on both | pass | `rvf1-verifier/main-vs-branch.txt` |
| tests untouched since wave tests commit 0bb2906 (empty diff); no removed test lines vs origin/main; wave tests commit adds lines only | pass | `rvf1-verifier/tests-diff.txt` |
| issue #66 proof: clicking a label's StaticText toggles its checkbox | pass | `rvf1-verifier/integration.txt` |
| focus/frontmost checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); fix wave does not touch launch or focus code |

Findings:
- **R2-S1** (should-fix) Not fixed in this wave (pre-existing on main, out of scope for #66, proposed as a new issue). Still reproduces: click on a StaticText ref covered by its parent's ::after gives 'error: CDPError: TypeError: Cannot read properties of undefined (reading toLowerCase)'. Fails closed (no click; page saw nothing). Main refuses the same ref with 'not an element'; on main a button covered by its own ::after hits the same TypeError. — repro-branch.txt line 4 vs repro-main.txt line 4; ../review2/edge/edge-main-pseudo-button.txt

### r2-review — code-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-66-code-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration t_abx.py re-run by this reviewer"], "blocking": 0, "should_fix": 2, "nit": 5, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on HEAD 8c018b6, which is already on origin/main 2ce2794 (0 commits behind; no rebase needed): 241 passed | pass | `r2-review/unit.txt` |
| tests-untouched diff: vs main only added lines (t_abx.py 31/0, index.html 15/0, abx/tests 0); empty since the last tests commit 0bb2906 | pass | `r2-review/tests-diff.txt` |
| issue #66 proof (read, not re-run; integration.txt lines 24-28): label StaticText click exits 0 and checks the checkbox; covered/opacity-0 StaticText refused with no click; shadow-root text clicks; type on StaticText refused, no keys | pass | `r2-review/../rvf1-verifier/integration.txt` |
| integration t_abx.py re-run by this reviewer | not-exercised | reviewer role; the rvf1 verifier ran it on the same code tree (HEAD 8420030 code == 8c018b6 code, only evidence added since) and this agent is not the lane that owns ports 9335 |

Findings:
- **R3-S1** (should-fix) PR 89 on GitHub was 19 commits behind the reviewed branch and based on old main: it lacked the R2-B1 fix (abx type on a StaticText ref reports ok while keys go to BODY), the R2V-1 SKILL.md fix and three rebases. Squash-merging the PR as it stood would ship review2's blocking bug. PR body is also stale (r1 numbers: 191 unit, 52 PASS) and REPORT.md does not exist (merge rule 4). — pr-state.txt
- **R3-S2** (should-fix) Carried from review2 R2-S1, still open and not yet filed: when the hit-test returns a CSS pseudo-element (text whose parent has an ::after overlay) the resolved object has no nodeName, COVER_JS throws and the user sees 'error: CDPError: TypeError: ... toLowerCase'. Fails closed (no click). Pre-existing on main for elements; this PR makes StaticText refs reach it. — ../rvf1-verifier/repro-branch.txt line 4 vs ../rvf1-verifier/repro-main.txt line 4; ../review2/edge/edge-main-pseudo-button.txt
