# #146 A tab that closes continues in its opener

Closes #146 (PR #232). Gatekeeper, burn-down loop 5, at `50698859` (code unchanged since `4abde45`; `origin/main`
`c83809f` is the merge-base). Outcome: **squash-merged**. The merge rule holds and the loop cap is not reached; the
three open review findings are nits.

## What changed

- `Tab.send` (`abx/abx/page.py`) raises `TabClosed` when Chrome answers -32001 ("Session with given id not found.") on
  the page's own session. `CDPError` (`cdp.py`) keeps the error code. An iframe session going away stays a `CDPError`.
- A tab closed while the act settles (a picker's `window.close()`): the act prints `closed tab: <url>` and ends `ok`
  in the opener with the opener's `url=` (`cli.py` `settle`, `to_opener`).
- A tab closed while the action was still being sent (`type` mid-text): the same switch to the opener, then exit 1
  `error: the tab closed before <command> finished: …`. abx cannot tell how much reached the page (rf1, V146-1).
- A tab closed during a read command (`wait`, `snapshot`): `error: this tab closed; the next command continues in the
  tab that opened it …`, not the raw `TabClosed` exception (rf1, V146-2). SKILL.md says that after an act the action
  may have happened (R2-2).
- After a close, `act` checks the HTTP status only when it ends in its own tab or a tab it opened. An opener that
  existed before the act no longer has its old status reported as the act's own (R2-1, c2).
- Agent state keeps `opener` and `url`. `attach` continues in the opener when the tab is gone by the next command; a
  new window opens only when no opener is left; a chain closes back one tab at a time.
- `back`'s exit-3 message names a slow close as well as "Leave site?"; `back` reads history after the pacer's wait
  (R106-1). R106-2 ruled (scaffolding kept, DECISIONS.md).
- `origin/main` `c83809f` merged in (`b1ef044`); each conflict resolution keeps both sides (DECISIONS.md "#146 c2
  coder").
- Docs: `skills/browser/SKILL.md`, `DESIGN-abx.md`, `TELLS.md` B11 (a), `DECISIONS.md`. No new CDP method: the added
  calls are `Target.getTargets`, `Page.getNavigationHistory` and `Page.navigateToHistoryEntry`, all on main's allowlist
  (`r3-review/cdp-methods.txt`).

## Proof

- **Done-when, integration** (`r4-verifier/integration-1.txt` lines 197-198, at `4abde45`, code identical to the
  head): the closing click returns in 0.9 s with `closed tab:` and the opener's `url=`; the next snapshot is the opener
  with the picked seat and the typed notes; pages 5 -> 4. A close 6 s after the click: the next command continues in
  the opener, no page added. Whole run: 230 PASS, 0 FAIL, 11 not exercised (all screen lock).
- **Done-when, end to end** (`r4-verifier/repro-branch.txt`): closing click exit 0 in 0.88/0.99/0.94 s with
  `closed tab:`, next snapshot the opener with `picked: 12A`; opener gone too -> error, then a new window as before.
- **Done-when, unit**: `test_tabs.py` opener / opener gone (new window) / chain; `test_tab_closes.py` fake Chrome
  sending -32001. Full suite after `git merge origin/main` (already up to date): 903 passed (`rebased-tests.txt`).
- **R2-1 fixed on a real Chrome** (`r4-verifier/main-vs-branch.txt` R.0-R.2): opener served with HTTP 404; before the
  fix (`e751399`) the closing click printed `HTTP 404 (from Chrome's cache; nothing was sent)` and logged 404 (3/3);
  at the head it prints no HTTP line and logs null (3/3), as main does. Case A: a click that opens a 404 picker still
  prints `HTTP 404` on all builds.
- **Main vs branch** (`r4-verifier/main-vs-branch.txt`, main `c83809f`, branch `4abde45`): on main the closing click
  takes 26.1 s, ends `settle: timeout` and the next snapshot is `about:blank`. The branch is better on S1-S8 and
  R.0-R.2, equal on S9 and A. No case where main does better.
- **Tests untouched** (`r4-verifier/tests-diff.txt`, re-run here): the branch's own commits since the tests commit
  `3d15ce5` remove one test line (`3fc62ab`, `t_abx.py` check 132), ruled in DECISIONS.md "#146 test-change ruling".
  The merge `b1ef044` changes five test lines in its conflict resolution (`test_tabs.py` `Browser` -> `NewWindowCDP`
  and its one use; `ALL_CHECKS[131]`/`[132]` -> `[231]`/`[232]`; label 12c -> 12l), ruled Accepted by the r4 verifier
  in DECISIONS.md "#146 test-change ruling: test lines changed in the merge with main". Nothing unruled.
- **Gates** (`gates.txt`): last verifier `r4-verifier` pass, no findings; last reviewer `r3-review` pass, three nits.
  Spot-checked: `r4-verifier/main-vs-branch.txt` R.0-R.2 show `prefix` with the `HTTP 404 (from Chrome's cache…)` line
  and logged 404, `branch` with neither, and `main` with a 26.1 s settle timeout; `r3-review/repro-opener-nav-branch.txt`
  shows `closed tab:` and `ROW status [None]`; `r3-review/cdp-methods.txt` lists the three methods, each on the
  allowlist.

## Merge rule at this head

(1) The last verifier (`r4-verifier`) and last reviewer (`r3-review`) report no `blocking` finding and no failed
check. (2) The r3 reviewer read the diff at `cc66beac`; later commits add evidence and this DECISIONS.md entry only.
(3) Unit suite after `git merge origin/main`: 903 passed, `rebased-tests.txt`. (4) This REPORT.md; the Done-when rows
are above. All four hold.

## Unproven / not-exercised

- **Focus/frontmost checks** of `t_abx.py` (10) and the prerender check: not exercised in any round. The screen was
  locked (`com.apple.loginwindow` in `r4-verifier/screen-state-integration-1.txt` and every earlier
  `screen-state*.txt`). The diff touches the `cli.py` command flow around `restore_front` (`attach`'s new-window
  branch, `act`), not `chrome.py`. One unlocked `t_abx.py` run on main clears it.
- C2-1 (nit, assumption, not reproduced): a call on the page's session left unanswered until its timeout, on a tab
  closed by then, might report a crash instead of a closed tab.

## Deferred

- R3-1 (nit): the status check after a close also hides the status of a page the popup itself loaded in the opener
  (`opener.location = …; window.close()`), as on main; `DESIGN-abx.md:110` overstates it. Filed as #387, with
  `r3-review/repro-opener-nav-*.txt`.
- R3-2 / R2-3 (nit): `switch_to` sends one extra `Target.getTargets` although its callers hold the list. Left open
  without an issue: the fix changes `switch_to`'s signature and an existing test line, which needs a ruling for one
  saved round trip (DECISIONS.md "#146 c2 coder").
- R3-3 (nit): this REPORT.md and the PR body were stale or one line long; refreshed here.
- Earlier: #233 (R146-4, prerender, closed).

## Decisions made without you

- Signal for "the tab closed" is error -32001 on the page's session, not the `Target.detachedFromTarget` event
  (DECISIONS.md "A tab that closes continues in its opener").
- `attach` prints only `closed tab: <url>`, not also the opener's `url=` (same entry).
- The act's settle is the line between "still sending" (exit 1) and "sent" (`ok`) (DECISIONS.md "#146 rf1").
- After a close, no HTTP status is reported for the opener (DECISIONS.md "#146 c2 coder"); follow-up #387.
- Five test lines changed in the merge with main, ruled Accepted by the r4 verifier.
- Gatekeeper: merged with nits R3-1 (#387), R3-2 and C2-1 open, before the loop cap (DECISIONS.md "#146 gatekeeper,
  burn-down loop 5").

## Tables (report.py)

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-146-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red run on tests commit 3d15ce5 with main's code: the 5 new behaviours fail for the issue's reasons (new window x2, act ends `settle: timeout`/`url=?`, hand-off wording lacks the slow close, back goes to entry 0 not 2); 'opener gone too -> new window' passes on main as a guard | pass | `r1-coder/red.txt` |
| unit suite on the branch (602 passed in 38.23s) | pass | `r1-coder/unit.txt` |
| integration t_abx.py on the branch (SUMMARY: 132 PASS, 0 FAIL, 7 not exercised, 256 INFO; exit 0; FAIL lines: 0) | pass | `r1-coder/integration.txt` |
| issue proof, t_abx.py check 131: closing click < 5 s with `closed tab:` and the opener's url=, next snapshot the opener with the picked seat and typed notes, no page added | pass | `r1-coder/integration.txt` |
| issue proof, t_abx.py check 132: tab closing 6 s after the click -> next command `closed tab:` and the opener, no page added | pass | `r1-coder/integration.txt` |
| main-vs-branch regression run, same repro.py: click 26.1 s -> 1.1 s; next snapshot about:blank (new window) -> opener with pick and notes; late close pages 4 -> 5 vs 3 -> 3 | pass | `r1-coder/repro-branch.txt` |
| main side of the same reproduction (defect present on 826c34a) | pass | `r1-coder/repro-main.txt` |
| t_abx.py checks 131/132 alone (self_close_only.py) at the fix: 2 PASS; and with abx/abx stashed to main's code: 2 FAIL (26.2 s settle timeout; next snapshot about:blank) | pass | `r1-coder/self-close-only.txt` |
| tests-untouched diff vs tests commit 3d15ce5: abx/tests untouched; one t_abx.py line changed in commit 3fc62ab (check 132 header after `closed tab:`), recorded in DECISIONS.md for the r1 verifier's ruling | pass | `r1-coder/tests-diff.txt` |
| focus/frontmost checks of t_abx.py | not-exercised | screen locked during every run: screen-state-integration.txt, screen-state-integration-1.txt, screen-state-repro-branch.txt, screen-state-self-close-only.txt = com.apple.loginwindow |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-146-verify", "round": 1, "role": "verifier", "failed_checks": ["main-vs-branch regression run, same repro_v.py S1-S9 and repro_v2.py S10: branch better on S1-S6, S8, S10, equal on S9; S7 (tab closes mid-type) main exits 1 with an error while the branch exits 0 `ok` with only 2 of 5 characters typed (V146-1)"], "not_exercised": ["focus/frontmost checks of t_abx.py"], "blocking": 1, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at c86e2fa (602 passed in 38.37s, exit 0) | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at c86e2fa (132 PASS, 0 FAIL, 7 not exercised; exit 0); checks 131/132 PASS (click 1.1 s; late close 2.3 s click, next snapshot `closed tab:` + opener) | pass | `r1-verifier/integration.txt` |
| tests-untouched diff vs tests commit 3d15ce5: tests commit adds lines only; abx/tests untouched after it; one t_abx.py line changed in 3fc62ab (check 132), ruled Accepted in DECISIONS.md by this verifier; no merges | pass | `r1-verifier/tests-diff.txt` |
| issue Done-when proof, end to end on local pages (repro_v.py S1 x3, S2): closing click 1.07/1.13/1.11 s with `closed tab:` and opener url=; next snapshot is the opener with picked seat and typed notes, pages -1; late close: next command `closed tab:` + opener header, pages unchanged, then an act in the opener adopts a new tab; unit cases in test_tabs.py (opener -> no Target.createTarget; opener gone -> new window; chain) pass | pass | `r1-verifier/repro-branch.txt` |
| main-vs-branch regression run, same repro_v.py S1-S9 and repro_v2.py S10: branch better on S1-S6, S8, S10, equal on S9; S7 (tab closes mid-type) main exits 1 with an error while the branch exits 0 `ok` with only 2 of 5 characters typed (V146-1) | fail | `r1-verifier/repro-main.txt` |
| focus/frontmost checks of t_abx.py | not-exercised | screen locked (com.apple.loginwindow) before every run: screen-state-integration.txt, screen-state-repro-main.txt, screen-state-repro-branch.txt, screen-state-s10-*.txt |

Findings:
- **V146-1** (blocking) Severity (b), and (a) on this reproduction: when the tab closes while the action itself is still being sent (here `type` mid-text; equally a user closing the tab during a click's pointer move), act catches TabClosed from fn(), switches to the opener and ends `ok`. `abx type e26 hello` printed `ok / closed tab: ...d=31 / url=...d=30` (exit 0, 1.0 s) but the page got only `he` (opener shows `got: he`); `llo` never happened anywhere. The instrumented run shows TabClosed came from Input.dispatchKeyEvent inside type_text, not from settle. Main exits 1 on the same step (`error: CDPError: Input.dispatchKeyEvent: Session with given id not found.`). SKILL.md tells the agent `closed tab:` means the picker closed 'once you pick', so the agent will take the type as done. No unit test covers an action interrupted by the close; the click cases pass only because their TabClosed comes from settle after the click was sent. — repro-branch/transcript.txt lines 737-742 and 757 (`got: he`); repro-main/transcript.txt lines 597-600; probe-origin/transcript.txt line 622-634 (traceback: act -> type_text -> keys -> Input.dispatchKeyEvent -> TabClosed); www-extra/chain.html (Code input closes after 2 chars)
- **V146-2** (should-fix) A non-act command whose tab closes while it runs prints the internal `error: TabClosed: Runtime.evaluate: Session with given id not found.` (S8: `wait`, exit 1 in 2.6 s; main timed out in 17.4 s). The next command does continue in the opener. The text is not in SKILL.md, so an agent cannot tell it means 'your tab closed, just continue'. (Coder listed it as C146-2 nit, out of scope.) — repro-branch.txt S8; repro-branch/transcript.txt (ABX_AGENT=s8 abx wait); repro-main.txt S8

### rf1-coder — coder (rf1 fix wave after r1 verifier) round 2

gate: `{"gate": "pass", "stage": "issue-146-code", "round": 2, "role": "coder (rf1 fix wave after r1 verifier)", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red run on tests commit a406ec4 (adds lines only) with r1's code: V146-1 test fails (type exits 0 after the page got `he`), V146-2 test fails (`error: TabClosed: Runtime.evaluate: Session with given id not found.`); the r1 press test passes | pass | `rf1-coder/red.txt` |
| unit suite at 03e490d (604 passed in 38.84s, exit 0) | pass | `rf1-coder/unit.txt` |
| integration t_abx.py at 03e490d: 132 PASS, 0 FAIL, 7 not exercised, exit 0; #146 checks 131 (closing click 0.9 s, `closed tab:` + opener url=) and 132 pass | pass | `rf1-coder/integration.txt` |
| focus/frontmost checks of t_abx.py | not-exercised | screen locked (com.apple.loginwindow) before the integration and repro runs: screen-state.txt, screen-state-repro-before.txt, screen-state-repro-after.txt |
| tests-untouched diff vs tests commit 3d15ce5: rf1 commits a406ec4 (tests, 81 added lines, 0 removed) and 03e490d (0 test lines); the only changed test line is 3fc62ab's check 132, already ruled Accepted by the r1 verifier in DECISIONS.md; no merges | pass | `rf1-coder/tests-diff.txt` |
| issue Done-when at 03e490d, same repro_v.py: closing click 10/10 exit 0 in 0.89-1.09 s with `closed tab:` and the opener's url=, next snapshot the opener with pick and notes, pages -1 (S1.0-S1.9); late close continues in the opener, no page added (S2) | pass | `rf1-coder/repro-after.txt` |
| main-vs-branch regression run, same repro_v.py S1-S9 (main 826c34a = origin/main now, run by r1 verifier): after rf1 the branch is better than main on S1-S8 and equal on S9; S7 (tab closes mid-type) is now exit 1 on both, the branch with `error: the tab closed before type finished …` + `closed tab:` and the next command in the opener, main with a CDPError and the next command in a blank page; S8 `wait` 2.6 s readable error vs main's 17.4 s timeout + new window | pass | `rf1-coder/main-vs-branch.txt` |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-146-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at ad69c4e (fix 03e490d + evidence): 604 passed in 39.45s, exit 0 | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at ad69c4e, four runs one at a time (lane A): run 4 132 PASS, 0 FAIL, 7 not exercised (all screen-lock), exit 0, both #146 checks PASS (closing click 1.0 s `closed tab:` + opener url=, picked + notes, no page added; late close continues in the opener). Runs 1-3 each had exactly one FAIL, each a filed flake that passes in the other runs: run 1 the #164 RV1 combobox check (key list starts with the previous command's keyup ('u','e','latefield2'), the #209 key-window signature); runs 2 and 3 the #34 wait-popup check (#149), where Chrome never requested waitpopup.html?popup=1 at all (popup34.txt: 0 requests in runs 2-3, 1 in runs 1 and 4), so there was no tab for abx to adopt | pass | `r2-verifier/integration-4.txt` |
| focus/frontmost checks of t_abx.py | not-exercised | screen locked (com.apple.loginwindow) before every run: screen-state.txt, screen-state-integration-1..4.txt, screen-state-repro-*.txt, screen-state-s10-*.txt, screen-state-fw-*.txt |
| tests-untouched diff vs tests commit 3d15ce5 at ad69c4e (no merges): rf1 tests commit a406ec4 adds 81 lines to test_tab_closes.py and removes none; rf1 fix 03e490d and evidence ad69c4e touch no test file; the only removed/changed test line on the branch is 3fc62ab's t_abx.py check-132 line, already ruled Accepted in DECISIONS.md ('#146 test-change ruling', r1 verifier). No new ruling needed this round | pass | `r2-verifier/tests-diff.txt` |
| issue Done-when proof end to end on local pages (r1-verifier repro_v.py, branch ad69c4e): closing click 1.12/1.02/1.05 s exit 0 with `closed tab: …selfclose-popup.html` and `url=…selfclose.html`; next snapshot is the opener with `picked: 12A` and the typed notes, pages -1 each time (S1.0-S1.2); late close (6 s): next snapshot prints `closed tab:` and is the opener with the pick, no page added, then an act in the opener works (S2); chain C->B->A closes back one at a time (S4); user close between commands continues in the opener with the typed note (S6). Unit Done-when cases (test_tabs.py opener / no opener / chain) are in the passing unit suite | pass | `r2-verifier/repro-branch.txt` |
| main-vs-branch regression run this round, same scripts run back to back on main 826c34a and branch ad69c4e (repro_v.py S1-S9, repro_v2.py S10, repro_fw.py F1-F3 x3): the branch is better on S1-S8, S10 and F1-F3, equal on S9 (history back and #106 back-closes-adopted identical). No case where main does better: wherever the branch now exits 1 (S5, S7, F1-F3) main also exits 1 or ends in a blank new window after 26 s | pass | `r2-verifier/main-vs-branch.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-146-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at branch head b2ad044 (code as of 03e490d): 604 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched diff vs tests commit 3d15ce5, no merges: the only removed/changed test line is t_abx.py check 132, ruled Accepted by the r1 verifier in DECISIONS.md ('#146 test-change ruling') | pass | `r1-review/tests-diff.txt` |
| issue Done-when evidence opened and matched (not rerun by this role): both #146 t_abx.py checks PASS at ad69c4e (closing click 1.0 s, `closed tab:` + opener url=, picked + notes, pages -1; late close continues in the opener, no page added), 132 PASS / 0 FAIL; repro S1.0-S1.2 1.02-1.12 s exit 0; main 26.1-26.3 s on the same script; unit cases opener / no opener / chain present and green | pass | `r1-review/done-when-excerpt.txt` |

Findings:
- **R146-1** (should-fix) The PR body says V146-3 is not changed: 'a picker that opens a tab and closes itself: the new tab is announced on the next command'. The r2 verifier measured the opposite at ad69c4e: S10 prints `closed tab: …d=61`, `new tab: …d=62`, `url=…d=62` in the same act (2.1 s), because adopt_new_tab now runs after the closed tab was left. A user reading the merged PR gets a wrong residual. — pr-body.txt line 16; ../r2-verifier/main-vs-branch.txt '== S10' branch line; ../r2-verifier/verdict.json summary

### rvf1-coder — coder (rvf1 review fix wave 1 after r1 review) round 3

gate: `{"gate": "pass", "stage": "issue-146-code", "round": 3, "role": "coder (rvf1 review fix wave 1 after r1 review)", "failed_checks": [], "not_exercised": ["integration run, issue Done-when proof, main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 00113df (code identical to 03e490d): 604 passed in 39.19s, exit 0 | pass | `rvf1-coder/unit.txt` |
| tests-untouched diff vs tests commit 3d15ce5, first-parent, no merges on the branch: the only removed/changed test line is 3fc62ab's t_abx.py check 132, ruled Accepted by the r1 verifier in DECISIONS.md; a406ec4 adds lines only; this wave touches no test | pass | `rvf1-coder/tests-diff.txt` |
| integration run, issue Done-when proof, main-vs-branch regression run | not-exercised | not re-run: this wave changes no code or test, only the PR body and evidence files (code-since-03e490d.txt: git diff 03e490d HEAD outside evidence/ is empty). The last runs at this exact code are r2-verifier/integration-4.txt (132 PASS / 0 FAIL), r2-verifier/repro-branch.txt and r2-verifier/main-vs-branch.txt |

### rvf1-verifier — verifier (rvf1, re-check after review fix wave 1) round 3

gate: `{"gate": "pass", "stage": "issue-146-verify", "round": 3, "role": "verifier (rvf1, re-check after review fix wave 1)", "failed_checks": [], "not_exercised": ["R146-1, REPORT.md half: REPORT.md does not exist yet (written at the gatekeeper stage), so it cannot carry the wrong claim; the gatekeeper must carry the corrected Scope line, not r1-review/pr-body.txt line 16", "integration run (t_abx.py)", "issue Done-when proof and main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R146-1: live PR #232 body no longer says V146-3 is unchanged; Scope now says rf1 fixed it in the same act (closed tab:, new tab:, url= of the new tab, 2.1 s; main 26.3 s then a blank window). Matches raw r2-verifier/s10-branch.txt (2.1 s, three lines in the click) and s10-main.txt (26.28 s, next snapshot about:blank, pages 3->4); 'by rf1' matches r1-verifier/s10-branch.txt (pre-rf1: new tab announced only on the next command). Old phrase count 0; body 38 lines; isDraft=false; head 23b87fe | pass | `rvf1-verifier/pr-body-live.txt` |
| R146-1, REPORT.md half: REPORT.md does not exist yet (written at the gatekeeper stage), so it cannot carry the wrong claim; the gatekeeper must carry the corrected Scope line, not r1-review/pr-body.txt line 16 | not-exercised | no REPORT.md in evidence/issues/146-closed-tab-opener/ at 23b87fe; nothing to check until the gatekeeper writes it |
| no code, test or doc change since 03e490d (fix) or ad69c4e (r2-verifier's measured head); the fix wave touched evidence only | pass | `rvf1-verifier/code-since-03e490d.txt` |
| unit suite at 23b87fe: 604 passed in 39.23s, exit 0 | pass | `rvf1-verifier/unit.txt` |
| tests-untouched diff vs tests commit 3d15ce5 (first-parent, no merges; no merge commits on the branch): only removed/changed test line is t_abx.py check 132 (3fc62ab), ruled in DECISIONS.md '#146 test-change ruling' by the r1 verifier; nothing new in this wave | pass | `rvf1-verifier/tests-diff.txt` |
| integration run (t_abx.py) | not-exercised | not re-run: browser behaviour unchanged in this wave (code-since-03e490d.txt is empty outside evidence/); last run at identical code r2-verifier/integration-4.txt, 132 PASS / 0 FAIL |
| issue Done-when proof and main-vs-branch regression run | not-exercised | not re-run for the same reason; last runs at identical code r2-verifier/repro-branch.txt and r2-verifier/main-vs-branch.txt |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-146-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run (t_abx.py) rerun by this role"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 17dd04e: 604 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests-untouched diff vs tests commit 3d15ce5 (first-parent, no merges, 0 merge commits): the only removed/changed test line is t_abx.py check 132 (3fc62ab), ruled Accepted by the r1 verifier in DECISIONS.md '#146 test-change ruling'; a406ec4 adds lines only | pass | `r2-review/tests-diff.txt` |
| issue Done-when proof, raw files opened (not rerun; no code/test/doc change since 03e490d, code-since-03e490d.txt): t_abx.py #146 checks 128/129 PASS (closing click 1.0 s, `closed tab:` + opener url=, next snapshot opener with picked seat and notes, no page added; late close continues in the opener), 132 PASS / 0 FAIL; unit cases opener / no opener / chain present and green | pass | `r2-review/done-when-excerpt.txt` |
| main-vs-branch regression run, raw file opened (not rerun, same code): closing click main 26.19 s settle timeout + about:blank next snapshot, branch 1.12 s closed tab: + opener url= | pass | `r2-review/done-when-excerpt.txt` |
| integration run (t_abx.py) rerun by this role | not-exercised | reviewer role: browser behaviour unchanged since r2-verifier/integration-4.txt at identical code (code-since-03e490d.txt is empty) |

Findings:
- **R2-1** (should-fix) When the act's tab closes during settle, abx switches to the opener and act then runs check_status(doc) with `doc` read from the CLOSED tab before the action. The opener's document identity always differs, so check_status treats the opener's old document as one this act loaded: it prints the opener's original HTTP status (SKILL.md:95 tells the agent `HTTP 404` means the act's page returned an error), logs it as the act's `status` in actions.jsonl, and feeds it to Pacer.response, which on 429/503 holds the domain again and on any other status clears the backoff streak of the popup's domain (pace.py:126-144; inferred from code, the repro runs with pacing off). Reproduced with the PR's own fake Chrome, only the opener's responseStatus set to 404: branch prints `ok / closed tab: … / url=…seat / HTTP 404` and logs status 404; main on the same script prints no HTTP line and logs status null. DESIGN-abx.md ('challenge and status checks there') reads as intended, but check_status's contract is 'If the act loaded a new document'. — repro-status-branch.txt (OUT line ends "HTTP 404"; ROW status 404), repro-status-main.txt (no HTTP line; status null), repro_status.py

### c2-coder — coder (c2, burn-down loop 5 carry-over: merge origin/main, fix wave on R2-1) round 4

gate: `{"gate": "pass", "stage": "issue-146-code", "round": 4, "role": "coder (c2, burn-down loop 5 carry-over: merge origin/main, fix wave on R2-1)", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py (10) and the prerender check, all lock-forced", "test lines changed in the conflict resolution (git show --remerge-diff b1ef044): 5 lines (test_tabs.py `Browser` -> `NewWindowCDP` x2; t_abx.py ALL_CHECKS[131]/[132] -> [231]/[232]; call label 12c -> 12l), listed in DECISIONS.md '#146 c2 coder'; the coder may not rule them", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 8924abb (merge b1ef044 + R2-1 test e751399 + fix): 903 passed, exit 0 | pass | `c2-coder/unit.txt` |
| integration t_abx.py at 8924abb on 9335/8771: 230 PASS, 0 FAIL, 11 not exercised, exit 0; #146 checks pass: the closing click returns in 1.0 s with `closed tab:` and the opener's url=, the next snapshot is the opener with the picked seat and notes, no page added; a close 6 s after the click continues in the opener at the next command | pass | `c2-coder/integration.txt` |
| focus/frontmost checks of t_abx.py (10) and the prerender check, all lock-forced | not-exercised | screen locked (com.apple.loginwindow): screen-state.txt; loadavg.txt; the NOT-EXERCISED lines in integration.txt |
| issue Done-when proof: t_abx.py #146 checks (ALL_CHECKS 231, 232) PASS; unit cases opener / opener gone / chain and the fake-Chrome closing press green | pass | `c2-coder/integration.txt` |
| tests-untouched diff, the branch's own commits since tests commit 3d15ce5 (first-parent, no merges): e751399 adds 28 lines only; the one changed line is t_abx.py check 132 (3fc62ab), already ruled in DECISIONS.md '#146 test-change ruling' | pass | `c2-coder/tests-diff.txt` |
| test lines changed in the conflict resolution (git show --remerge-diff b1ef044): 5 lines (test_tabs.py `Browser` -> `NewWindowCDP` x2; t_abx.py ALL_CHECKS[131]/[132] -> [231]/[232]; call label 12c -> 12l), listed in DECISIONS.md '#146 c2 coder'; the coder may not rule them | not-exercised | ruling pending: the next verifier rules these lines (devel-workflow test-change rule); tests-diff.txt shows them |
| main-vs-branch regression run | not-exercised | verifier's job in the narrowed re-verify; main's side of R2-1 is r2-review/repro-status-main.txt (no HTTP line) |

### r4-verifier — verifier (narrowed re-verify after the c2 fix wave: merge with main, R2-1, R2-2) round 4

gate: `{"gate": "pass", "stage": "issue-146-verify", "round": 4, "role": "verifier (narrowed re-verify after the c2 fix wave: merge with main, R2-1, R2-2)", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py (10) and the prerender check"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 4abde45: 903 passed in 94.81s, exit 0 | pass | `r4-verifier/unit.txt` |
| integration t_abx.py at 4abde45 (lane A, CDP 9335, web 8771, own ABX_IT_BASE), one run: 230 PASS, 0 FAIL, 11 not exercised (all screen-lock), exit 0; both #146 checks PASS at their new ALL_CHECKS positions: the closing click returns in 0.9 s with `closed tab:` and the opener's url=, next snapshot is the opener with seat and notes, pages 5 -> 4; the late close continues in the opener at the next command, no page added (lines 197-198) | pass | `r4-verifier/integration-1.txt` |
| focus/frontmost checks of t_abx.py (10) and the prerender check | not-exercised | screen locked (com.apple.loginwindow) before the integration run and every repro run: screen-state-integration-1.txt, screen-state-repro-*.txt, screen-state-status-*.txt; the NOT-EXERCISED lines in integration-1.txt |
| tests-untouched diff since tests commit 3d15ce5: own commits (first-parent, no merges) add lines only except 3fc62ab, ruled in DECISIONS.md '#146 test-change ruling'; the merge b1ef044's conflict resolution changed 5 test lines (test_tabs.py class Browser -> NewWindowCDP and its one use; t_abx.py ALL_CHECKS[131]/[132] -> [231]/[232], call moved, label 12c -> 12l), ruled Accepted by this verifier in DECISIONS.md '#146 test-change ruling: test lines changed in the merge with main' | pass | `r4-verifier/tests-diff.txt` |
| issue Done-when proof end to end on local pages, real throwaway Chrome, branch 4abde45 (repro_v.py S1, n=3): the closing click exits 0 in 0.88/0.99/0.94 s with `closed tab: …selfclose-popup.html` and `url=…selfclose.html`; the next snapshot is the opener with `picked: 12A` and the typed notes; pages drop by one each time (no new window). Late close (S2): next snapshot prints `closed tab:` and is the opener with the pick, no page added. Opener gone too (S5): error, next command opens a new window as today. Unit Done-when cases are in the passing suite; t_abx.py #146 checks pass | pass | `r4-verifier/repro-branch.txt` |
| R2-1 on a real Chrome, opener served with HTTP 404, n=3 per build, run one after another: before the fix (e751399) the closing click prints `HTTP 404 (from Chrome's cache; nothing was sent)` and logs status 404 (3/3); at 4abde45 it prints no HTTP line and logs status null (3/3), as main does. Controls in the same run show the status check still runs where it should: `abx open` of the 404 opener prints `HTTP 404` on all builds, and a click that opens a picker served with 404 prints `HTTP 404` and logs 404 on all builds (case A) | pass | `r4-verifier/main-vs-branch.txt` |
| main-vs-branch regression run, same scripts back to back on main c83809f and branch 4abde45 (repro_v.py S1-S9, repro_status_real.py R.0-R.2 and A): the branch is better on S1-S8 and R.0-R.2 (main: 26.1 s settle timeout and an about:blank window), equal on S9 (history back, #106 back-closes-adopted) and A. No case where main does better: where the branch exits 1 (S5, S7, S8) main exits 1 or lands in a blank window | pass | `r4-verifier/main-vs-branch.txt` |

### r3-review — code-reviewer (burn-down loop 5, reviewer round 1 of this loop; folder r3-review because r1-review and r2-review exist) round 3

gate: `{"gate": "pass", "stage": "issue-146-review", "round": 3, "role": "code-reviewer (burn-down loop 5, reviewer round 1 of this loop; folder r3-review because r1-review and r2-review exist)", "failed_checks": [], "not_exercised": ["integration run (t_abx.py) rerun by this role"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at cc66beac: 903 passed in 95.93s, exit 0 | pass | `r3-review/unit.txt` |
| tests-untouched diff since tests commit 3d15ce5: own commits (first-parent, no merges) remove one test line (3fc62ab, t_abx.py check 132), ruled in DECISIONS.md:1708; the merge b1ef044's conflict resolution changes 5 test lines (Browser -> NewWindowCDP and its use; ALL_CHECKS[131]/[132] -> [231]/[232]; comment 12c -> 12l), ruled in DECISIONS.md:3776. ALL_CHECKS has 233 names and [231]/[232] are the two #146 names (checked with a parse of the list). Nothing unruled | pass | `r3-review/tests-diff.txt` |
| issue Done-when proof, raw files opened (not rerun by this role; code unchanged since r4-verifier's head 4abde45): r4-verifier/integration-1.txt lines 197-198 PASS (closing click 0.9 s exit 0 with `closed tab: …selfclose-popup.html` and `url=…selfclose.html`, next snapshot the opener with picked seat and notes, pages 5 -> 4; late close continues in the opener, added=[]), SUMMARY 230 PASS, 0 FAIL, 11 not exercised; unit cases opener / opener gone -> new window / chain are in the passing suite (test_tabs.py) | pass | `r3-review/done-when-excerpt.txt` |
| main-vs-branch regression run, raw file opened (r4-verifier/main-vs-branch.txt, run at 4abde45, same code as this head): closing click 26.1 s `settle: timeout` + about:blank on main, 0.9 s `closed tab:` + opener on the branch; R2-1 cases R.0-R.2 print no HTTP line and log null on the branch, `HTTP 404 (from Chrome's cache…)` / 404 at the pre-fix commit | pass | `r3-review/done-when-excerpt.txt` |
| no CDP method off the allowlist: the methods named on added lines of abx/abx are Target.getTargets, Page.getNavigationHistory, Page.navigateToHistoryEntry, each already in main's test_allowlist.py | pass | `r3-review/cdp-methods.txt` |
| integration run (t_abx.py) rerun by this role | not-exercised | reviewer role; no code or test change since r4-verifier/integration-1.txt (230 PASS / 0 FAIL at 4abde45; cc66beac adds evidence only). Focus checks there are not exercised: screen locked (r4-verifier/screen-state-integration-1.txt = com.apple.loginwindow) |
