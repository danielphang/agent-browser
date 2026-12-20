# A ref act checks its page and frames again after the pacing wait (#309)

## What changed

A ref act (`click`, `hover`, `type`, `select` or `upload` on `e<N>` or `f<K>e<N>`) refuses with
`error: stale ref, run snapshot`, and sends no input, when its page shows another document after the act's pacing
wait than the one the snapshot read. The same holds for each out-of-process frame on a frame ref's way to its node.
Main checked the page's document before the wait only, and the wait can last seconds. For `type`, `select` and
`upload`, main checked the frames' documents before the wait only.

The code change is in `abx/abx/cli.py` (12 lines added, 5 removed). `check_ref` checks the page and each
out-of-process frame the command has attached so far, and sets `Run.ref_checked`. `act` calls `check_ref` again right
after `pacer.before` when that flag is set. `frame_tab` still checks each frame as it attaches it. `click` and `hover`
attach the ref's frames after the wait, so that check covers them. No CDP method is added. A ref act runs the abx
isolated-world identity read once more for the page, and once more for each out-of-process frame attached before the
wait. `DESIGN-abx.md` describes the second check, and `DECISIONS.md` records the choices made without you.

## Cause

`cmd_click`, `cmd_hover`, `cmd_type`, `cmd_select` and `cmd_upload` called `check_ref` before `act`. `act` then called
`pacer.before`, which sleeps until the domain's next slot. `type`, `select` and `upload` also attached the ref's frame
(`ref_tab`) before `act`, and `frame_tab` keeps that Tab for the rest of the command, so the frame's document was not
read again. A load of the same URL in a new renderer process during the sleep numbers its nodes from 1 again, so the
old backend id named another node.

## Proof

Main and the branch ran the same script in a real Chrome (`r1-coder/repro.py`: a throwaway Chrome on CDP port 9346,
`stealth-check/www/rows.html` on 127.0.0.1:8793). Each run opens the list on a.localhost, takes a snapshot, holds
a.localhost's next act for 8 s in `pacing.json` and clicks the snapshot's `Cancel 9:20 AM`. During the click's 7.9 s
wait, a separate CDP client loads the list on b.localhost and then on a.localhost again, which adds a row at the top.

| run | main cb1bcdd0 | branch |
|---|---|---|
| a load during the wait, 3 runs | exit 0, `ok`; the page saw `Cancel 8:10 AM` clicked, 3 of 3 | exit 1, `stale ref, run snapshot`; the page saw no click, 3 of 3 |
| control: the same wait and no load, 1 run | `Cancel 9:20 AM` clicked | `Cancel 9:20 AM` clicked |

The transcripts are `r1-coder/repro-main.txt` and `r1-coder/repro-branch.txt`, tallied in `r1-coder/main-vs-branch.txt`.

The unit tests the issue asks for are in `abx/tests/test_stale_ref.py`. They run the whole `act` on the fake Chrome,
with a stubbed `pacer.before` that swaps in the new document. On main's code, four cases fail (`r1-coder/red.txt`).
On a page ref, `click` and `type` press `Cancel 8:10 AM`, and `hover` sends 34 input events. On a frame ref, `type`
presses step 2's `Cancel booking`. Frame refs of `click` and `hover` already passed on main. Four more cases show
that a page ref and a frame ref still act on their own node when nothing loads during the wait. Each of four mutants
that undo one part of the fix fails at least one test (`r1-coder/mutants.txt`).

At the fix commit (6e1a0b43), the full unit suite passed, 1047 tests (`r1-coder/unit.txt`). The integration run on lane A ports had
267 PASS, 0 FAIL and 12 not exercised, all 12 for the locked screen (`r1-coder/integration.txt`). The tests commit
(910bdf48) adds 72 lines to `abx/tests/test_stale_ref.py` and removes or changes none, and no test line changed after
it (`r1-coder/tests-diff.txt`).

## Unproven

- `select` has no unit test, on a page ref or a frame ref: the fake Chrome does not answer `SELECT_JS`. `upload`
  has none in the suite. A reviewer probe ran an `upload` page ref through the whole act with a load during the wait,
  and abx refused it with `stale ref, run snapshot` and sent no input (`r2-review/probe-upload-page-ref.txt`). An
  `upload` on a cross-site frame ref is refused before the wait (`abx/abx/cli.py:851`).
- Only the fake-Chrome unit test shows main acting on another node through a frame ref: `type` presses step 2's
  `Cancel booking` (`r1-coder/red.txt`). A real Chrome did not show it. The verifier aimed `type` at the cross-site
  frame's field in `frames.html` and moved that frame to b.localhost during the wait. The branch refused with
  `stale ref, run snapshot` in 3 of 3 runs. Main refused in 3 of 3 too, once with `not clickable (not an element)` and
  twice with `stale ref, run snapshot`, and neither side typed anything. A control run with no load typed `hello` into
  the frame on both sides (`r1-verifier/main-vs-branch.txt`).
- The focus and frontmost checks of the integration run were not exercised: the screen was locked
  (`r1-coder/screen-state.txt`).
- The time between the check after the wait and the press, the pointer's move to the node, is not covered
  (`DECISIONS.md`, "Residual").

## Decisions made without you

From `DECISIONS.md`, "A ref act checks its documents again after the pacing wait":

1. Both checks stay. The check before the wait refuses before any wait, and before `type`, `select` and `upload` read
   the node.
2. The check after the wait reads the page's identity once more. The issue suggested reusing the identity `act` reads
   next; that was considered and not done, so one function holds the whole rule.
3. `check_ref` sets the flag that asks `act` for the second check, so every command that checks a ref gets it.

From `DECISIONS.md`, "Merge of #309 with the review's report finding fixed and three nits deferred to #424":

4. The second review's should-fix finding (R2-1) concerned this report's account of `select` and `upload`. The
   gatekeeper rewrote that Unproven item and the PR body's matching line, with no code change and no further fix
   wave.
5. The four empty `r1-verifier/*.log` files are deleted (R2-4).

## Gatekeeper

The gatekeeper merged `origin/main` (`a47d5775`) into the branch. `DECISIONS.md` conflicted because both sides
appended entries; the resolution keeps main's entries and then this issue's. The merge changes no line under
`abx/tests` or in `stealth-check/t_abx.py` (`gatekeeper/tests-untouched.txt`). After the merge, the full unit suite
passed, 1047 tests (`gatekeeper/rebased-tests.txt`). Every round's gate is in `gatekeeper/gates.txt`, and the raw
files the last verifier and reviewer cite say what their verdicts claim (`gatekeeper/spot-check.txt`). The
integration run was not repeated on the merged branch: the screen was locked, and the merge rule's test gate is the
unit suite.

## Deferred

Follow-up issue #424 holds three nits from the second review:

- A ref that the check after the wait refuses keeps its pacing slot, so the domain's next act waits a gap although
  nothing was sent (R2-5, not reproduced).
- `if self.ref_checked: await self.check_ref()` reads as "if the ref was already checked, check it" (R2-2).
- `DESIGN-abx.md:189` says "An act checks these documents", and only ref acts do (R2-3).

## Checks by round

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores, abx tabs frontmost) and the #233 prerender check: 12 not exercised"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD 6e1a0b43 (tests commit 910bdf48 + the fix): 1047 passed, exit 0 | pass | `r1-coder/unit.txt` |
| integration t_abx.py on lane A ports (CDP 9344, web 8778) at 6e1a0b43, screen locked, load 9.73 at start: 267 PASS, 0 FAIL, 12 not exercised, exit 0; the four stale-ref checks pass | pass | `r1-coder/integration.txt` |
| focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores, abx tabs frontmost) and the #233 prerender check: 12 not exercised | not-exercised | screen locked: r1-coder/screen-state.txt shows com.apple.loginwindow frontmost, and integration.txt lists 12 NOT-EXERCISED lines, each with `screen locked` |
| issue's proof, red: at main's code with the tests commit 910bdf48, the page-ref cases of click, hover and type and the frame-ref case of type fail (click and type press `Cancel 8:10 AM`, hover sends 34 input events, frame type presses step 2's `Cancel booking`); frame-ref click and hover and the four no-load cases pass on main | pass | `r1-coder/red.txt` |
| issue's proof, green: all 21 cases of test_stale_ref.py pass at HEAD, the 10 new ones included (page ref and frame ref of click, hover and type refused with no input when a new document loads during a stubbed pacer.before; page and frame refs of click and type still act on their own node when nothing loads) | pass | `r1-coder/green.txt` |
| main vs branch in a real Chrome (repro.py, throwaway Chrome CDP 9346, rows.html on 8793): with the same URL loaded again in a new process during a 7.9 s pacing wait, main printed `ok` and the page saw `Cancel 8:10 AM` clicked for the snapshot's `Cancel 9:20 AM`, 3 of 3; the branch exited 1 `stale ref, run snapshot` with no click, 3 of 3; a control run with the same wait and no load clicked `Cancel 9:20 AM` on both | pass | `r1-coder/main-vs-branch.txt` |
| tests-untouched: git diff 910bdf48 -- abx/tests stealth-check/t_abx.py at 6e1a0b43 is empty, no merge commits; the tests commit adds 72 lines to test_stale_ref.py and removes or changes none | pass | `r1-coder/tests-diff.txt` |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run and the #233 prerender check: 12 not exercised"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD 17485f0d: 1047 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at HEAD 17485f0d on CDP 9345 / web 8780, screen locked, load 3.16 at start and 7.49 at end: 267 PASS, 0 FAIL, 12 not exercised, exit 0; the four stale-ref checks pass | pass | `r1-verifier/integration.txt` |
| focus and frontmost checks of the integration run and the #233 prerender check: 12 not exercised | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow frontmost before the integration run and before the repros; integration.txt has 12 NOT-EXERCISED lines, each 'screen locked'. The prerender line's 'Save click ... stale ref' is the same in 93 earlier locked-screen runs of other branches (grep of evidence/issues/*/r*/integration*.txt), so the second check did not cause it |
| tests-untouched: no merge commits after the tests commit 910bdf48; git diff 910bdf48 HEAD -- abx/tests stealth-check/t_abx.py is empty; the tests commit itself adds 72 lines to test_stale_ref.py and removes or changes none (no DECISIONS.md ruling needed) | pass | `r1-verifier/tests-diff.txt` |
| issue's proof, red: origin/main a47d5775 abx code with the branch's test_stale_ref.py: 4 failed, 17 passed; the page-ref cases of click, hover and type and the frame-ref case of type act (click/type press 'Cancel 8:10 AM', hover sends 47 input events, frame type presses 'Cancel booking') | pass | `r1-verifier/red.txt` |
| issue's proof, green: test_stale_ref.py at HEAD: 21 passed, including the page-ref and frame-ref type cases refused with 'stale ref, run snapshot' and 0 input events, and the no-load cases that still press their own node | pass | `r1-verifier/green.txt` |
| main vs branch in a real Chrome (repro.py, CDP 9347, web 8794), 3 runs plus 1 control per side and case. Page case (rows.html, click, same URL loaded in a new process during a 7.9 s wait): main exit 0 'ok' 3 of 3, page saw 'Cancel 8:10 AM' clicked twice and no click once; branch exit 1 'stale ref, run snapshot' 3 of 3, nothing clicked. Frame case (frames.html, type into the cross-site frame's field, frame moved to b.localhost during the wait): main exit 1 3 of 3 ('not clickable (not an element)' once, 'stale ref' twice), branch exit 1 'stale ref' 3 of 3, nothing typed on either. Controls: both sides act on the right node | pass | `r1-verifier/main-vs-branch.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD aea55c33: 1047 passed, exit 0 | pass | `r1-review/unit.txt` |

Findings:
- **R1** (should-fix) REPORT.md says 'The frame case has unit tests only. No real-Chrome run covers it.' and the PR body lists 'the frame case in a real Chrome' as not covered. The verifier has since run it (frames.html, type into the cross-site frame, frame moved to b.localhost during the wait): the branch refused with 'stale ref, run snapshot' 3 of 3, and main also refused 3 of 3 ('not clickable (not an element)' once, 'stale ref' twice). The report's 'Checks by round' table also stops at r1-coder. A reader of the committed report gets a false Unproven item and misses that, in a real Chrome, main's wrong-node frame press shows only in the fake-Chrome unit test. — r1-verifier/main-vs-branch.txt (== repro-frame-main.txt / repro-frame-branch.txt sections); REPORT.md:56; r1-review/pr-body.txt:36; r1-review/spot-checks.txt

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "07-review-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD 497f04c1 (this wave changes only REPORT.md and adds rvf1-coder/ evidence files): 1047 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| tests-untouched: no merge commits after the tests commit 910bdf48; git diff 910bdf48 HEAD -- abx/tests stealth-check/t_abx.py is empty; the branch's diff under abx/ and stealth-check/ is still cli.py +12 -5 and test_stale_ref.py +72 | pass | `rvf1-coder/tests-diff.txt` |

### rvf1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "07-review-fix-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration t_abx.py and the main-vs-branch real-Chrome run at HEAD 869425e3"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD 869425e3: 1047 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| tests-untouched: no merge commits after the tests commit 910bdf48; git diff 910bdf48 HEAD -- abx/tests stealth-check/t_abx.py is empty; the tests commit adds 72 lines to test_stale_ref.py and removes none; nothing outside evidence/ changed since the fix commit 6e1a0b43 | pass | `rvf1-verifier/tests-diff.txt` |
| integration t_abx.py and the main-vs-branch real-Chrome run at HEAD 869425e3 | not-exercised | not run: this fix wave changed only REPORT.md and evidence files, and no code or doc outside evidence/ changed since 6e1a0b43 (tests-diff.txt); r1-verifier ran both on the same code at 17485f0d (r1-verifier/integration.txt, r1-verifier/main-vs-branch.txt) |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD eaffdf7c: 1047 passed | pass | `r2-review/unit.txt` |
| tests-untouched: no merge commits after the tests commit 910bdf48; git log -p --first-parent --no-merges 910bdf48..HEAD -- abx/tests stealth-check/t_abx.py is empty; the tests commit adds 72 lines and removes none; no CDP method string added under abx/abx | pass | `r2-review/tests-diff.txt` |

Findings:
- **R2-1** (should-fix) REPORT.md's Unproven item says only frame refs of `select` and `upload` lack a unit test and that they 'reach the same `check_ref` call in `act` as `type`'. Both parts are off. ACTS (test_stale_ref.py:196) is click, hover and type, so page refs of `select` and `upload` have no unit test either, and the report and PR body do not say so. An `upload` on an out-of-process frame ref never reaches `act`: cmd_upload refuses it before the wait with 'upload inside a cross-site iframe is not supported' (cli.py:850-851), and an in-process frame ref has no frame for the second check to read. The code is right: a probe that runs an `upload` page ref through the whole act with a load during the wait gets 'stale ref, run snapshot', 0 inputs, nothing pressed. A reader of the report gets a wrong account of what is and is not covered. — probe-upload-page-ref.txt (probe_upload_page_ref.py at eaffdf7c); tests-diff.txt; pr-diff.txt (test_stale_ref.py hunk: no select or upload case)

### gatekeeper — gatekeeper round 1

gate: `{"gate": "pass", "stage": "09-gatekeeper", "round": 1, "role": "gatekeeper", "failed_checks": [], "not_exercised": ["integration t_abx.py on the merged branch, focus checks included"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| gates: every round's verdict.json gives pass or pass-with-fixes; the last verifier (rvf1-verifier) passes and the last reviewer (r2-review) gives pass-with-fixes with one should-fix about REPORT.md text, no blocking finding and no failed check | pass | `gatekeeper/gates.txt` |
| spot check: the raw files the last verifier and reviewer cite say what their verdicts claim, and the issue's Done-when files (red, green, main-vs-branch) say what REPORT.md states | pass | `gatekeeper/spot-check.txt` |
| full unit suite after git merge origin/main (DECISIONS.md conflict, both sides appended; kept both): 1047 passed, exit 0 | pass | `gatekeeper/rebased-tests.txt` |
| tests-untouched: the branch's own commits change no test line after the tests commit 910bdf48; the merge commit's remerge-diff changes no test line; the tests commit adds 72 lines and removes none, so no ruling is needed | pass | `gatekeeper/tests-untouched.txt` |
| integration t_abx.py on the merged branch, focus checks included | not-exercised | not run: the merge rule's test gate is the local unit suite, and the screen is locked now (com.apple.loginwindow frontmost), so the focus checks would not run. The integration runs at 6e1a0b43 and 17485f0d (r1-coder/integration.txt, r1-verifier/integration.txt) ran the same abx code as the branch side of the merge: 267 PASS, 0 FAIL, 12 not exercised for the locked screen |
