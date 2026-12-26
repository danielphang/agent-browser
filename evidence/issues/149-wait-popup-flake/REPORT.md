# Report: the wait-popup check no longer depends on Chrome's popup blocker (#149)

## What changed

The `t_abx.py` check "tab the page opened during `wait --text` is adopted by the next command" (#34) failed now and
then because Chrome blocked the page's tab. Two changes take the popup blocker out of it:

- `t_abx.py` names a second origin for the same probe server, `POPUP_BASE` (`http://localhost:<web port>`), and
  writes a popup exception for it alone into the throwaway profile's `Default/Preferences`, next to the download
  folder it already sets (#290). The check opens `waitpopup.html` on `POPUP_BASE`. Pages on the probe origin
  (`BASE`, `127.0.0.1`) keep Chrome's popup blocking, so the self-close page still opens its tab only after a click
  that gives the page user activation.
- `stealth-check/www/waitpopup.html` opens its tab 6 s after the click (was 4 s) and shows `Opener done` at 8 s (was
  6 s). By 6 s the click's user activation has ended, so the tab opens only through the profile exception. If that
  exception ever stops working, the check fails in every run.

The check's detail line now starts with `page's tab opened=<bool>`, read from `/json/list`, so a failure says whether
the page opened a tab at all. No abx code changed, and no CDP method was added.

## Cause

These runs were made on main (53cfd545) before any change, with an instrumented copy of the page
(`r1-coder/exp149.html`, `r1-coder/exp149.py`) and the screen locked:

- After `click` returned, the page read `document.visibilityState` as `hidden`, and its timers fired on one-second
  ticks. The 4 s popup timer fired 4561 to 4853 ms after the click in 9 runs (`r1-coder/exp-main-4000.txt`,
  `r1-coder/exp-main-lifespan.txt`).
- The page read `navigator.userActivation.isActive` as true at 4853 ms at the latest and as false from 5485 ms after
  the click (`r1-coder/exp-main-lifespan.txt`, run 1: `'el': 4561, 'act': True` then `'el': 5485, 'act': False`).
- A `window.open` 6 s after the click was blocked in 3 of 3 runs without the exception and opened in 3 of 3 with it:

```
exp-6000-block.txt: {'at': 'popup', 'due': 6000, 'el': 6667, 'act': False, 'opened': False, 'vis': 'hidden'}
exp-6000-allow.txt: {'at': 'popup', 'due': 6000, 'el': 6503, 'act': False, 'opened': True, 'vis': 'hidden'}
```

The timer fired 4561 to 4853 ms after the click, and the activation ended between 4853 and 5485 ms, so a timer
that fired after that end got the tab blocked.


## Proof

Two sets of runs before the review fix (r1) show that the check now passes or fails on abx's tab adoption alone:

- Red: on the tests commit (336af9ae), with no exception, the check failed in 3 of 3 runs, each with the page's tab
  never opened (`r1-verifier/red.txt`): `page's tab opened=False; click exit=0 (2.4s) new tab=False; wait exit=0
  (7.2s) new tab=False`.
- Mutant: with late-tab adoption switched off in abx (`r1-verifier/mutant.diff`), the check failed in 3 of 3 runs
  with the page's tab open (`r1-verifier/mutant.txt`): `page's tab opened=True; click exit=0 (2.4s) new tab=False;
  wait exit=0 (6.6s) new tab=False`.

The pass counts against main are a regression check only. Main failed 2 of 12 runs in the coder's session and 0 of 8
in the verifier's, so 8 or 18 clean branch runs fall within the noise of a 10-15% flake (finding V149-2).

The review fix wave (rvf1) moved the exception to `POPUP_BASE`. Commit 0a1df922 holds that change:

- The check passed in 5 of 5 runs with the page on `POPUP_BASE` (`rvf1-coder/waitpopup.txt`): `page's tab
  opened=True; click exit=0 (2.5s) new tab=False; wait exit=0 (7.2s) new tab=False; next snapshot exit=0 out='ok\nnew
  tab: http://localhost:8795/waitpopup.html?`.
- The self-close checks need the click's user activation again. In `rvf1-coder/mutant.diff`, abx's `click` command
  clicks by script, which gives the page no activation. With that mutant, check 232 failed in 2 of 2 runs on
  the fix commit and passed in 2 of 2 at the r1 head (8d831117), where the exception covered the probe origin
  (`rvf1-coder/mutant-selfclose.txt`). The page's second "Choose seat" click opened its tab only at the r1 head
  (`rvf1-coder/mutant-choose-seat.txt`):

```
== run-20261225-183828 (export of 8d831117 + mutant.diff)
new tab: http://127.0.0.1:8795/selfclose-popup.html
== run-20261225-183852 (export of 0a1df922 + mutant.diff)
url=http://127.0.0.1:8795/selfclose.html title=Seat
```

- Check 231 passed with the mutant on both trees. Its "Choose seat" click follows `type`, whose key presses give the
  page activation (inferred, not measured).
- Without the mutant, the fix commit passed both self-close checks in 2 of 2 runs (`rvf1-coder/selfclose.txt`).
- The unit suite passed on the fix commit: `1209 passed` (`rvf1-coder/unit.txt`).
- After the review fix (b5b6ec71), the rvf1 verifier repeated both proofs. The script-click mutant failed check 232 in
  2 of 2 runs (`rvf1-verifier/mutant-selfclose.txt`). With the exception moved back to `127.0.0.1` while the page
  opens on `localhost`, the check failed in 2 of 2 runs with `page's tab opened=False`, and the branch passed in 2 of 2
  (`rvf1-verifier/waitpopup-red.txt`). The full `t_abx.py` run passed (`rvf1-verifier/integration.txt`):
  `SUMMARY: 308 PASS, 0 FAIL, 23 not exercised, 1623 INFO; exit 0`.

Runs before the review fix (r1), while the branch's exception covered the probe origin:

- Green: the check passed in 10 of 10 runs in each of `r1-coder/green.txt` and `r1-verifier/green.txt`.
- Main against the branch, alternating on one lane: main (53cfd545) passed 7 of 8 and the branch 8 of 8
  (`r1-coder/main-vs-branch.txt`), then main 8 of 8 and the branch 8 of 8 (`r1-verifier/main-vs-branch.txt`). Main's
  failing run logged no `?popup=1` request (`r1-coder/main-fail-headers.txt`: `# GETs with popup=1: 0`).
- The full `t_abx.py` run on the r1 code (d67347d5) passed (`r1-verifier/integration.txt`):
  `SUMMARY: 308 PASS, 0 FAIL, 23 not exercised, 1623 INFO; exit 0`.

## Unproven or not exercised

- The focus and frontmost checks did not run: the screen was locked (`com.apple.loginwindow`) before every run
  (`r1-coder/screen-state.txt`, `r1-verifier/screen-state.txt`, `rvf1-coder/screen-state.txt`,
  `rvf1-verifier/screen-state.txt`), 23 NOT-EXERCISED
  lines in each full run. The diff touches no launch or focus code.
- The verifiers ruled every changed `t_abx.py` line accepted in `DECISIONS.md`: the r1 lines under "Ruling: the #149
  changed lines in stealth-check/t_abx.py", and the review fix's lines under "Ruling: the #149 lines the review fix
  changed in stealth-check/t_abx.py".

## Decisions made without the user

- The throwaway test Chrome allows popups on `http://localhost:<web port>` alone, and the page opens its tab there
  after the click's user activation has ended. Recorded in `DECISIONS.md` under the two #149 headings of the r1 coder
  and the rvf1 coder.

## Gatekeeper

- `gates.txt` holds `gate.py` on every verdict. The last verifier (`rvf1-verifier`) passes. The last reviewer
  (`r2-review`) gives pass-with-fixes, with one should-fix and one nit. The two coder gates fail only on changed test
  lines that the next verifier then ruled accepted.
- The gatekeeper read the full `rvf1-verifier/integration.txt` from the raw folder: `SUMMARY: 308 PASS, 0 FAIL, 23 not
  exercised, 1623 INFO; exit 0`, and all 23 NOT-EXERCISED lines say `screen locked`.
- The gatekeeper fixed the should-fix R2-149-1 (two PR body sentences went stale after the rvf1 verifier's full run
  and ruling) by rewriting the PR body. No code changed.
- `git merge origin/main` was already up to date (53cfd545). The full unit suite then passed: `1209 passed in
  58.33s`, exit 0 (`rebased-tests.txt`).
- Deferred: none.

## Nits

- The check's docstring says Chrome opens this tab "as a popup window". In 4 solo runs on main (3 that passed) and 1
  on the branch, `Browser.getWindowForTarget` gave the page and its tab the same window (`r1-coder/windows.txt`). The
  sentence predates this change, and main and the branch behave the same.
- `t_abx.py` spells out the `/json/list` read inline in many places, and the added `opened` read repeats it (finding
  R149-3). The pattern predates this change.
- The second origin `http://localhost:<web port>` has three spellings in `t_abx.py`: `POPUP_BASE`,
  `check_role_frames`' local `other`, and `check_frames`' inline f-strings (finding R2-149-2). Those checks load
  pages on that origin and so run under the popup exception, though no page there opens a tab by script today.

## Gates

### r1-coder — coder round 1

gate: `{"gate": "fail", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": ["tests-untouched: `git diff 336af9ae -- abx/tests stealth-check/t_abx.py` changes the Preferences line (fix commit b54ccb36), and the tests commit changed 4 docstring lines of check_wait_popup; neither is ruled in DECISIONS.md yet (finding C149-1)"], "not_exercised": ["focus and frontmost checks"], "blocking": 1, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at b54ccb36: 1209 passed | pass | `r1-coder/unit.txt` |
| integration t_abx.py at b54ccb36, ports 9343/8781, screen locked: 308 PASS, 0 FAIL, 23 not exercised (lock-forced), exit 0; the #34 check passed with `page's tab opened=True` | pass | `r1-coder/integration.txt` |
| issue proof, red: on the tests commit 336af9ae (tab at 6 s, no popup exception) check_wait_popup failed in 3 of 3 runs, each with `page's tab opened=False` | pass | `r1-coder/red.txt` |
| issue proof, green: check_wait_popup passed in 10 of 10 runs, screen locked; run on 336af9ae with the fix's t_abx.py change uncommitted, which was then committed unedited as b54ccb36 | pass | `r1-coder/green.txt` |
| main-vs-branch regression run, check_wait_popup alternating: origin/main 53cfd545 passed 7 of 8 (its failing run has no ?popup=1 request, main-fail-headers.txt), the branch at b54ccb36 passed 8 of 8 | pass | `r1-coder/main-vs-branch.txt` |
| issue proof, cause: at 53cfd545 with the popup exception added before launch, a window.open 6 s after the click (activation false) opened in 3 of 3 runs and the #34 sequence passed | pass | `r1-coder/exp-6000-allow.txt` |
| issue proof, cause: at 53cfd545 without the exception, the same window.open was blocked (`opened: False`) in 3 of 3 runs and the #34 sequence failed | pass | `r1-coder/exp-6000-block.txt` |
| tests-untouched: `git diff 336af9ae -- abx/tests stealth-check/t_abx.py` changes the Preferences line (fix commit b54ccb36), and the tests commit changed 4 docstring lines of check_wait_popup; neither is ruled in DECISIONS.md yet (finding C149-1) | fail | `r1-coder/tests-diff.txt` |
| focus and frontmost checks | not-exercised | screen locked (screen-state.txt: com.apple.loginwindow before every run); 23 NOT-EXERCISED lines in integration.txt; the diff touches no launch or focus code |

Findings:
- **C149-1** (blocking) Changed test lines awaiting the verifier's ruling (Severity e). The fix commit changes the Preferences dict line to add `profile.content_settings.exceptions.popups` for BASE; the tests commit changed 4 docstring lines (4 s became 6 s, and the activation and popup-exception reason). The check's condition is unchanged; the tests commit added 2 lines (`opened`) and 1 detail line. — tests-diff.txt

Nits:
- **C149-2** The docstring says Chrome opens this tab as a popup window. In 4 solo runs on main 53cfd545 (3 passed) and 1 on the branch, Browser.getWindowForTarget gave the page and its tab the same windowId. The sentence predates this change, and main and the branch behave the same. — windows.txt

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at d67347d5: 1209 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at d67347d5, lane ports 9345/8785, screen locked, load { 4.02 5.29 6.06 } before: 308 PASS, 0 FAIL, 23 NOT-EXERCISED (all lock-forced), exit 0; the #34 check passed with page's tab opened=True, wait 7.0 s; self-close checks 231/232 passed | pass | `r1-verifier/integration.txt` |
| tests-untouched: from main, 336af9ae changes 2 docstring lines (adds 4) and adds the opened read and detail line; b54ccb36 changes the Preferences line and adds a comment; no merge commits; ruled accepted in DECISIONS.md (Ruling: the #149 changed lines) | pass | `r1-verifier/tests-diff.txt` |
| issue proof, green: check_wait_popup alone on the branch d67347d5 passed 10 of 10 on a locked screen, each with page's tab opened=True, wait 6.8-7.5 s | pass | `r1-verifier/green.txt` |
| issue proof, red: on the tests commit 336af9ae (tab at 6 s, no popup exception) check_wait_popup failed 3 of 3, each with page's tab opened=False: the exception is what opens the tab | pass | `r1-verifier/red.txt` |
| issue proof, the check decides on adoption alone: the branch with late-tab adoption switched off in abx/cli.py (mutant.diff) failed 3 of 3 with page's tab opened=True and no new tab: line in the next snapshot | pass | `r1-verifier/mutant.txt` |
| main-vs-branch regression run, check_wait_popup alternating 8 pairs on one lane: origin/main 53cfd545 passed 8 of 8 (wait 4.8-5.3 s), the branch d67347d5 passed 8 of 8 (wait 6.9-7.3 s) | pass | `r1-verifier/main-vs-branch.txt` |
| focus and frontmost checks | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow before the integration run, and every repeat run logs front=com.apple.loginwindow; the 23 NOT-EXERCISED lines in integration.txt all say screen locked; the diff touches no launch or focus code |

Nits:
- **V149-1** The popup exception covers the whole probe origin. Before it, the self-close page's window.open (checks 231/232) opened only if abx's click gave Chrome user activation, so those checks would also fail if a click stopped granting activation. Now no t_abx.py check depends on activation: check_upload only logs act= in check 150's detail. A click without activation would still show as untrusted in probe.js, so the loss is narrow. — t_abx.py:81 and selfclose.html:6 (onclick window.open); grep of t_abx.py for act= finds only the check 150 detail line (t_abx.py:3728)
- **V149-2** The main-vs-branch rate comparison alone cannot show the fix: main failed 2 of 12 in the coder's session and 0 of 8 in this one, so 8 or 18 clean branch runs sit within noise of a 10-15% flake. The proof rests on the mechanism: a window.open after activation ends is blocked without the exception (red 3 of 3, opened=False) and opens with it (19 of 19 branch runs here, opened=True), and the mutant shows the check still fails when adoption breaks. REPORT.md could say this, so a reader does not take 8 of 8 vs 7 of 8 as the evidence. — main-vs-branch.txt; red.txt; green.txt; mutant.txt

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 2, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests-untouched diff at b9200621 against merge-base 53cfd545 (no merge commits; origin/main has not moved): the only test lines changed are the check_wait_popup docstring, the added opened read and detail line, and the Preferences line plus its comment, the lines ruled accepted in DECISIONS.md (Ruling: the #149 changed lines); no file under abx/ changed, so no CDP method or allowlist change | pass | `r1-review/tests-diff.txt` |

Findings:
- **R149-1** (should-fix) The popup exception covers the whole probe origin, so no t_abx.py check now depends on abx's click giving the page user activation. Before this PR, selfclose.html's `onclick=window.open(...)` opened its tab (checks 231/232) only if the click carried activation, and that page loads no probe.js, so nothing else on it asserts a trusted click. With the exception, a window.open with activation false opens anyway (exp-6000-allow: 'act': False, 'opened': True). The only other activation reading, check 150's act=, is taken at the upload `change` event, reads False on a passing run and is not asserted. If abx's click ever stopped granting activation, popups on real sites (sign-in and payment windows) would be blocked while the suite stays green. Before the PR, checks 231/232 would have failed in that case (inferred, not run). — t_abx.py:81 (`{f"{BASE},*": {"setting": 1}}`); selfclose.html:6; ../r1-coder/exp-6000-allow.txt (`'act': False, 'opened': True`); raw ../r1-verifier/integration.txt:295 (`downEl=plain sinceDown=2852ms act=False`); server.py:20 binds 127.0.0.1 only
- **R149-2** (should-fix) REPORT.md's 'Unproven or not exercised' section and the PR body still say the changed t_abx.py lines need the verifier's ruling, but DECISIONS.md now holds that ruling (accepted). REPORT.md's Gates section lists only r1-coder, so the verifier's mutant proof (adoption switched off fails the check 3 of 3 with the tab open) and its 8 of 8 main run appear nowhere in the report. A cold reader of the merge report sees an open item that is closed and misses the strongest proof. — REPORT.md:58-59 (`need the verifier's ruling in DECISIONS.md (finding C149-1 ...)`); r1-review/pr-body.txt:29 (`Open for the verifier: ... need a ruling in DECISIONS.md.`); DECISIONS.md '## Ruling: the #149 changed lines' (`Ruling: accepted.`); ../r1-verifier/mutant.txt

Nits:
- **R149-3** The added `opened` read repeats the inline `json.loads(DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=5).read())` that t_abx.py already spells out at 911, 922, 982, 1005, 1019, 1047, 1279 and 1313. A `page_targets()` helper would make each a one-line read. The pattern predates this PR. — 

### rvf1-coder — coder (review fix wave 1) round 1

gate: `{"gate": "fail", "stage": "06-code", "round": 1, "role": "coder (review fix wave 1)", "failed_checks": ["tests-untouched: commit 0a1df922 adds the POPUP_BASE line and changes six t_abx.py lines (the Preferences line and its comment, one check_wait_popup docstring line, its open, want and opened lines); no merge commits; not yet ruled in DECISIONS.md (finding C149-3)"], "not_exercised": ["integration t_abx.py (full run) at 0a1df922"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 0a1df922: 1209 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| issue proof, green at 0a1df922: check_wait_popup with the page on POPUP_BASE (http://localhost:8795) passed 5 of 5 on a locked screen, each with page's tab opened=True and `new tab: http://localhost:8795/waitpopup.html?popup=1` in the next snapshot, wait 6.9-7.2 s | pass | `rvf1-coder/waitpopup.txt` |
| tests-untouched: commit 0a1df922 adds the POPUP_BASE line and changes six t_abx.py lines (the Preferences line and its comment, one check_wait_popup docstring line, its open, want and opened lines); no merge commits; not yet ruled in DECISIONS.md (finding C149-3) | fail | `rvf1-coder/tests-diff.txt` |
| integration t_abx.py (full run) at 0a1df922 | not-exercised | this wave's brief leaves the full run to the rvf1 verifier that follows it; check_wait_popup and check_self_close ran alone (waitpopup.txt, selfclose.txt) |

Findings:
- **C149-3** (blocking) Changed test lines awaiting the rvf1 verifier's ruling. Commit 0a1df922 adds `POPUP_BASE = f"http://localhost:{WEB_PORT}"`, moves the popup exception from BASE to POPUP_BASE (and rewrites its comment), and has check_wait_popup open waitpopup.html on POPUP_BASE and build `want` and `opened` from it; one docstring line names POPUP_BASE. The check's condition is the same expression as before. — tests-diff.txt

### rvf1-verifier — verifier (after review fix wave 1) round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier (after review fix wave 1)", "failed_checks": [], "not_exercised": ["focus and frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at b5b6ec71: 1209 passed, exit 0 (run twice, 58.37 s and 58.36 s; wall clock 18:48:54-18:49:52 confirms the second was a real run) | pass | `rvf1-verifier/unit.txt` |
| integration t_abx.py (full run) at b5b6ec71, ports 9340/8771, screen locked, load { 10.92 7.28 6.68 } before: 308 PASS, 0 FAIL, 23 not exercised (all 23 say screen locked), exit 0; the #34 check passed with the page on http://localhost:8771 and page's tab opened=True, wait 6.9 s (line 242); self-close checks passed (lines 277-278) | pass | `rvf1-verifier/integration.txt` |
| tests-untouched: no merge commits; the branch's own test-file commits are b54ccb36 (ruled accepted by the r1 verifier) and 0a1df922 (adds POPUP_BASE, changes six lines, removes none); b5b6ec71 changes no code or test file; no abx file differs from origin/main 53cfd545; 0a1df922's lines ruled accepted in DECISIONS.md ('Ruling: the #149 lines the review fix changed') | pass | `rvf1-verifier/tests-diff.txt` |
| issue proof at b5b6ec71: check_wait_popup passed 2 of 2 alternating with a tree whose popup exception sits on BASE while the page opens on localhost, which failed 2 of 2 with page's tab opened=False; the localhost exception is what opens the late tab | pass | `rvf1-verifier/waitpopup-red.txt` |
| focus and frontmost checks | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow before the integration run, and every repeat run logs front=com.apple.loginwindow; the 23 NOT EXERCISED lines in integration.txt all say screen locked; the diff touches no launch or focus code |

Nits:
- **VF149-1** R149-1 is fixed. The popup exception covers http://localhost:<web port> alone, and pages on 127.0.0.1 keep Chrome's popup blocking. With abx's click made a script click (rvf1-coder/mutant.diff) on b5b6ec71, self-close check 232 failed 2 of 2 and the second 'Choose seat' click opened no tab (`url=http://127.0.0.1:8781/selfclose.html title=Seat`); the head without the mutant passed it 2 of 2 and that click printed `new tab: http://127.0.0.1:8781/selfclose-popup.html`. No other probe page opens a tab on the localhost origin (grep of www/ for window.open and _blank; check_frames and check_role_frames only load frames there). Check 231 still passes with the mutant, as the coder reported. — mutant-selfclose.txt; mutant-choose-seat.txt; trees.diff
- **VF149-2** R149-2 is fixed. REPORT.md's Proof section names r1-verifier/red.txt and r1-verifier/mutant.txt, the stale r1 ruling line is gone, the tables include r1-verifier, r1-review and rvf1-coder, and the PR body has no 'Open for the verifier' line. Two PR body lines go stale with this round: Blast Radius says no full run has been made since the exception moved to localhost, and Verification says the localhost change needs the next verifier's ruling. This round adds the full run and the ruling; the gatekeeper updates the PR body. REPORT.md's matching lines are updated in this commit. — ../REPORT.md; gh pr view 479 body ('No full run has been made since the exception moved to `localhost`.', 'The `localhost` change needs the next verifier's ruling.')

### r2-review — code-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests-untouched at c9293a98: no merge commits and origin/main has not moved; the branch's own changed test lines after the tests commit are b54ccb36 (Preferences line and comment) and 0a1df922 (POPUP_BASE line, Preferences line and comment, one docstring line, the open/want/opened lines), each covered by an accepted ruling in DECISIONS.md ('Ruling: the #149 changed lines' and 'Ruling: the #149 lines the review fix changed'); no file under abx/ differs from origin/main, so no CDP method or allowlist change | pass | `r2-review/tests-diff.txt` |

Findings:
- **R2-149-1** (should-fix) Two PR body sentences are false at this head. 'No full run has been made since the exception moved to `localhost`.' The rvf1 verifier's full run at b5b6ec71 (code identical to HEAD) passed: 308 PASS, 0 FAIL. 'The `localhost` change needs the next verifier's ruling.' DECISIONS.md holds that ruling, accepted. The squash commit's PR is what the user reviews after merge, so it would show an open item that is closed and hide the full-run proof. REPORT.md already has the current text. This is nit VF149-2 left for the gatekeeper and still open. — pr-body.txt:27 and :38; raw ../rvf1-verifier/integration.txt (`SUMMARY: 308 PASS, 0 FAIL, 23 not exercised, 1623 INFO; exit 0`, #34 line 242 with `http://localhost:8771`); DECISIONS.md '## Ruling: the #149 lines the review fix changed in stealth-check/t_abx.py' (`Ruling: accepted.`)

Nits:
- **R2-149-2** The same origin, http://localhost:<web port>, now has three spellings: POPUP_BASE, check_role_frames' local `other`, and check_frames' inline f-strings. Those checks also load pages from it, so they run under the popup exception too. None of them opens a tab by script today (grep of www/), so nothing changes, but the name POPUP_BASE says the origin exists for popups. A later check that loads a page on localhost and expects Chrome's popup blocking would get the exception. — t_abx.py:55 `POPUP_BASE = f"http://localhost:{WEB_PORT}"`; t_abx.py:3301 `other = f"http://localhost:{WEB_PORT}"`; t_abx.py:3197 `abx("open", f"http://localhost:{WEB_PORT}/page2.html?tag=framesprev")`
