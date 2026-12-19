# #350 `abx tabs`: the agent's own tab chain, the current tab marked

Final state: the gatekeeper ran on the branch head 2213ed25 (code unchanged since 108be077, docs since 11327f3f).
Rounds: r1 coder, r1 verifier (one should-fix), rf1 docs fix wave, r2 verifier, r1 review. Every gate passes
(`gates.txt`). The PR squash-merges under the merge rule; the open nits go to follow-up #377.

## What changed

`abx tabs` is a new observe command (`abx/abx/cli.py`, +20 lines). It makes one `Target.getTargets` call and follows
`openerId` from the current tab up to the topmost tab still open. It prints one `- <url> · <title>` line per tab,
root first, each tab indented under the tab that opened it, and the current tab ends in `(current)`. A tab that a
tab on the chain opened without abx switching to it is listed under its opener; the tabs that tab opened are not.
A tab with no opener (one the user opened, another agent's window) is never listed. The command is not paced and
sends nothing to any page. No CDP method is added.

`skills/browser/SKILL.md` gets an `abx tabs` entry with an example and a pointer from `back`. `README.md` and
`DESIGN-abx.md` describe the command, and DESIGN's non-goal line now says switching tabs stays out (it would need
`Target.activateTarget` or `Page.bringToFront`, both on the never list). `DECISIONS.md` records the decision.
The rf1 fix wave corrected DESIGN, DECISIONS and INTENT: closing a tab in the middle of the chain does not cut it,
because Chrome then reports the closed tab's opener as the opener of the tabs it opened (V350-1,
`rf1-coder/repro-s4.txt`, confirmed in `r2-verifier/repro-branch.txt` S4, S4b, S4c).

## Proof

- Unit: five tests in `abx/tests/test_tabs.py` (tests commit 6bf2a45f) fail on main with `invalid choice: 'tabs'`
  (`r1-coder/red.txt`, `r1-verifier/red-on-main.txt`). The full suite passes, 846 tests, at the final head after
  `git merge origin/main` (`rebased-tests.txt`). Seven mutations of `cmd_tabs` each fail the tests
  (`r1-coder/mutation.txt`).
- Integration at 32344542 (same code as the head), lane A, screen locked: 223 PASS, 0 FAIL, 9 not exercised
  (`r2-verifier/it-branch/integration.txt`). After target=_blank clicks from `tabs.html` to `tabs2.html` to
  `tabs3.html`, `abx tabs` prints three lines with `tabs3.html` current; after one `back`, two lines with
  `tabs2.html` current. A tab opened through Chrome's `/json/new` is open during both listings and listed in
  neither. The probe on `tabs3.html` counts no input during `abx tabs`.
- Main vs branch: on the same reproduction only the `abx tabs` calls differ (exit 2 on main)
  (`r2-verifier/main-vs-branch-repro.txt`); main passes no integration check the branch fails
  (`r2-verifier/main-vs-branch-it.txt`).
- Tests untouched: the tests commit adds lines only, no later commit touches `abx/tests` or `stealth-check/t_abx.py`,
  and the branch has no merge commits (`tests-untouched.txt`). No ruling is needed.
- Earlier integration FAILs were tracked flakes the diff cannot explain: check 63 (#149, 0 of 3 repeats,
  `r1-coder/flakes.txt`) and check 113 (#209, 7 of 10 on branch and on main, `r1-verifier/flake113/`).

## Unproven or not exercised

- Done-when 3, the frontmost app stays the same during `abx tabs`, and the other focus checks: the screen was locked
  in every run (`r2-verifier/it-branch/screen-state.txt`: `com.apple.loginwindow`). The check's data shows the
  frontmost pid unchanged and never the test Chrome. The diff touches no launch or focus code.
- Sibling order follows `Target.getTargets`, not the order the tabs were opened (V350-2, deferred).

## Deferred

Follow-up #377 (https://github.com/danielphang/agent-browser/issues/377), all nits: V350-2 sibling order not stated
in SKILL.md; V350-3 a page title ending in `(current)` reads as the current tab; RV2-1 one 198-character line in
DESIGN-abx.md; RV350-1 a `KeyError` if the current tab closes mid-command (`r1-review/repro-closed-current.txt`);
RV350-2 README says "this task's tabs". RV350-3 (this report was stale) is fixed by this version.

## Decisions made without the user

- From the issue: the listing ships because `Target.getTargets` is already allowlisted; switching tabs stays out
  (DECISIONS.md, #350).
- Gatekeeper: the five open nits are deferred to #377 instead of another fix wave; none changes what `abx tabs`
  reports for a real chain (DECISIONS.md, #350).

## Gatekeeper checks

| check | result | evidence file |
|---|---|---|
| gate.py on every verdict.json: r1-coder pass, r1-verifier pass-with-fixes (fixed in rf1), rf1-coder pass, r2-verifier pass, r1-review pass | pass | `gates.txt` |
| full unit suite after `git merge origin/main` (already up to date, origin/main dd3b3f3b) at 2213ed25: 846 passed, exit 0 | pass | `rebased-tests.txt` |
| tests-untouched at 2213ed25: tests commit 6bf2a45f adds lines only (89/0, 66/0); no merge commits; branch log after it empty for the test paths | pass | `tests-untouched.txt` |

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks: check 225 (frontmost app unchanged during `abx tabs`), launch frontmost restore, focus steal, five new-tab focus restores, and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the code: tests commit 6bf2a45f on main's abx code: the 5 new tests in test_tabs.py fail with `invalid choice: 'tabs'` (main has no such command); 841 others pass | pass | `r1-coder/red.txt` |
| full unit suite at HEAD 108be077: 846 passed (includes test_allowlist.py unchanged, test_it_coverage.py now covering `tabs`, test_skill_act_list.py) | pass | `r1-coder/unit.txt` |
| issue proof, unit (Done-when 4): with fake page targets, `abx tabs` prints ok and the chain root first with the current tab marked at three depths (three deep, after back closed the third, the window alone); a tab a chain tab opened is listed under it, while a tab only a sibling opened, a tab with no opener and another agent's window and its child are not; with the site held and ABX_MAX_WAIT=0 it still answers, pacing.json is unchanged, and Chrome gets only Target.getTargets and the session attach. Seven mutations of cmd_tabs (no chain filter, no siblings, whole subtree, no marker, current first, paced, a page read) each fail the tests; the unmutated copy passes 9 of 9 | pass | `r1-coder/mutation.txt` |
| issue proof, integration (Done-when 1, 2, 3): t_abx.py checks 222-224 at HEAD 108be077: after target=_blank clicks tabs.html -> tabs2.html -> tabs3.html, `abx tabs` prints the three lines root first with tabs3.html (current); after one `back` it prints two with tabs2.html (current); a /json/new tab is open during both listings and in neither; the probe on tabs3.html counts [inputs, mousemoves, wheels, keys] [0, 0, 0, 0] before and after `abx tabs`. Same result in the validation run | pass | `r1-coder/integration.txt` |
| integration t_abx.py at HEAD 108be077, lane A: 222 PASS, 1 FAIL, 9 not exercised. The one FAIL is check 63 (#34 popup during wait, tracked in #149), load { 14.92 8.03 6.14 } at start: 0 of 3 repeats fail with its own commands, passed in the validation run (223 PASS, 0 FAIL), and the diff touches no wait or adoption code; a flake by the workflow's rule, commented on #340 | pass | `r1-coder/flakes.txt` |
| main-vs-branch regression run: per check name, main's last recorded run (8d914cf2, abx/abx and stealth-check equal to main dd3b3f3b) vs this branch's runs. Validation run: main passes nothing the branch does not. Final run: only check 63 (the flake above); the other differences are the 4 new #350 checks and 2 more new-tab focus-restore lines (not exercised, from check_tabs's clicks) | pass | `r1-coder/main-vs-branch.txt` |
| tests-untouched: `git diff 6bf2a45f -- abx/tests stealth-check/t_abx.py` is empty at HEAD 108be077; the tests commit removes or changes 0 lines; no merge commits | pass | `r1-coder/tests-untouched.txt` |
| allowlist: no CDP method added (cmd_tabs sends only Target.getTargets, already in ALLOW); abx/tests/test_allowlist.py has no diff against main and passes in the full suite | pass | `r1-coder/code-and-docs-diff.txt` |
| issue proof, docs (Done-when 5): SKILL.md has an `abx tabs` entry with an example and a pointer from `back`; README.md's observe row and DESIGN-abx.md's Commands list describe it; DESIGN-abx.md's non-goal line says switching tabs stays out; DECISIONS.md records the decision | pass | `r1-coder/code-and-docs-diff.txt` |
| focus checks: check 225 (frontmost app unchanged during `abx tabs`), launch frontmost restore, focus steal, five new-tab focus restores, and the #233 prerender check | not-exercised | screen locked: screen-state.txt and proto/screen-state.txt show com.apple.loginwindow; integration.txt lists 9 NOT-EXERCISED. Check 225's detail still shows the frontmost pid unchanged (633, loginwindow) and never the test Chrome during both `abx tabs` |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["issue proof, Done-when 3: the frontmost app does not change during `abx tabs` (check 225 and the verifier's before/after lsappinfo)"], "blocking": 0, "should_fix": 1, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at c5f32e66: 846 passed (test_allowlist.py, test_it_coverage.py, test_skill_act_list.py included) | pass | `r1-verifier/unit.txt` |
| tests red on main: the branch's test_tabs.py on origin/main dd3b3f3b code: the 5 new tests fail with invalid choice 'tabs', the 4 old ones pass | pass | `r1-verifier/red-on-main.txt` |
| tests-untouched: tests commit 6bf2a45f adds lines only (numstat 0 removed in every file); git diff 6bf2a45f HEAD -- abx/tests stealth-check/t_abx.py is empty; no merges; test_allowlist.py has no diff against main. No test line removed or changed, so no DECISIONS.md ruling is needed | pass | `r1-verifier/tests-untouched.txt` |
| integration t_abx.py at c5f32e66, lane A (9335/8771), screen locked, load { 6.61 5.77 5.09 }: 222 PASS, 1 FAIL, 9 not exercised. The one FAIL is check 113 (#164 V1), tracked as #209: repeated with its own commands it fails 7 of 10 on the branch and 7 of 10 on main (finding V350-4); the diff touches no type code | pass | `r1-verifier/it-branch/integration.txt` |
| issue proof, integration (Done-when 1, 2, 3 minus focus): checks 222-224 PASS: three lines root first with tabs3.html (current), two after one back with tabs2.html (current); the /json/new tab open during both listings and in neither; probe on tabs3.html [inputs, mousemoves, wheels, keys] [0,0,0,0] before and after | pass | `r1-verifier/it-branch/integration.txt` |
| issue proof, verifier's own end-to-end run (repro.py, throwaway Chrome 9340, web 8780): S1 the Done-when chain prints the same three then two lines, the /json/new tab and Chrome's chrome://newtab tab absent; S2 three tabs a list page opened are listed under it and `back` from the adopted one lands on the list, not a sibling; S3 another agent's window and its child tab are absent from v's listing and o lists only its own chain | pass | `r1-verifier/repro-branch.txt` |
| main-vs-branch, same reproduction: 28 abx calls each; every `abx tabs` exits 2 on main (invalid choice); of the other calls only #10 differs, where main's `back` prints the `new tab:` line that the branch's earlier `abx tabs` printed (same end state) | pass | `r1-verifier/main-vs-branch-repro.txt` |
| main-vs-branch, integration: per check against main's recorded run at 8d914cf2 (abx/abx and stealth-check equal to main): main passes nothing the branch does not except check 113, which fails at the same rate on main (flake113/repeats10-main.txt) | pass | `r1-verifier/main-vs-branch-it.txt` |
| issue proof, Done-when 3: the frontmost app does not change during `abx tabs` (check 225 and the verifier's before/after lsappinfo) | not-exercised | screen locked: it-branch/screen-state.txt and repro-screen-state.txt show com.apple.loginwindow; check 225 is NOT-EXERCISED and its detail shows the frontmost pid 633 before and during both `abx tabs`, never the test Chrome |

Findings:
- **V350-1** (should-fix) The docs say a closed tab in the middle of the chain cuts it: DESIGN says the chain ends 'below [the agent's window] when a tab in between was closed', DECISIONS (e) says 'the tabs above it are not listed, and back cannot reach them either'. In real Chrome this is false. Once an opener closes, Chrome reports the nearest open ancestor as openerId. With tabs2.html closed, `abx tabs` in tabs3.html lists tabs.html then tabs3.html, and `back` closes tabs3.html and lands in tabs.html. The code is right; a reader of DESIGN or DECISIONS would expect a behaviour that does not happen. — repro-branch.txt, section S4 (harness closes the middle tab; `abx tabs` prints `- .../tabs.html?tag=m · Tabs` / `  - .../tabs3.html · Tab three (current)`; `back` prints `url=.../tabs.html?tag=m`)

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "06-code-fix-wave", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["issue proof, Done-when 3: the frontmost app does not change during `abx tabs` (check 225) and the other focus checks"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 11327f3f (this wave's docs commit): 846 passed | pass | `rf1-coder/unit.txt` |
| integration t_abx.py at 11327f3f, lane A (CDP 9335, web 8771), screen locked, load { 3.90 3.85 4.16 } (loadavg.txt): 222 PASS, 1 FAIL, 9 not exercised. The one FAIL is check 113 (#164 V1), tracked as #209. It failed 1 of 3 repeats with its own commands at this head (flake113/repeats.txt). The r1 verifier measured it at 7 of 10 on main and 7 of 10 on the branch. abx/ and stealth-check/ are byte-identical to the r1 verifier's run (main-vs-branch.txt), so this docs-only wave cannot change it | pass | `rf1-coder/integration.txt` |
| issue proof, integration (Done-when 1, 2, 3 minus focus): checks 222-224 PASS. Three lines root first with tabs3.html (current), then two after one back; the /json/new tab is open during both listings and listed in neither; the probe on tabs3.html counts [0,0,0,0] before and after `abx tabs` | pass | `rf1-coder/integration.txt` |
| tests-untouched: git diff 6bf2a45f HEAD -- abx/tests stealth-check/t_abx.py is empty at 11327f3f; the tests commit removes 0 lines in every file; no merge commits on the branch | pass | `rf1-coder/tests-untouched.txt` |
| main-vs-branch, integration: per check against main's recorded run at 8d914cf2 (abx/abx and stealth-check equal to origin/main dd3b3f3b). Main passes nothing the branch does not except check 113, the #209 failure at the same rate on main | pass | `rf1-coder/main-vs-branch.txt` |
| issue proof, Done-when 3: the frontmost app does not change during `abx tabs` (check 225) and the other focus checks | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 9 NOT-EXERCISED, check 225 among them |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["issue proof, Done-when 3: the frontmost app does not change during `abx tabs` (integration check at line 191) and the other focus checks"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 32344542: 846 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| tests-untouched: the tests commit 6bf2a45f removes 0 lines (numstat 89/0, 66/0); git diff 6bf2a45f HEAD -- abx/tests stealth-check/t_abx.py is empty; no merge commits on the branch; the fix wave 11327f3f touches no test file. No removed or changed test line, so no DECISIONS.md ruling is needed | pass | `r2-verifier/tests-untouched.txt` |
| integration t_abx.py at 32344542, lane A (CDP 9335, web 8771), screen locked, load { 2.78 2.82 3.09 }: 223 PASS, 0 FAIL, 9 not exercised, exit 0 | pass | `r2-verifier/it-branch/integration.txt` |
| issue proof, integration (Done-when 1, 2, 3 minus focus): check 'tabs' lines 188-190 PASS: three lines root first with tabs3.html (current); two after one back with tabs2.html (current); the /json/new tab open during both listings and in neither; probe on tabs3.html [inputs, mousemoves, wheels, keys] [0,0,0,0] before and after | pass | `r2-verifier/it-branch/integration.txt` |
| issue proof, verifier's own end-to-end run (repro.py, throwaway Chrome 9342, web 8782, pages from stealth-check/www only): S1 the Done-when chain prints three lines then two after back, the /json/new tab never listed | pass | `r2-verifier/repro-branch.txt` |
| fix wave claim V350-1 (DESIGN-abx.md, DECISIONS.md (e)): closing a tab in between does not cut the chain. S4: one middle tab closed, Chrome reports C's openerId as A; `abx tabs` lists A then C (current); `back` closes C into A. S4b: two tabs in between closed one after the other, D's openerId becomes A after each step; `abx tabs` lists A then D; `back` lands in A. S4c: the chain's top closed, `abx tabs` lists B then C; `back` lands in B; the next `back` says 'no previous page in this tab' (exit 1), matching 'up to the topmost tab still open' | pass | `r2-verifier/repro-branch.txt` |
| main-vs-branch, same reproduction: origin/main dd3b3f3b vs branch 32344542, 39 calls and claim lines each; only the 9 `abx tabs` calls differ (exit 2 'invalid choice' on main); every other abx call and every Chrome openerId claim is the same | pass | `r2-verifier/main-vs-branch-repro.txt` |
| main-vs-branch, integration: the branch fails no check at this head, so main passes nothing the branch fails; abx/ and stealth-check/ are identical between the r1-verified code commit 108be077 and HEAD | pass | `r2-verifier/main-vs-branch-it.txt` |
| issue proof, Done-when 3: the frontmost app does not change during `abx tabs` (integration check at line 191) and the other focus checks | not-exercised | screen locked: it-branch/screen-state.txt and repro-screen-state.txt show com.apple.loginwindow; integration.txt lists 9 NOT-EXERCISED, each with 'screen locked'; the tabs check's data shows the frontmost pid 633 before and during both `abx tabs`, never the test Chrome 69780 |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD 4949bca8 (the PR head): 846 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched at HEAD 4949bca8: tests commit 6bf2a45f adds lines only (89/0 test_tabs.py, 66/0 t_abx.py); no merge commits on the branch; git log -p --first-parent --no-merges 6bf2a45f..HEAD -- abx/tests stealth-check/t_abx.py is empty | pass | `r1-review/tests-untouched.txt` |
