# #289 report: a crashed tab ("Aw, Snap!") is recovered by `abx open`, not handed off as a JS dialog

## What changed

On main, every command in a tab whose renderer had died waited 15 s and exited 3 with `page not responding (JS dialog
open, or page hung)`, `open` included (`r1-coder/e2e-main.txt`). `Run.act` read the outgoing page (`doc_of`) and ran
`ready_tab` before `cmd_open` sent `Page.navigate`. All of these need the renderer, though the browser answers
`Page.navigate` alone and reloads the tab (`r1-coder/repro/spike_methods.txt`).

- `Tab.crashed()` (`abx/abx/page.py`, +11) tells a dead renderer from a held page. Chrome 158 refuses
  `Page.captureScreenshot` in about 15 ms only for a dead renderer. It never answers it for a page a JS dialog or a
  busy script holds, in a normal or a minimized window (`r1-coder/repro/spike_shot.txt`). It is sent only after the
  page failed to answer for 15 s.
- `Run.act` (`abx/abx/cli.py`, +15 −3) reads the old page and readies the tab in one `try`. On a timeout, an `open`
  goes on when the tab crashed, and `cmd_open` readies the tab right after `Page.navigate`. Without that, the new page
  started hidden with a 0x0 window, a headless trait (TELLS A12) that integration run 1 caught
  (`r1-coder/crashopen-probe.txt`, `repro/spike_outer.txt`).
- `Run.main`: any other command in a crashed tab exits 1 with
  `error: the tab crashed ("Aw, Snap!") — run abx open <url> to load the page again`.
- A tab a JS dialog holds keeps the exit-3 hand-off, `open` included. Chrome's navigation would close the dialog
  unseen (`Page.javascriptDialogClosed` in `spike_methods.txt`).

No new CDP method. Docs: `skills/browser/SKILL.md` (errors list, the loop's `open` rule), `DESIGN-abx.md` (`open`),
`TELLS.md` A12, `DECISIONS.md`.

## Proof (Done-when)

| Done-when | result | evidence |
|---|---|---|
| Unit: a fake page session that answers like a crashed tab makes `abx open` print `ok` and `url=`; main exits 3 | pass | `r1-coder/proof-unit.txt`, `r1-coder/red.txt` |
| t_abx.py: the harness crashes the agent tab's renderer, then `abx open <probe url>` prints `ok` and `url=` (check 212) | pass | `r1-coder/integration.txt`, `r1-verifier/integration.txt` |
| The issue's own kill, a SIGKILL of every renderer process: `snapshot` says the tab crashed, `open` loads the URL, the next snapshot reads it; main exits 3 on each step | pass | `r1-verifier/e2e-branch.txt` (P4), `r1-verifier/main-vs-branch.txt` |
| A real JS dialog still gives the exit-3 hand-off: unit (`open` never sends `Page.navigate`) and check 213 (alert up, tab not navigated, nothing sent) | pass | `r1-coder/proof-unit.txt`, `r1-coder/integration.txt` |
| The crash is named, and SKILL.md says `abx open <url>` reloads a crashed tab (check 211) | pass | `r1-coder/integration.txt`, `skills/browser/SKILL.md` |
| Main does better on no step of the same real-CLI run | pass | `r1-coder/main-vs-branch.txt`, `r1-verifier/main-vs-branch.txt` |
| Full unit suite after `git merge origin/main` (already up to date at a154b241), macOS: 760 passed | pass | `rebased-tests.txt` |

## Unproven or not exercised

- Focus checks: the screen was locked for all three integration runs (`r1-coder/screen-state*.txt`,
  `r1-verifier/screen-state.txt`), so t_abx.py reported them NOT EXERCISED. The diff touches no `chrome.py` launch or
  focus-restore code, but it does touch `Run.act`'s flow around `restore_front`: `ready_tab` (focus emulation) moved
  into a `try`, and on the crash path `cmd_open` runs `ready_tab` between `chrome.frontmost()` and `restore_front`.
  Count this PR among those an unlocked `t_abx.py` run on main must clear.
- Crash-versus-dialog discrimination was measured only with the screen locked (R2-289-4: `r1-coder/repro/spike_shot.txt`,
  `r1-coder/screen-state-spike.txt`). If Chrome refused (rather than stalled) the screenshot of a visible, dialog-held
  page, `open` would navigate and close that dialog unseen. Check 213 on the next unlocked run covers it.
- Measured on Chrome 158 only. If a later Chrome answers the screenshot of a dead renderer differently, `open` falls
  back to main's exit-3 hand-off. It never navigates away from a dialog.

## Decisions made without you

See `DECISIONS.md`, "A crashed tab: `open` loads the URL there …". In short: crash and dialog are told apart before
navigating, against the issue's "treat any timeout as unreadable". A crash gets its own error with exit 1, not a
longer exit-3 text. The unit fake also refuses the screenshot, as Chrome does. `back` in a crashed tab is out of scope.
Check 213 changed after the tests commit. The r1 verifier ruled it Accepted (`DECISIONS.md`, "Ruling: #289 test lines
changed after the tests commit").


## Gatekeeper

- `gates.txt`: gate.py on all six verdicts. The last verifier (`rvf1-verifier`) and last reviewer (`r2-review`) gate
  `pass`, with no failed check and no blocking or should-fix finding. `r1-coder`'s `fail` is its own blocking C289-1
  (the check 213 change), which the r1 verifier ruled Accepted in `DECISIONS.md`. `r1-review`'s should-fix R289-1
  (stale REPORT.md and PR body) was fixed in `rvf1-coder` and confirmed in `rvf1-verifier`.
- Test-change rule: `git log -p --first-parent --no-merges aa39b890..HEAD -- abx/tests stealth-check/t_abx.py` shows one
  commit, `d0450977`. Its only removed or changed lines are check 213, ruled. No merge commits, so there is no conflict
  resolution to rule. Nothing is unruled.
- Spot checks: `r2-review/unit.txt` (760 passed, exit 0, at 58f28cf0), `r2-review/allowlist.txt` (the four methods the
  abx diff names are all on the allowlist), `rvf1-verifier/r289-1-report.txt` and `diff-scope.txt` (the stale lines are
  gone; nothing under `abx/`, `stealth-check/` or `skills/` changed since 29549565), and `r1-verifier/integration.txt`
  lines 178-180 (checks 211-213 PASS; the one FAIL is the #34 popup flake, #149).
- Merge rule: (1) holds per above; (2) r2-review read the final code diff (only evidence changed after it); (3)
  `rebased-tests.txt`; (4) this report. The loop cap was not reached, so the open nits below need no follow-up issue.

## Open nits (not deferred to an issue)

- R2-289-1: rename the flag `Run.crashed` (it means "not readied") so it does not share a name with `Tab.crashed()`.
- R2-289-2: a dialog hand-off probes `Tab.crashed()` twice, 2 s slower than main (recorded as a cost in `DECISIONS.md`).
- R2-289-3 (reasoned from the code, not reproduced): on the crash path `Page.enable` lands after `Page.navigate`, so a
  dialog the reloaded page raises at once would be handed off (exit 3) rather than answered. That is the safe direction.
- SKILL.md's exit-3 bullet says an alert a page opens "between commands" blocks. Measured here, on a locked screen
  Chrome answers such an alert at once (`r1-coder/repro/spike_late.txt`); only one raised while a non-act command holds
  the tab stays up (`spike_late_wait.txt`). Added as evidence to the existing issue #199, not filed again.

## Checks by round

### r1-coder — coder round 1

gate: `{"gate": "fail", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["tests-untouched, stealth-check/t_abx.py: check 213 changed after the tests commit (d0450977: 8 lines removed or changed, 12 added)", "focus checks (launch frontmost restore, focus steal, new-tab focus restore)"], "blocking": 1, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit aa39b890 with main's abx code: the 2 crash tests fail for the bug (open in a crashed tab exits 3, snapshot exits 3 blaming a dialog); the dialog guard (open on a dialog-held tab exits 3 and never sends Page.navigate) passes, as on main; 757 pass | pass | `r1-coder/red.txt` |
| full unit suite at d0450977: 760 passed | pass | `r1-coder/unit.txt` |
| issue proof Done-when 1 (unit): a fake page session that answers like Chrome 158 on a crashed tab (browser answers Page.navigate and Page.getNavigationHistory and refuses Page.captureScreenshot; nothing in the page answers until a navigation) makes `abx open` print ok and url=, exit 0 (main: exit 3, red.txt); `snapshot` there exits 1 `the tab crashed`; focus emulation is the next message after Page.navigate | pass | `r1-coder/proof-unit.txt` |
| issue proof Done-when 2 (integration check 212, run 2 at d0450977): the harness crashes the agent tab's renderer (Page.crash), then `abx open <probe url>` prints ok and url=http://127.0.0.1:8771/index.html?tag=crashopen (16.2 s), the server gets the request, the next snapshot reads that page | pass | `r1-coder/integration.txt` |
| issue proof Done-when 3 (a real JS dialog still hands off): unit, `open` on a dialog-held tab exits 3 and never sends Page.navigate (proof-unit.txt); integration check 213 at d0450977: an alert latealert.html raises during `abx wait` stays up, the wait and the next `abx open` exit 3 `page not responding`, the tab keeps title 'Late alert' and url latealert.html, the server never gets /page2.html?tag=pastalert | pass | `r1-coder/integration.txt` |
| integration check 211 at d0450977: `snapshot` in the crashed tab exits 1 with `error: the tab crashed ("Aw, Snap!") — run abx open <url> to load the page again` (15.1 s), not the dialog hand-off | pass | `r1-coder/integration.txt` |
| no new tell on the reloaded page: the probe-wide A4 (outer > inner) and B5 checks pass in run 2; the crashopen page reads outer 1200x1546 and visible from its first row (run 1, without readying after the navigation, read 0x0 and hidden: the A4 FAIL that led to the fix) | pass | `r1-coder/crashopen-probe.txt` |
| integration t_abx.py, lane A, screen locked, run 2 at d0450977: 212 PASS, 1 FAIL, 5 not exercised. The one FAIL is #164 RV1 (custom select type-ahead): its key window caught the previous command's last keyup, the #209 mechanism, failing the same way on other branches (flakes.txt lists 10 prior evidence folders); this diff touches no typing or key code | pass | `r1-coder/flakes.txt` |
| main-vs-branch regression run: repro/e2e.py on main's abx code (git archive a154b241) and on d0450977, headless Chrome 158: crashed tab, main exits 3 on snapshot/open/snapshot (15 s each, no request); branch says the tab crashed, then open loads the URL and the next snapshot reads it. Alert raised during wait: both exit 3 on wait and on the next open, alert up, no request (branch 1-2 s slower). Main does better on no step | pass | `r1-coder/main-vs-branch.txt` |
| mutation: with cmd_open's post-navigation ready_tab disabled, the new unit test fails; restored, it passes | pass | `r1-coder/mutation-ready.txt` |
| tests-untouched, abx/tests: only added lines after the tests commit aa39b890 (one new test, 8 lines) | pass | `r1-coder/tests-untouched.txt` |
| tests-untouched, stealth-check/t_abx.py: check 213 changed after the tests commit (d0450977: 8 lines removed or changed, 12 added) | not-exercised | the coder may not rule a test change; the r1 verifier rules it in DECISIONS.md (finding C289-1; diff in tests-untouched.txt) |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt and screen-state-1.txt show com.apple.loginwindow; integration.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus-restore code; it adds focus emulation (ready_tab) after the navigation on the crash path only |

Findings:
- **C289-1** (blocking) A test changed after the tests commit, with no ruling yet (Severity e). The first form opened latealert.html, slept 5.5 s and ran `open`, expecting the page's alert (4 s after load) to hold the tab. With no DevTools session on the tab, Chrome 158 answers a background window's alert at once, so the page answered and `open` rightly loaded (run 1 FAIL). The check now raises the alert during `abx wait` (no act, so abx does not answer it), which leaves it up; it keeps every earlier condition and adds `w.code == 3`. abx/tests changed by added lines only. — tests-untouched.txt; repro/spike_late.txt (alert answered at once, 1 and 2 windows); repro/spike_late_wait.txt (alert during wait stays up, next open exits 3, tab not navigated); integration-1.txt (run 1 FAIL detail: open with the alert up exit=0 1.2 s); integration.txt (run 2 PASS)

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 29549565: 760 passed | pass | `r1-verifier/unit.txt` |
| issue proof Done-when 1 (unit), red on main: HEAD's test_hung_page.py against main's abx code (git archive a154b241): the 3 crash tests fail (open in a crashed tab never sends Page.navigate / exits 3), the dialog test and the old hung-page tests pass; at HEAD all pass | pass | `r1-verifier/red-on-main.txt` |
| integration t_abx.py at 29549565, lane A, screen locked: 212 PASS, 1 FAIL, 5 not exercised. The one FAIL is #34 'tab the page opened during wait --text is adopted' (the popup never opened, new tab=False), the open flaky-check issue #149, with the same FAIL line in 64 earlier evidence files (7 of them runs of main); this diff touches no wait/click/adoption code (raw run: integration.txt) | pass | `r1-verifier/flakes.txt` |
| issue proof Done-when 2 (integration check 212): after the harness crashes the agent tab (Page.crash), `abx open <probe url>` prints ok and url=, the server gets the request, the next snapshot reads that page (16.2 s) [integration.txt line 179] | pass | `r1-verifier/integration.txt` |
| issue proof Done-when 2, real CLI on a headed Chrome: same-host reopen after Page.crash (P1) and after SIGKILL of every renderer process (P4, an OOM-style kill the coder did not run): open ok url=, request sent, snapshot reads it; probe outer 1200x1546 > inner, visible, cdpEver false | pass | `r1-verifier/e2e-branch.txt` |
| issue proof Done-when 3: a real JS dialog still gets the exit-3 hand-off and the tab is not navigated: integration check 213, and the e2e with the agent tab in the BACKGROUND of its window (P3) [integration.txt line 180; e2e: e2e-branch.txt P3] | pass | `r1-verifier/integration.txt` |
| issue proof: the crash is named (exit 1 'the tab crashed ("Aw, Snap!") — run abx open <url>') on snapshot and back, and SKILL.md's errors list says abx open reloads a crashed tab (check 211) [integration.txt line 178; e2e: e2e-branch.txt P1, P4] | pass | `r1-verifier/integration.txt` |
| main-vs-branch regression run (repro/v_e2e.py on main a154b241 and on 29549565, headed Chrome 158): main does better on no step; hand-offs are 1.6-2 s slower on the branch | pass | `r1-verifier/main-vs-branch.txt` |
| no new automation tell: no new CDP method (Page.captureScreenshot is allowlisted, sent only after a 15 s timeout); probe A4 (outer > inner) and B5 pass; the screenshot probe on a hung page caused no focus/blur/visibilitychange (P2), same as main [probe: integration.txt lines 185, 190] | pass | `r1-verifier/main-vs-branch.txt` |
| tests-untouched since aa39b890: abx/tests added lines only; stealth-check/t_abx.py check 213 changed (8 removed/changed, 12 added), ruled Accepted by this verifier in DECISIONS.md ('Ruling: #289 test lines changed after the tests commit') | pass | `r1-verifier/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before and after the runs; integration.txt lists the 5 focus checks as not exercised |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 8bf8b31e (PR head): 760 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched since the tests commit aa39b890 (branch's own commits, no merges): abx/tests added lines only; stealth-check/t_abx.py check 213 changed (8 lines), ruled Accepted by the r1 verifier in DECISIONS.md ('Ruling: #289 test lines changed after the tests commit') | pass | `r1-review/tests-untouched.txt` |

Findings:
- **R289-1** (should-fix) REPORT.md and the PR body are stale against the round they now describe. REPORT.md:40 and the PR body say check 213 'awaits the r1 verifier's ruling'; the ruling exists (DECISIONS.md 'Ruling: #289 test lines changed after the tests commit', Accepted). REPORT.md:42 says a SIGKILL of the renderer was not run; r1-verifier ran it (P4) and it passed. 'Checks by round' has only r1-coder (REPORT.md:54), so the table shows the coder's gate 'fail' with C289-1 blocking and no r1-verifier round. A cold reader of the merge artifact sees an open blocking finding that is closed. — REPORT.md:40 '- Check 213 changed after the tests commit. It awaits the r1 verifier's ruling (finding C289-1, `DECISIONS.md`).'; REPORT.md:42 'A SIGKILL of the renderer process was not run.'; r1-verifier/main-vs-branch.txt P4 rows; r1-verifier/verdict.json finding V289-1

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "07-review-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at f2240a23 (PR head before this wave; the wave changes no code): 760 passed | pass | `rvf1-coder/unit.txt` |
| tests-untouched since the tests commit aa39b890 (branch's own commits, no merge commits): abx/tests added lines only; stealth-check/t_abx.py changed only in d0450977 (check 213), ruled Accepted by the r1 verifier in DECISIONS.md; this wave changes no test line | pass | `rvf1-coder/tests-untouched.txt` |
| code under test identical to the r1 verifier's head 29549565: no change under abx/, stealth-check/ or skills/ (only evidence/ and the r1 verifier's DECISIONS.md ruling), so its integration run, issue proof and main-vs-branch run stand for this head | pass | `rvf1-coder/diff-scope.txt` |

### rvf1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "07-review-fix-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R289-1, REPORT.md: the stale lines (check 213 'awaits the r1 verifier's ruling'; 'A SIGKILL of the renderer process was not run') are gone outside the quoted finding text (both present at f2240a23, lines 40 and 42); the SIGKILL kill is a proof row citing r1-verifier/e2e-branch.txt P4 and main-vs-branch.txt, whose P4 rows show branch open ok url=, request sent; the ruling cited exists in DECISIONS.md (line 2922, Accepted); 'Checks by round' now has r1-coder, r1-verifier, r1-review, rvf1-coder and is byte-identical to report.py's output at HEAD (diff exit 0) | pass | `rvf1-verifier/r289-1-report.txt` |
| R289-1, PR #328 body: no 'awaits' line; Tradeoffs says the r1 verifier ruled check 213 Accepted (DECISIONS.md); Verification cites r1-verifier e2e P4 and links REPORT.md; 33 lines (limit 40), headings Why/What changed/Scope/Tradeoffs/Blast Radius/Verification in order; title fix(open): ...; not a draft; head abd6f684 | pass | `rvf1-verifier/pr-body.txt` |
| full unit suite at HEAD abd6f684: 760 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| tests-untouched since tests commit aa39b890: only d0450977 touches abx/tests or stealth-check/t_abx.py (check 213, ruled Accepted in DECISIONS.md by the r1 verifier); no merge commits; this wave changes no test line | pass | `rvf1-verifier/diff-scope.txt` |
| integration / main-vs-branch regression: no change under abx/, stealth-check/, skills/, DESIGN-abx.md or TELLS.md since the r1 verifier's head 29549565 (fix wave touches only evidence/), so browser behaviour is unchanged and r1-verifier/integration.txt and r1-verifier/main-vs-branch.txt stand for this head; not re-run | pass | `rvf1-verifier/diff-scope.txt` |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 58f28cf0 (PR head; origin/main a154b241 is the merge base, so the branch is current): 760 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests-untouched since the tests commit aa39b890 (no merge commits): abx/tests added lines only; the only removed/changed lines are check 213 in stealth-check/t_abx.py (d0450977), ruled Accepted in DECISIONS.md 'Ruling: #289 test lines changed after the tests commit'; no code, test or doc changed since d0450977 | pass | `r2-review/tests-untouched.txt` |
