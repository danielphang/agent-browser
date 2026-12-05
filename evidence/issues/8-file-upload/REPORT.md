# #8 File upload (`abx upload <ref> <file>...`): report

**Outcome: merged by the gatekeeper (burn-down loop 4, 2026-12-05) under the merge rule.** The last verifier
(`rvf2-verifier/`) and the last reviewer (`r3-review/`) both gate `pass`, with no blocking or should-fix finding
and no failed check. The reviewer read the whole diff at `24b26ab`, and everything after it is evidence only. The
unit suite is green on the branch with `origin/main` (`b2feab3`) merged in (`rebased-tests.txt`, 494 passed). Every
removed test line is ruled in DECISIONS.md D-8 (`gk-loop4/test-change-rule.txt`). Gate output for every verdict:
`gates.txt`. Older verdicts that failed (r1–r4 verifier) were superseded by later fix waves and re-checks.

## What changed (branch `issue/8-file-upload`)
- `abx/abx/cli.py`: new `upload` subcommand (`cmd_upload`). abx clicks the ref with a human click while
  `Page.setInterceptFileChooserDialog` is on. When Chrome sends `Page.fileChooserOpened`, abx waits 1–3 s, then sets
  the files with `DOM.setFileInputFiles` on the input Chrome names, in the ref's frame. abx refuses when no chooser
  opens, when two or more files go into a single-file input, when the input is a folder (webkitdirectory) input, and
  when the ref is in a cross-site iframe or in any frame nested inside one (R2-1). A missing file is a usage error
  (exit 2). Page stays enabled (#11), so a dialog the page opens during or after the upload is answered.
- `abx/abx/cdp.py`: `CDP.event()` waits for an event (one already read, or the next one). `send()` and `event()`
  share one read loop (`_read_until`). In it, only time spent waiting for Chrome counts toward the timeout, so a
  dialog handler's human pause is never cut off (R1-1).
- `abx/abx/page.py`: `Tab.event`, and `file_ok` for `upload` only:
  - A file input's own opacity does not hide it. An ancestor's opacity still does (V3-2).
  - A hit inside a file input counts as the target only when the ref is not itself a file input (V3-1).
  - A ref inside a `<label>` accepts only the label's own input (R1-2).
- Allowlist: `Page.setInterceptFileChooserDialog`, `DOM.setFileInputFiles` and the event `Page.fileChooserOpened`.
  `Page.enable` comes from #11, and `Page.disable` is not used. All of this is recorded in DECISIONS.md D-8 and
  TELLS.md C18.
- Docs: `skills/browser/SKILL.md`, README.md, DESIGN-abx.md.
- Tests: `abx/tests/test_upload.py`, `test_cdp.py`, `test_allowlist.py`. Integration: `stealth-check/t_upload.py`
  with `stealth-check/www/upload.html`. The final reviewer (`r3-review/`) read the whole diff at `24b26ab`; later
  commits add evidence only (`gk-loop4/focus-launch-and-post-review-diff.txt`).


## Proof (Done-when)
| check | result | evidence file |
|---|---|---|
| issue proof, independent verifier on final code: t_upload.py on a throwaway Chrome (9339). The page received resume.txt (name, size 22, contents) after a human click, with trusted click → input → change on the input (49 moves) and a clean probe. Both overlay refs work, refusals deliver nothing, V3-1, V3-2 and R1-2 are refused, and a dialog after the upload is answered | 28/28 PASS | `rvf2-verifier/integration-upload.txt`, `rvf2-verifier/t_upload-run/` |
| full t_abx.py regression (9335) on final code | 103 PASS, 0 FAIL, 3 not exercised (screen locked) | `rvf2-verifier/integration-t_abx.txt` |
| unit suite, macOS, after `git merge origin/main` (gatekeeper) | 494 passed | `rebased-tests.txt` |
| main vs branch on the same pages (b2feab3 vs ef7fd01): click cases identical, same-site iframe upload works, cross-site refused before any click; main does better on no case | pass | `rvf2-verifier/regression-main-vs-branch.txt` |
| R2-1: a ref in a same-site frame inside a cross-site iframe. Branch refuses in 0.2 s with no page event. The pre-fix commit clicks (trusted click + cancel), then says `no file chooser opened` | pass | `rvf2-verifier/R2-1-e2e-branch-prefix-main.txt`, `rvf2-verifier/R2-1-unit-red-green.txt` |
| tests not weakened: main's tests unchanged; the branch's removed lines (9d5954d, 54c0171, merge ebe3997) are each ruled in D-8 | pass | `gk-loop4/test-change-rule.txt`, `rvf2-verifier/test-diff.txt` |
| no new CDP method off the allowlist; the three new names are in D-8 and TELLS C18 | pass | `rebased-tests.txt` (test_allowlist), `r3-review/verdict.json` |

Gatekeeper spot-check: `rvf2-verifier/integration-upload.txt` ends `28/28 passed … exit=0`,
`integration-t_abx.txt` ends `103 PASS, 0 FAIL, 3 not exercised`, `R2-1-e2e-branch-prefix-main.txt` shows the
branch refusal and the pre-fix click + cancel, and `r3-review/test-diff.txt` shows 0 lines of main's tests changed.

## Unproven / not-exercised
- Focus: whether the frontmost app stays the same during an upload, and t_abx's 3 focus checks. The screen was
  locked (`rvf2-verifier/screen-state*.txt`: `com.apple.loginwindow`), so these are not-exercised, not pass. The
  diff does not touch `chrome.py` or the `restore_front` flow in `cli.py`. `upload` runs through the existing
  `act()` (`gk-loop4/focus-launch-and-post-review-diff.txt`).
- Residual tells (TELLS C18):
  - No window blur or focus around the choice, while a real file sheet probably takes focus.
  - A refused upload after the chooser opened leaves a trusted click with no `cancel` (R3-3, #162).
- Iframe uploads are proven end to end only by scripts under `evidence/` and are not in `t_upload.py` (#161).

## Deferred (follow-up issues)
- **#161**: RVF2-V1, add the same-site iframe, cross-site iframe and nested-in-cross-site cases to `t_upload.py`.
- **#162**: R3-4, `Page.fileChooserOpened.backendNodeId` is optional per the protocol
  (`gk-loop4/R3-4-protocol-fileChooserOpened.txt`), so a chooser not opened by an input would give a generic
  KeyError error. Also R3-3 (refuse before the click when the ref is the input), R3-1 (t_upload comment) and
  R3-2 (D-8 "New CDP surface" bullet wording).
- **#152**: R2-3, the cover is named `#document-fragment` when the cover is a file input (pre-existing on main).
- Not filed, nits only: R2-4 (unbounded `CDP.events`; one process per command), R1-5 (`hidden()` passes `fileOk`
  only when true), RVF1-V2 (a label with no control accepts any file input over it, by design), RVF2-V2 (cover
  naming noise, same as #152). Earlier rounds: an `accept=` mismatch is set with no warning, and folder inputs are
  refused rather than supported (#67 and #68, closed).
- R3-5 (stale REPORT.md and PR body) is fixed by this report.

## Decisions made without the user
- D-8: the upload flow is a click with the chooser intercepted, then `DOM.setFileInputFiles`. Setting the files
  with no click was rejected.
- For `upload` only, a transparent file input counts as visible and clickable. A file input under another one, a
  label under a foreign file input, and an input in a transparent section are refused.
- Folder inputs and refs in, or nested inside, cross-site iframes are refused.
- R1-2 uses the stricter fix, which refuses before any click, rather than naming the receiving input.
- Loop 4: force-push is not allowed, so the branch was updated by merging main into the pushed PR, and the loop-3
  commits were cherry-picked from the unpushed rebase (tag `loop3-rebased-8`; `rvf2-coder/branch-state.txt`).
- Gatekeeper loop 4: merged with 7 nits open (filed as #161 and #162, or listed above) and the focus checks
  not-exercised. Undo: revert the squash commit on main.

## Verdict tables (generated by report.py)

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-8-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus: frontmost app unchanged by upload", "full integration stealth-check/t_abx.py (regression for the CDP.send event-keeping change)"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red run on the tests commit 552fead: 9 new tests fail (no upload subcommand, no CDP.event, no cmd_upload) | pass | `r1-coder/red.txt` |
| spike: Page.setInterceptFileChooserDialog without Page.enable sends no Page.fileChooserOpened | pass | `r1-coder/spike-intercept.txt` |
| spike: with Page.enable the event names the input (backendNodeId, mode) | pass | `r1-coder/spike-intercept-2.txt` |
| spike: DOM.setFileInputFiles alone = trusted change with no mousedown and no user activation (rejected approach) | pass | `r1-coder/spike-probe.jsonl` |
| unit suite: 204 passed | pass | `r1-coder/unit.txt` |
| integration t_upload.py: 16/16 (file received with exact name/size/contents; button->hidden multiple input; trusted click->input->change; clean probe; refusals) | pass | `r1-coder/integration-upload.txt` |
| screenshot after upload shows `chosen: resume.txt` | pass | `r1-coder/upload-run/after-upload.png` |
| focus: frontmost app unchanged by upload | not-exercised | screen locked (frontmost com.apple.loginwindow); see integration-upload.txt INFO line |
| full integration stealth-check/t_abx.py (regression for the CDP.send event-keeping change) | not-exercised | lane constraint: only lane A runs t_abx.py (port 9335); this coder ran t_upload.py on 9339 instead |
| tests changed after the tests commit | pass | `r1-coder/test-diff.txt` |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-8-verify", "round": 1, "role": "verifier", "failed_checks": ["V7b webkitdirectory input: abx reports success but page gets trusted `cancel`, no change, no file [see extra-run.txt (CASE V7b + V4-8 page events: {ty:cancel, el:dir}); extra/run/probe.jsonl]"], "not_exercised": ["focus: frontmost app unchanged by upload", "full integration stealth-check/t_abx.py (regression for CDP.send now keeping events)", "residual tells with a real native dialog (window blur/focus, user-activation consumption)"], "blocking": 0, "should_fix": 1, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite re-run: 204 passed | pass | `r1-verifier/unit.txt` |
| tests-untouched diff vs tests commit 552fead: only CONTRACT.md row + one ALLOW entry (event name Page.fileChooserOpened) added, nothing removed/loosened | pass | `r1-verifier/test-diff.txt` |
| integration t_upload.py re-run on throwaway Chrome 9339: 16/16 (page receives exact name/size/contents; trusted click->input->change; button->hidden multiple input; refusals; probe cdpEver/untrusted/globals clean on the plain-input flow) | pass | `r1-verifier/integration-upload.txt` |
| screenshot after upload shows `chosen: resume.txt` and `resume.txt` in the input | pass | `r1-verifier/t_upload-run/after-upload.png` |
| V1 refused (two files into single input) then retry on same page load: chooser opens again, file lands, no dangling chooser [see extra-run.txt (CASE V1); extra/run/transcript.txt] | pass | `r1-verifier/extra-run.txt` |
| V2 upload twice into the same input: both land, probe clean (cdpEver false, untrustedInput false) [see extra-run.txt (CASE V2)] | pass | `r1-verifier/extra-run.txt` |
| V3 no-chooser refusal then real upload on same page load: no stale event, file lands [see extra-run.txt (CASE V3)] | pass | `r1-verifier/extra-run.txt` |
| V5 <label for> styled opener of a display:none input: file lands, mousedown on LABEL [see extra-run.txt (CASE V5, V4-8 page events)] | pass | `r1-verifier/extra-run.txt` |
| V6 async opener (page calls input.click() 800 ms after the click): file lands [see extra-run.txt (CASE V6, V4-8 page events)] | pass | `r1-verifier/extra-run.txt` |
| V7b webkitdirectory input: abx reports success but page gets trusted `cancel`, no change, no file [see extra-run.txt (CASE V7b + V4-8 page events: {ty:cancel, el:dir}); extra/run/probe.jsonl] | fail | `r1-verifier/extra-run.txt` |
| V9 ordinary click after the upload commands still works [see extra-run.txt (CASE V9)] | pass | `r1-verifier/extra-run.txt` |
| focus: frontmost app unchanged by upload | not-exercised | screen locked: frontmost com.apple.loginwindow (integration-upload.txt INFO line) |
| full integration stealth-check/t_abx.py (regression for CDP.send now keeping events) | not-exercised | lane rule: only lane A runs t_abx.py on 9335; this verifier is not lane A |
| residual tells with a real native dialog (window blur/focus, user-activation consumption) | not-exercised | needs an unintercepted native file sheet on an unlocked screen; screen locked |

Findings:
- **V-1** (should-fix) On an <input type=file webkitdirectory>, `abx upload <ref> a.txt` exits 0 and prints `uploaded: a.txt`, but the page receives a trusted `cancel` event and no input/change and no file. abx never checks that the files landed, so the agent is told an upload happened that did not (and a directory argument is refused by file_arg, so folder inputs cannot be served at all). If it ships, an agent proceeds to submit a form with no attachment. — extra-run.txt CASE V7b (exit 0, `uploaded: a.txt`) and CASE V4-8 page events ({ty: cancel, el: dir, tr: true}, no change for dir); page extra/upload2.html; script extra/verify8.py

### r2-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-8-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["focus: frontmost app unchanged by upload", "full integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V-1 red: new unit test test_upload_into_a_folder_input_is_refused fails without the cli.py fix (false ok) | pass | `r2-coder/red-folder.txt` |
| V-1 fixed on real Chrome: verifier's verify8.py rerun, CASE V7b now exit 1 `this input takes a folder`, no `uploaded:`; other cases unchanged | pass | `r2-coder/verify8-rerun.txt` |
| integration t_upload.py: 17/17 incl. new folder-input refusal and no file delivered to #dir; plain-input probe clean | pass | `r2-coder/integration-upload.txt` |
| unit suite: 205 passed | pass | `r2-coder/unit.txt` |
| test changes this round (fake answers the isolated-world call; one new test; docstring C16/t_upload.py; integration folder case). No assertion removed or loosened | pass | `r2-coder/test-diff-r2.txt` |
| focus: frontmost app unchanged by upload | not-exercised | screen locked (frontmost com.apple.loginwindow); see integration-upload.txt INFO line |
| full integration stealth-check/t_abx.py | not-exercised | lane constraint: only lane A runs t_abx.py; this coder ran t_upload.py on 9339 and verify8.py on 9341 |

### r2-verifier — verifier round 2

gate: `{"gate": "fail", "stage": "issue-8-verify", "round": 2, "role": "verifier", "failed_checks": ["R1 transparent <input type=file> laid over a styled button (opacity:0 overlay): upload via the button ref and via the input ref both refused [extra-run.txt CASE R1]"], "not_exercised": ["full integration stealth-check/t_abx.py (port 9335)", "focus: frontmost app unchanged by upload", "residual tells with a real native dialog (window blur/focus, cancel on dismissal)"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite re-run: 205 passed | pass | `r2-verifier/unit.txt` |
| tests-untouched diff vs tests commit 552fead: CONTRACT.md row, one ALLOW entry (event name), test_upload.py FakeCDP answers the isolated-world calls + one new folder test + docstring fix; no assertion removed or loosened | pass | `r2-verifier/test-diff.txt` |
| integration t_upload.py on throwaway Chrome 9339: 17/17 (page receives exact name/size/contents; trusted click->input->change; hidden multiple input via button; refusals incl. webkitdirectory now exit 1 with no `uploaded:`; probe webdriver/cdpNow/cdpEver/untrustedInput/globals clean) | pass | `r2-verifier/integration-upload.txt` |
| screenshot after upload shows `resume.txt` in the input and `chosen: resume.txt` | pass | `r2-verifier/t_upload-run/after-upload.png` |
| r1 V-1 re-check: folder input refused (exit 1 `takes a folder`), page gets click only, no change; a plain upload on the SAME page load right after still lands (orphaned intercepted chooser does not block) [extra-run.txt CASE R7, R1-R7 page events] | pass | `r2-verifier/extra-run.txt` |
| R3 opener using input.showPicker(): file lands, trusted input/change [extra-run.txt CASE R3] | pass | `r2-verifier/extra-run.txt` |
| R4 disabled file input: exit 1 `no file chooser opened` [extra-run.txt CASE R4] | pass | `r2-verifier/extra-run.txt` |
| R5 change handler submits the form: exit 0, `uploaded: a.txt`, url= reports the navigated page [extra-run.txt CASE R5] | pass | `r2-verifier/extra-run.txt` |
| R6 relative file path from another cwd resolves and lands [extra-run.txt CASE R7 plain] | pass | `r2-verifier/extra-run.txt` |
| R2 widget replaces its input 300 ms after the click: file goes to the original (now detached) input, as a real chooser would; exit 0 [extra-run.txt CASE R2] — same as human behaviour, not a defect | pass | `r2-verifier/extra-run.txt` |
| R1 transparent <input type=file> laid over a styled button (opacity:0 overlay): upload via the button ref and via the input ref both refused [extra-run.txt CASE R1] | fail | `r2-verifier/extra-run.txt` |
| regression smoke for CDP.send now buffering events: snapshot/type/press/scroll/click(new tab)/screenshot/wait all exit 0 on index.html; back exit 1 is correct (link opened a new tab); probe clean [extra-run.txt CASE REG*] | pass | `r2-verifier/extra-run.txt` |
| full integration stealth-check/t_abx.py (port 9335) | not-exercised | lane constraint: only lane A runs t_abx.py and other issue worktrees are active; replaced by the REG smoke in extra-run.txt |
| focus: frontmost app unchanged by upload | not-exercised | screen locked (frontmost com.apple.loginwindow), see INFO line in integration-upload.txt |
| residual tells with a real native dialog (window blur/focus, cancel on dismissal) | not-exercised | needs a real dialog on an unlocked screen; documented as residual in TELLS C16 |

Findings:
- **V2-1** (should-fix) The very common upload widget where a transparent <input type=file> (opacity:0) is laid over a styled button cannot be served: `abx upload <button ref>` exits 1 `not clickable (covered by input)` and `abx upload <input ref>` exits 1 `not clickable (hidden)`. A person clicking the visible button clicks the input and gets the dialog. SKILL.md tells the agent the ref may be the input or the button that opens it, so the agent is stuck with both candidates refused. — extra-run.txt CASE R1 (both exit 1); page extra/upload3.html section 1; screenshot extra/run/r1-overlay-button-refused.png (button visible); script extra/verify8r2.py

### r3-coder — coder round 3

gate: `{"gate": "pass", "stage": "issue-8-code", "round": 3, "role": "coder", "failed_checks": [], "not_exercised": ["focus: frontmost app unchanged by upload", "full integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V2-1 reproduced first: new overlay case in t_upload.py (opacity:0 input over a button, both refs) red before the fix: `not clickable (covered by #document-fragment)` for the button (hit lands in the input's UA shadow; same refusal as the verifier's `covered by input`) and `not clickable (hidden)` for the input. The 21st FAIL (`a later click`) in this run was my test-ordering bug (overlay section reopened the page before the stale-ref click), fixed by moving the overlay section last | pass | `r3-coder/red-overlay.txt` |
| V2-1 fixed: t_upload.py 21/21 on throwaway Chrome 9339; both overlay refs exit 0 `uploaded: resume.txt`, page sees trusted click -> input -> change on #overlay with the file; off-screen honeypot still refused `not clickable (off-screen)`; all earlier cases unchanged | pass | `r3-coder/integration-upload.txt` |
| verifier's own repro verify8r2.py rerun: CASE R1 button and input refs now exit 0 `uploaded: a.txt`; R2-R7 unchanged (folder still refused, plain upload after it lands) | pass | `r3-coder/verify8r2-rerun.txt` |
| unit suite: 205 passed (no test edited; click_ref(ref) signature kept so test_upload.py's stub still fits) | pass | `r3-coder/unit.txt` |
| test changes this round are additions only: overlay widget in upload.html, section 5 in t_upload.py; no assertion removed or loosened | pass | `r3-coder/test-diff-r3.txt` |
| focus: frontmost app unchanged by upload | not-exercised | screen locked (frontmost com.apple.loginwindow); see INFO line in integration-upload.txt |
| full integration stealth-check/t_abx.py | not-exercised | lane constraint: only lane A runs t_abx.py; `click` path is unchanged (file_ok is false unless the command is upload) and the unit suite covers it |

### r3-verifier — verifier round 3

gate: `{"gate": "fail", "stage": "issue-8-verify", "round": 3, "role": "verifier", "failed_checks": ["upload on a visible file input that has another transparent file input laid over it: file lands in the overlaying #decoy, not the ref, and abx says `uploaded: a.txt` with no hint [CASE E]"], "not_exercised": ["full integration stealth-check/t_abx.py (port 9335)", "focus: frontmost app unchanged by upload"], "blocking": 0, "should_fix": 1, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite re-run: 205 passed | pass | `r3-verifier/unit.txt` |
| tests-untouched diff vs tests commit 552fead: abx/tests changes are the r1/r2 ones already reviewed (allowlist event entry, FakeCDP isolated-world answers, one added test, docstring); r3 round (9d5954d..HEAD) touches no abx/tests or t_abx.py; t_upload.py has no removed assertion lines | pass | `r3-verifier/test-diff.txt` |
| integration t_upload.py on throwaway Chrome 9339: 21 PASS / 0 FAIL, incl. new overlay case for both refs (trusted click->input->change on #overlay with resume.txt), off-screen honeypot still refused, folder refused, probe clean | pass | `r3-verifier/integration-upload.txt` |
| screenshot after plain upload shows resume.txt in the input and `chosen: resume.txt` | pass | `r3-verifier/t_upload-run/after-upload.png` |
| V2-1 re-check on my own page: overlay button ref -> exit 0 `uploaded: a.txt`, page sees trusted click/input/change on #overlay with a.txt; probe clean [CASE A] | pass | `r3-verifier/extra-run.txt` |
| overlay at opacity 0.05 (below old 0.1 threshold) via button: lands on #faint [CASE B] | pass | `r3-verifier/extra-run.txt` |
| regression: `click` (not upload) still refuses the overlay button (covered by input) and the transparent input (hidden), page gets no events; `click` on a file input in an opacity:0 section still refused [CASE K1, K2, D click] | pass | `r3-verifier/extra-run.txt` |
| upload on a visible file input that has another transparent file input laid over it: file lands in the overlaying #decoy, not the ref, and abx says `uploaded: a.txt` with no hint [CASE E] | fail | `r3-verifier/extra-run.txt` |
| full integration stealth-check/t_abx.py (port 9335) | not-exercised | lane constraint: only lane A runs t_abx.py; click path regression covered by CASE K1/K2/D-click and t_upload `a later click works normally` |
| focus: frontmost app unchanged by upload | not-exercised | screen locked (INFO line in integration-upload.txt) |

Findings:
- **V3-1** (should-fix) New in r3: with file_ok, a hit inside ANY file input counts as not covering the ref. When the ref is itself a visible <input type=file> and a different transparent file input lies over it, upload exits 0 `uploaded: a.txt` but the page's change fires on #decoy, not on the ref; #target stays empty. Before r3 this was refused (`covered by input`). The agent is told it succeeded on the input it chose. — extra-run.txt CASE E (exit 0) and `E page events` (click/input/change all on `decoy`); page extra/upload4.html section E; script extra/verify8r3.py

### r4-verifier — verifier round 4

gate: `{"gate": "fail", "stage": "issue-8-verify", "round": 4, "role": "verifier", "failed_checks": [], "not_exercised": ["full integration stealth-check/t_abx.py (port 9335)", "focus: frontmost app unchanged by upload"], "blocking": 1, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| fix-wave state: no round-4 coder commit exists; origin/issue/8-file-upload == HEAD == 818faf0 and abx/ + stealth-check/ are byte-identical to r3's 832740c (empty diff), so V3-1 was not addressed | pass | `r4-verifier/fix-wave-state.txt` |
| unit suite re-run on 818faf0: 205 passed, exit 0 | pass | `r4-verifier/unit.txt` |
| tests-untouched diff vs tests commit 552fead: only additions plus the test_upload.py docstring and FakeCDP changes from r1/r2; no assertion removed or loosened; those changed lines ruled in DECISIONS.md D-8 this round | pass | `r4-verifier/test-diff.txt` |
| issue proof stealth-check/t_upload.py on throwaway Chrome 9339: 21 PASS / 0 FAIL, exit 0 (plain input name/size/contents, hidden-input button two files, human click then trusted input/change, clean probe, refusals) | pass | `r4-verifier/integration-upload.txt` |
| main-vs-branch regression, same script and page (verify8r3.py + upload4.html, port 9345/8795): `click` cases K1 (covered by input), K2 (hidden), D-click (hidden) give the same refusal and no page events on main 1ec5375 and on the branch; main has no `upload` command (exit 2), so main does not do better than the branch on any shared case | pass | `r4-verifier/main-repro.txt` |
| full integration stealth-check/t_abx.py (port 9335) | not-exercised | no browser-behaviour change since r3 (fix-wave-state.txt: empty diff of abx/ and stealth-check/), and lane constraint (only lane A runs t_abx.py); click-path regression covered by main-repro.txt vs branch-repro.txt K1/K2/D-click |
| focus: frontmost app unchanged by upload | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration-upload.txt INFO `NOT EXERCISED: screen locked` |

Findings:
- **V3-1** (blocking) Still open (no fix wave landed). Upload on a visible <input type=file> ref with another transparent file input (#decoy) laid over it exits 0 `uploaded: a.txt`, but the page's trusted click/input/change all fire on #decoy and the ref stays empty. Reclassified from should-fix to blocking: SKILL.md Severity (b), abx reports success for something that happened to a different element. — branch-repro.txt `CASE E` (exit 0, `ok uploaded: a.txt`) and `CASE E page events` (click/input/change on `decoy`, files [a.txt]); raw run extra/branch-run/; page extra/upload4.html section E

### c2-coder — coder (c2, fresh; burn-down loop 3 carry-over) round 5

gate: `{"gate": "pass", "stage": "issue-8-code", "round": 5, "role": "coder (c2, fresh; burn-down loop 3 carry-over)", "failed_checks": [], "not_exercised": ["tests-untouched diff vs tests commit 5937e99: changed lines listed in DECISIONS.md D-8 c2 bullet, awaiting the verifier's ruling (coder does not rule)", "focus: frontmost app unchanged by upload / t_abx focus checks", "upload through a same-site / cross-site iframe on a real page"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| rebased onto origin/main 9260b74: code commits r1-r3 squashed to e5b2dff and replayed by hand over #9/#11/#66/#42/#2; branch = tests 5937e99, port e5b2dff, evidence f43bce2, then the c2 fix commit | pass | `c2-coder/rebase-state.txt` |
| unit suite on the rebased branch (macOS): 491 passed, exit 0 | pass | `c2-coder/unit.txt` |
| issue proof stealth-check/t_upload.py on throwaway Chrome 9339: 26/26 PASS, exit 0 (incl. new case 6 V3-1/V3-2 refusals and case 7 dialog after upload) | pass | `c2-coder/integration-upload.txt` |
| red run: same c2 t_upload.py/upload.html against the rebased r3 port e5b2dff: 21/26, the 5 new checks FAIL (V3-1 file lands in #decoy with `ok`; V3-2 #ghost filled; dialog after upload hangs abx `page not responding`) | pass | `c2-coder/red-port.txt` |
| full integration stealth-check/t_abx.py (port 9335) on the branch: 98 PASS, 0 FAIL, 3 not exercised (screen locked), exit 0 | pass | `c2-coder/integration-t_abx.txt` |
| tests-untouched diff vs tests commit 5937e99: changed lines listed in DECISIONS.md D-8 c2 bullet, awaiting the verifier's ruling (coder does not rule) | not-exercised | test-diff.txt; ruling belongs to the next verifier per SKILL.md test-change rule |
| focus: frontmost app unchanged by upload / t_abx focus checks | not-exercised | screen-state.txt: com.apple.loginwindow (screen locked) |
| upload through a same-site / cross-site iframe on a real page | not-exercised | no frame case in upload.html; covered by unit tests test_upload_in_a_same_site_iframe_uses_the_frame_world / test_upload_in_a_cross_site_iframe_is_refused_before_any_click (unit.txt) |

### c2-verifier — verifier (burn-down loop 3, after the c2 fix wave; folder c2-verifier because r4-verifier/ holds the committed loop-2 round-4 verdict that DECISIONS.md D-8 cites) round 4

gate: `{"gate": "pass", "stage": "issue-8-verify", "round": 4, "role": "verifier (burn-down loop 3, after the c2 fix wave; folder c2-verifier because r4-verifier/ holds the committed loop-2 round-4 verdict that DECISIONS.md D-8 cites)", "failed_checks": [], "not_exercised": ["focus: frontmost app unchanged by upload / t_abx focus checks"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the rebased branch 8a168f6 (macOS): 491 passed, exit 0 | pass | `c2-verifier/unit.txt` |
| tests-untouched diff vs tests commit 5937e99: removed/changed lines listed; tests commit removes no line of main's tests; every c2 change ruled accepted in DECISIONS.md D-8 (c2-verifier ruling), none weakens an assertion | pass | `c2-verifier/test-diff.txt` |
| issue proof (Done-when) stealth-check/t_upload.py on throwaway Chrome 9339: 26/26 PASS, exit 0 — page receives the file (name, size, contents) with trusted click/input/change, clean probe; V3-1 and V3-2 refusals; dialog after upload answered | pass | `c2-verifier/integration-upload.txt` |
| full integration stealth-check/t_abx.py (port 9335) on 8a168f6: 98 PASS, 0 FAIL, 3 not exercised (screen locked), exit 0 | pass | `c2-verifier/integration-t_abx.txt` |
| main-vs-branch regression, same script and pages (verify8c2.py; upload4/upload5/upframes, frames.html; port 9346/8796): click cases K1-K4 refused on both with no page events, iframe clicks trusted in both frames on both; every upload case is exit 2 on main (no command), so main does better than the branch on no case | pass | `c2-verifier/regression-main-vs-branch.txt` |
| cover-wording difference seen in that run (K1 main `covered by button "Photo overlay"`, branch `covered by span`) is the random click point inside the file input's UA shadow, not a regression: 8 runs each give the same mix of button/input/span/#document-fragment on main and branch | pass | `c2-verifier/cover-wording-main-vs-branch.txt` |
| focus: frontmost app unchanged by upload / t_abx focus checks | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration-t_abx.txt lines 4/104/107 NOT-EXERCISED |

### r1-review — code reviewer (burn-down loop 3; reviews local HEAD 5016c47 = rebased branch, since PR #65 on GitHub still shows the pre-rebase head 9a84c02: see branch-state.txt) round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-8-review", "round": 1, "role": "code reviewer (burn-down loop 3; reviews local HEAD 5016c47 = rebased branch, since PR #65 on GitHub still shows the pre-rebase head 9a84c02: see branch-state.txt)", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 3, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on local HEAD 5016c47 (rebased onto origin/main 9260b74), macOS: 491 passed, exit 0 | pass | `r1-review/unit.txt` |

Findings:
- **R1-1** (should-fix) CDP.event() puts its timeout around the event handlers it runs, while CDP.send() (cdp.py, #11) deliberately times only the wait for Chrome and extends its deadline by handler time. cli.Run.on_dialog sleeps a human pause of 0.7-4.3 s (human.dialog_ms) before Page.handleJavaScriptDialog. A JS dialog that opens asynchronously after the upload click (e.g. a click handler that alerts after a fetch or setTimeout) while cmd_upload waits for the chooser is caught by the 3 s timeout mid-pause: the handler is cancelled, the dialog is never answered, abx exits 1 `no file chooser opened`, and the next command hits `page not responding` (exit 3). The #11 guarantee (abx answers a dialog its act opens) silently does not hold during this wait. — event-handler-timeout.txt (event_handler_timeout.py: same 1.0 s handler, 0.5 s timeout: event() returns None with the handler cancelled, log []; send() completes with the handler's 'answered')
- **R1-2** (should-fix) When the ref is not itself a file input but has its own file input (a <label> or its text wrapping an input), and an unrelated transparent file input lies over it, upload sends the file to the overlay and prints `uploaded: a.txt`; the input the label belongs to stays empty. This is the V3-1 pattern (fixed only for file-input refs) through a label ref, and the agent gets no hint the file went elsewhere. The c2 verifier saw it and only listed it as a proposed issue. — ../c2-verifier/branch-repro.txt lines 23-24 (CASE L2: label text ref -> exit 0 `uploaded: a.txt`, page events click/input/change on `decoy2`, nothing on `own`); page ../c2-verifier/extra/upload5.html
- **R1-3** (should-fix) REPORT.md describes the loop-2 state, not the branch under review: outcome `left open as a draft`, allowlist lists `Page.enable`/`Page.disable` (Page.disable is gone and Page.enable comes from #11), TELLS `B11 / C16` (now C18), unit suite `205 passed` (now 491), and a FAIL row for V3-1 (fixed in c2). The merge rule needs a REPORT.md whose table proves the Done-when; as committed it contradicts the code and says the proof fails. — REPORT.md lines 3, 19, 31, 39 vs ../c2-verifier/verdict.json (V3-1 closed, units 491, t_upload 26/26) and DECISIONS.md D-8 c2 entry (`Page.disable` removed from the allowlist)

### rvf1-coder — coder (review fix wave 1, burn-down loop 3) round 1

gate: `{"gate": "pass", "stage": "issue-8-review-fix", "round": 1, "role": "coder (review fix wave 1, burn-down loop 3)", "failed_checks": [], "not_exercised": ["focus: frontmost app unchanged by upload / t_abx focus checks"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1-1 red: new test_cdp test_event_lets_a_slow_handler_finish fails on 4921d4f (handler cancelled, event() None) | pass | `rvf1-coder/red-R1-1.txt` |
| unit suite after the fix (macOS): 492 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| R1-2 red: t_upload.py case 8 against the pre-fix page.py: 26/28, file lands in decoy2 with `uploaded:` | pass | `rvf1-coder/red-R1-2-integration.txt` |
| issue proof: t_upload.py on throwaway Chrome 9339 after the fix: 28/28 PASS, exit 0 (incl. new case 8) | pass | `rvf1-coder/integration-upload.txt` |
| full integration t_abx.py (9335): 98 PASS, 0 FAIL, 3 not exercised, exit 0 | pass | `rvf1-coder/integration-t_abx.txt` |
| tests-untouched diff for this wave: only added lines (0 removed/changed) | pass | `rvf1-coder/test-diff.txt` |
| focus: frontmost app unchanged by upload / t_abx focus checks | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow |

### rvf1-verifier — verifier (re-check after review fix wave 1, burn-down loop 3) round 1

gate: `{"gate": "pass", "stage": "issue-8-review-fix-verify", "round": 1, "role": "verifier (re-check after review fix wave 1, burn-down loop 3)", "failed_checks": [], "not_exercised": ["focus: frontmost app unchanged / t_abx focus checks"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD 3610dcd (macOS): 492 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| issue proof: stealth-check/t_upload.py on throwaway Chrome 9339: 28/28 PASS, exit 0 (incl. case 8, R1-2) | pass | `rvf1-verifier/integration-upload.txt` |
| full integration regression stealth-check/t_abx.py (9335): 98 PASS, 0 FAIL, 3 not exercised, exit 0 | pass | `rvf1-verifier/integration-t_abx.txt` |
| tests-untouched diff for this wave (4921d4f..HEAD): only added lines (test_cdp.py +25, t_upload.py +12), 0 removed/changed | pass | `rvf1-verifier/test-diff.txt` |
| pre-fix (4921d4f) vs branch on the same reproduction pages: branch refuses L2 (pre-fix uploads into #decoy2 with `uploaded:`), equal on every other case; pre-fix does better on none | pass | `rvf1-verifier/prefix-recheck.txt` |
| focus: frontmost app unchanged / t_abx focus checks | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow on all three reads |

### r2-review — code reviewer round 2 (burn-down loop 3; reviews local HEAD 1e02ad3 = rebased branch on origin/main 9260b74; PR #65 on GitHub still shows the pre-rebase head 9a84c02, see branch-state.txt) round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-8-review", "round": 2, "role": "code reviewer round 2 (burn-down loop 3; reviews local HEAD 1e02ad3 = rebased branch on origin/main 9260b74; PR #65 on GitHub still shows the pre-rebase head 9a84c02, see branch-state.txt)", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on local HEAD 1e02ad3 (rebased onto origin/main 9260b74), macOS: 492 passed, exit 0 | pass | `r2-review/unit.txt` |

Findings:
- **R2-1** (should-fix) The cross-site-iframe guard checks only the ref's own frame. A ref in a same-process iframe nested inside an out-of-process iframe has oopif=False but shares the OOPIF's session (frame_tab gives it parent.sid), where Page is not enabled (ready_tab enables it on the top session only). cmd_upload then intercepts on that session, clicks, and waits 3 s for an event the spike shows never comes without Page.enable (r1-coder/spike-intercept.txt B1: `fileChooserOpened events: []`). Outcome: a click on the page, then `no file chooser opened`, which contradicts SKILL.md:198/DESIGN-abx.md ('refused before any click'). Whether Chrome also shows a native file sheet in that state (left open in the agent window after abx exits) is unmeasured. — nested-oopif-guard.txt (nested_oopif_guard.py: frame Tab built as frame_tab builds it: nested.oopif False, nested.sid == the OOPIF's session, nested.root() is the OOPIF); r1-coder/spike-intercept.txt B1

### rvf2-coder — coder (review fix wave 2, burn-down loop 4, fresh; folder rvf2-coder because c2-coder/ holds loop-3 evidence that DECISIONS.md D-8 cites) round 2

gate: `{"gate": "pass", "stage": "issue-8-review-fix", "round": 2, "role": "coder (review fix wave 2, burn-down loop 4, fresh; folder rvf2-coder because c2-coder/ holds loop-3 evidence that DECISIONS.md D-8 cites)", "failed_checks": [], "not_exercised": ["tests-untouched diff (first-parent commits since 552fead + remerge-diff of merge ebe3997)", "focus: frontmost app unchanged / t_abx focus checks", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite, macOS, on the branch after git merge origin/main (b2feab3): 494 passed | pass | `rvf2-coder/unit.txt` |
| issue proof: stealth-check/t_upload.py on a throwaway Chrome (9339), 28/28 | pass | `rvf2-coder/integration-upload.txt` |
| integration stealth-check/t_abx.py (9335): 103 PASS, 0 FAIL, 3 not exercised (screen locked) | pass | `rvf2-coder/integration-t_abx.txt` |
| tests-untouched diff (first-parent commits since 552fead + remerge-diff of merge ebe3997) | not-exercised | awaiting the verifier's ruling (the coder does not rule): merge ebe3997 changes 3 test_allowlist.py lines (duplicate "Page.enable" dropped, comment reworded; same ALLOW members), listed in DECISIONS.md D-8 rvf2 bullet; this wave's own test diff adds lines only. Raw: test-diff.txt |
| focus: frontmost app unchanged / t_abx focus checks | not-exercised | screen locked: screen-state.txt, screen-state-t_abx.txt (com.apple.loginwindow); t_abx reports its 3 focus checks NOT EXERCISED |
| main-vs-branch regression run | not-exercised | the verifier's run; this wave changes only cmd_upload's frame guard, a command main does not have (c2-verifier/regression-main-vs-branch.txt is the last one) |

### rvf2-verifier — verifier (narrowed re-check after review fix wave 2, burn-down loop 4; kickoff calls it round 4 / r4-verifier, written to rvf2-verifier/ because r4-verifier/ holds the loop-2 round-4 verdict that DECISIONS.md D-8 cites) round 2

gate: `{"gate": "pass", "stage": "issue-8-review-fix-verify", "round": 2, "role": "verifier (narrowed re-check after review fix wave 2, burn-down loop 4; kickoff calls it round 4 / r4-verifier, written to rvf2-verifier/ because r4-verifier/ holds the loop-2 round-4 verdict that DECISIONS.md D-8 cites)", "failed_checks": [], "not_exercised": ["focus: frontmost app unchanged by upload / t_abx focus checks"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD ef7fd01 (macOS, after merge of origin/main b2feab3): 494 passed, exit 0 | pass | `rvf2-verifier/unit.txt` |
| R2-1 unit case red on the test-only commit 055fef1 (`no file chooser opened`, pytest exit 1), green on HEAD | pass | `rvf2-verifier/R2-1-unit-red-green.txt` |
| issue proof: stealth-check/t_upload.py on a throwaway Chrome (9339), local pages: 28/28 PASS, exit 0 (resume.txt name/size/contents received; trusted click -> input -> change; >=10 moves; clean probe; refusals) | pass | `rvf2-verifier/integration-upload.txt` |
| R2-1 end to end (local nest-top -> cross-site nest-mid -> same-site nest-in): branch refuses `upload inside a cross-site iframe is not supported` in 0.2 s with no page event; pre-fix 055fef1 clicks, page gets trusted click+cancel, `no file chooser opened` after 4.0 s; main has no upload (exit 2) | pass | `rvf2-verifier/R2-1-e2e-branch-prefix-main.txt` |
| main-vs-branch regression run (c2-verifier's verify8c2.py, same pages, b2feab3 vs ef7fd01): click cases K1-K4/KF identical in outcome (refused / trusted iframe clicks); same-site iframe upload UF1 still uploads; cross-site UF2 refused before any click; main does better on no case | pass | `rvf2-verifier/regression-main-vs-branch.txt` |
| full integration stealth-check/t_abx.py (9335) on HEAD: 103 PASS, 0 FAIL, 3 not exercised (screen locked), exit 0 | pass | `rvf2-verifier/integration-t_abx.txt` |
| tests-untouched diff: fix wave adds lines only (0 removed); merge ebe3997 drops the branch's own duplicate "Page.enable" and rewords a comment (same 26 ALLOW members as the tag); 0 lines of main's tests removed or changed at HEAD; ruled in DECISIONS.md D-8 (rvf2-verifier bullet) | pass | `rvf2-verifier/test-diff.txt` |
| focus: frontmost app unchanged by upload / t_abx focus checks | not-exercised | screen locked: screen-state.txt, screen-state-upload.txt, screen-state-t_abx.txt show com.apple.loginwindow; t_abx lists its 3 focus checks NOT-EXERCISED, t_upload its focus INFO as NOT EXERCISED |

### r3-review — code reviewer (burn-down loop 4, review round 1 of this loop; written to r3-review/ because r1-review/ and r2-review/ hold loop-3 verdicts) round 3

gate: `{"gate": "pass", "stage": "issue-8-review", "round": 3, "role": "code reviewer (burn-down loop 4, review round 1 of this loop; written to r3-review/ because r1-review/ and r2-review/ hold loop-3 verdicts)", "failed_checks": [], "not_exercised": ["issue proof (t_upload.py) and main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 5, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD 24b26ab (macOS, origin/main merged): 494 passed, exit 0 | pass | `r3-review/unit.txt` |
| tests-untouched diff: 0 lines of main's tests removed or changed at HEAD; the branch's own removed test lines (9d5954d: 6, 54c0171: 18, merge ebe3997 resolution) each have a Test-line ruling in DECISIONS.md D-8; the fix-wave commits remove 0 | pass | `r3-review/test-diff.txt` |
| issue proof (t_upload.py) and main-vs-branch regression run | not-exercised | reviewer did not run integration (one lane at a time; the verifier owns it). Spot-checked rvf2-verifier/t_upload-run/probe.jsonl: tag up1 shows trusted click -> input -> change on 'plain' with resume.txt (size 22, contents) and webdriver/cdpEver/untrustedInput false; transcript.txt shows `uploaded: resume.txt` exit 0. That matches rvf2-verifier/integration-upload.txt 28/28. |
