# #168 harness focus checks: every new-tab click gated, front restored by PID

**What changed.** `stealth-check/t_abx.py` only; no abx code, no CDP method.

- Step 14 is `check_focus(launch_end)` (moved verbatim in c06b6ee, so tests can feed it recorded-shape data).
- Every `click` whose output has `new tab:` is left out of the gating "no focus steal" list, gets its own INFO line
  naming the command, and its own "frontmost app restored after new-tab click" line. Main exempted only the first
  such click (step 8). The two #106 leave-guard clicks would have been counted as steals on an unlocked run.
- The harness gives the front back with abx's `chrome.frontmost()` / `chrome.activate_cmd()`, by PID when the app
  recorded before launch is the operator's Chrome. Its own `front_info()` copy and `open -b` are gone.
- `HARNESS_RESTORES` records each restore the harness makes before a command. A restore within 1 s after a new-tab
  click fails that click's restored check. Without it, the harness's own restore made the 0.7-1.0 s samples look
  restored whether or not abx gave the front back, and with the PID restore that would hold on every machine.

**Proof.** Unit tests on synthetic recorded-shape data (`abx/tests/test_it_focus.py`): 7 of 9 fail on main's logic for
the reasons the issue gives (`r1-coder/red-main-logic.txt`: `stolen during=['click e8', 'click e8']`; one restored
line, not three; `open -b com.google.Chrome`) and all pass at the fix (`r1-coder/pytest.txt`). Replay of the recorded
#106 full run's 101 commands with Chrome made frontmost during each new-tab click and the #34 wait: main's logic FAILs
on the two leave-guard clicks, the branch passes with three INFO and three restored lines; with Chrome left in front
after any one click until the harness's restore, main's logic PASSes and the branch FAILs that click
(`r1-coder/replay-main-logic.txt`, `r1-coder/replay-branch.txt`, script `r1-coder/replay.py`).

**Integration (lane A, screen locked).** Run 3 at the fix: 121 PASS, 0 FAIL, 5 not exercised (lock only; three
restored lines, one per new-tab click), exit 0 (`r1-coder/integration.txt`). Runs 1 and 2 FAILed only on known flakes:
the #34 popup check (#149, the popup was never requested) in both, and #164 V1 (#209 keyup signature) in run 2
(`r1-coder/flakes.txt`). Main's harness on the same abx code: 121 PASS, 0 FAIL, 3 not exercised
(`r1-coder/integration-main.txt`).

**Fix wave rf1 (V168-1, should-fix).** The r1 verifier deleted the line that records a harness restore and all 9 tests
stayed green (`rf1-coder/repro-mutation-before.txt`). The restore test now also asserts exactly one record, taken on
the wall clock that `check_focus` compares command end times with. Deleting the record, or taking it on
`time.monotonic()`, now fails both cases (`rf1-coder/mutation-after.txt`). Four test lines were added and none removed
(`rf1-coder/tests-diff.txt`). Unit: 550 passed. Integration (locked): 121 PASS, 0 FAIL, 5 not exercised.

**Fix wave rvf1 (R168-1, should-fix).** The focus monitor now reads abx's own `chrome.frontmost()`. If that ever lost
the pid, abx would stop restoring the front, and every harness sample would have front pid None. The no-steal and
restored-after-new-tab checks then passed while the test Chrome sat in front (`rvf1-coder/repro-before.txt`: 0 gating
FAILs). Now the no-steal gate counts samples that carry a front pid, not samples taken. Each restored line needs at
least one pid in its window (`any(after)`, was `bool(after)`). The same samples now FAIL both
(`rvf1-coder/repro-after.txt`). A new test feeds pid-less samples and expects FAIL. It was red before the fix
(`rvf1-coder/red.txt`), and reverting either half of the fix fails it (`rvf1-coder/mutation.txt`). On 9 recorded
unlocked runs, every sample carries a pid and the statuses are unchanged (`rvf1-coder/replay-unlocked-compare.txt`).
Unit: 551 passed. Integration (locked) rerun: 121 PASS, 0 FAIL, 5 not exercised. The first run's only FAIL was flake
#149 (`rvf1-coder/flake.txt`). The rvf1 verifier ruled the two changed `t_abx.py` lines accepted (`DECISIONS.md`
"#168 test-change ruling: `t_abx.py` focus checks need a front pid"): both new gates imply the old ones, so the checks
can only fail more often.

**Verifier round 3 (rvf1).** R168-1 is closed. The reviewer's own blind-samples script, unchanged, gives 0 gating
FAILs on the old harness and 2 at the fix (`rvf1-verifier/repro-blind.txt`). The new test is red on the old harness and
on each one-line revert of the fix (`rvf1-verifier/test-pinned.txt`). 9 recorded unlocked runs replay with identical
statuses (`rvf1-verifier/replay-unlocked-compare.txt`). Unit: 551 passed. Integration at 3ba5e23 (locked): 121 PASS,
0 FAIL, 5 not exercised, all lock-only (`rvf1-verifier/integration.txt`). Gate: pass, no findings.

**Review round 2.** Read the final diff (head 36ccd30; harness and abx code unchanged since 313acb1). No blocking
finding. Re-ran the issue's dry check at head: no stolen entry, three INFO lines, three restored PASS lines; leaving
Chrome in front after any one click fails exactly that click (`r2-review/replay-head.txt`). Every changed test line is
ruled (`r2-review/tests-diff.txt`). One should-fix, R168-3: this report and the PR body still said the R168-1 lines
awaited a ruling, and the tables lacked the rvf1 verifier. The gatekeeper fixed both in this revision (the paragraph
above, the regenerated tables below, and the PR body). One nit carried over, R168-2, deferred.

**Gatekeeper.** Gates of every verdict (`gates.txt`): last verifier (rvf1) pass, last reviewer (r2) pass-with-fixes
with R168-3 only, now closed. No open blocking finding, no failed check. Spot check: `rvf1-verifier/integration.txt`
ends `SUMMARY: 121 PASS, 0 FAIL, 5 not exercised, 185 INFO; exit 0`, and its five NOT-EXERCISED lines are the launch
restore, the no-steal gate and three restored lines (`click e23`, `click e8`, `click e8`), all "screen locked";
`r2-review/replay-head.txt` shows the 3 INFO and 3 restored lines it claims. `origin/main` had not moved past the
branch base 24b0d8d, so `git merge origin/main` was a no-op (no merge commit, no conflict resolution to rule); the
full unit suite at the merged head: 551 passed, exit 0 (`rebased-tests.txt`).

**Unproven / not exercised.** Every integration run in this PR was on a locked screen (`rvf1-verifier/screen-state.txt`:
`com.apple.loginwindow`). So no run shows the operator's Chrome really coming back by PID, and the three focus checks
(launch restore, no focus steal, restored after each new-tab click) are NOT-EXERCISED on the final code. Left for #158,
as the issue says. The diff touches only `stealth-check/t_abx.py`, not abx's launch or focus code.

**Deferred.** #222 ("Follow-up to #168"): V168-2, the two leave-guard clicks print identical `click e8` details
(`r2-verifier/integration.txt`); R168-2, the restore test takes its expected argv from `chrome.activate_cmd`
(`r2-review/verdict.json`). Both nits, neither changes what a check decides.

**Decisions made without you.** `DECISIONS.md` "Harness focus checks: every new-tab click gated, front restored by PID":
the harness-restore record (not in the issue's proposal), one restored line per click, and the monitor now sharing abx's
lsappinfo parsing. The r1 verifier ruled the changed `t_abx.py` lines accepted (`DECISIONS.md` "#168 test-change
ruling"). `DECISIONS.md` "Harness focus checks fail on samples with no front pid" (rvf1): the two changed gates, and the
launch check left alone because a blind `frontmost()` already fails the no-steal gate; the rvf1 verifier ruled those
lines accepted. `DECISIONS.md` "#168 gatekeeper": merged before the loop cap with two nits deferred to #222.
No Comment Sicko pass (no subagent tool in the coder role); comments were checked by hand.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-168-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["issue proof, unlocked machine: operator's Chrome really brought back by PID, focus checks exercised", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: abx/tests/test_it_focus.py committed alone (8c18cf0), 8 of 9 red at the tests commit | pass | `r1-coder/red.txt` |
| red for the issue's reasons on main's step-14 logic moved verbatim (c06b6ee): 7 of 9 fail, e.g. stolen during=['click e8', 'click e8'], one restored line not three, `open -b com.google.Chrome` | pass | `r1-coder/red-main-logic.txt` |
| full unit suite green at the fix ccc45c1 (cd abx && uv run pytest -q): 550 passed | pass | `r1-coder/pytest.txt` |
| issue proof, dry check on recorded data: the #106 run's 101 commands with Chrome frontmost during each new-tab click; main's logic FAIL stolen during=['click e8', 'click e8'], branch PASS with 3 INFO and 3 restored lines; Chrome left in front until the harness restore after click N: main PASS, branch FAIL for that click | pass | `r1-coder/replay-branch.txt` |
| issue proof, harness restore by PID: with the operator's Chrome recorded before launch the harness runs chrome.activate_cmd(pid) and never `open -b com.google.Chrome` (unit, test_harness_gives_the_front_back_to_the_app_recorded_before_launch) | pass | `r1-coder/pytest.txt` |
| issue proof, unlocked machine: operator's Chrome really brought back by PID, focus checks exercised | not-exercised | screen-state.txt, screen-state-run2.txt: frontmost com.apple.loginwindow (screen locked); left for #158 as the issue says |
| tests-untouched diff since the tests commit 8c18cf0: abx/tests unchanged after it (test_it_focus.py added only); stealth-check/t_abx.py changed, it is the subject of the issue (check_focus, restore by PID, HARNESS_RESTORES) - needs the r1 verifier's ruling in DECISIONS.md | pass | `r1-coder/tests-diff.txt` |
| integration t_abx.py at ccc45c1 (lane A, screen locked), three runs: run 3 121 PASS, 0 FAIL, 5 not exercised (lock only; 3 restored lines, one per new-tab click), exit 0, INFO lines name click e23, click e8, click e8; runs 1-2 FAILed only on known flakes, #34 popup (#149, popup never requested) in both and #164 V1 (#209 keyup signature) in run 2; main's harness on the same abx code: 121 PASS, 0 FAIL, 3 not exercised | pass | `r1-coder/integration.txt` |
| known flakes in runs 1-2 are #149 and #209, not this change: popup never requested (headers.jsonl), the same check FAILs on main's harness in recorded runs; main-harness baseline run | pass | `r1-coder/flakes.txt` |
| main-vs-branch regression run | not-exercised | The verifier's check; the coder ran main's harness once only to see whether the flakes are the branch's (integration-main.txt) |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-168-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["issue proof, unlocked machine: operator's Chrome really brought back by PID, focus checks exercised"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD 52b28cf (cd abx && uv run pytest -q): 550 passed | pass | `r1-verifier/pytest.txt` |
| tests-untouched diff since tests commit 8c18cf0: abx/tests additions only (test_it_focus.py, 116/0); removed/changed lines only in stealth-check/t_abx.py (c06b6ee verbatim move, ccc45c1 fix), no merge commits; ruled in DECISIONS.md '#168 test-change ruling' by this verifier | pass | `r1-verifier/tests-diff.txt` |
| issue proof, dry check on synthetic recorded-shape data: HEAD's test_it_focus.py against main's step-14 logic moved verbatim (c06b6ee tree) fails 7 of 9 for the issue's reasons (stolen during=['click e8', 'click e8']; one restored line not three; open -b com.google.Chrome instead of by-PID); the same tests pass at HEAD | pass | `r1-verifier/red-main-logic.txt` |
| issue proof, dry check on a recorded run with the leave-guard clicks (#106 r2-verifier transcript, coder's replay.py rerun by the verifier): main logic FAIL stolen during=['click e8', 'click e8']; branch PASS, 3 INFO lines (click e19, e8, e8), 3 restored lines; --left 0/1/2 fails exactly that click on the branch while main's logic PASSes | pass | `r1-verifier/replay-coder-script-branch.txt` |
| issue proof, harness restore by PID (unit, fake subprocess): operator's Chrome recorded before launch -> chrome.activate_cmd(pid) osascript JXA, never open -b com.google.Chrome; any other app -> open -b <bundle> | pass | `r1-verifier/pytest.txt` |
| issue proof, unlocked machine: operator's Chrome really brought back by PID, focus checks exercised | not-exercised | screen-state.txt and screen-state-main.txt: frontmost com.apple.loginwindow (screen locked); the issue leaves this for #158 |
| no false FAIL on real data: 9 recorded UNLOCKED t_abx.py runs (#4, #9, #34; operator app Ghostty, Claude desktop or the operator's Chrome pid 1845) replayed through main's and the branch's check_focus with their measured samples: 9/9 identical statuses; after every real new-tab click the next command started 0.04-0.05 s later with the operator's app already in front, so the new harness-restore rule fired 0 times | pass | `r1-verifier/replay-unlocked-compare.txt` |
| integration t_abx.py at HEAD (lane A, screen locked): 121 PASS, 0 FAIL, 5 not exercised (launch restore, no-steal, 3 restored-after-new-tab lines, lock only), exit 0; INFO lines name click e23, click e8, click e8 | pass | `r1-verifier/integration.txt` |
| main-vs-branch regression run: origin/main 24b0d8d harness on identical abx code, screen locked: main 121 PASS 0 FAIL 3 not exercised; branch keeps every check main passes, no FAIL, differs only by 2 more NOT-EXERCISED restored lines (one per extra new-tab click) | pass | `r1-verifier/regression-compare.txt` |
| no abx production code, CDP allowlist or dependency change (git diff origin/main HEAD -- abx/abx abx/tests/test_allowlist.py abx/pyproject.toml is empty): no new automation tell possible | pass | `r1-verifier/no-abx-change.txt` |

Findings:
- **V168-1** (should-fix) No test covers that restore_front_if_chrome records its restore. Deleting the HARNESS_RESTORES.append line leaves all 9 #168 tests green, and then the restored-after-new-tab check is again unfalsifiable on an unlocked run (the harness's own restore makes the 0.7-1.0 s samples look restored), which is the exact hole the coder added HARNESS_RESTORES to close. The tests only feed HARNESS_RESTORES by hand. — mutation-restore-record.txt

### rf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-168-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["issue proof, unlocked machine: operator's Chrome really brought back by PID, focus checks exercised"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V168-1 closed: with the fix (9140894), deleting HARNESS_RESTORES.append from restore_front_if_chrome fails both cases of test_harness_gives_the_front_back_to_the_app_recorded_before_launch (2 failed, 7 passed), and so does recording on time.monotonic() instead of the wall clock check_focus compares c.t1 with; unmutated harness 9 passed. Before the fix the deletion left 9 passed (repro-mutation-before.txt) | pass | `rf1-coder/mutation-after.txt` |
| full unit suite at 9140894 (cd abx && uv run pytest -q): 550 passed | pass | `rf1-coder/pytest.txt` |
| tests-untouched diff for this fix wave (939014a..9140894): abx/tests/test_it_focus.py +4 lines, 0 removed or changed lines, no merge commits; no abx/abx, allowlist, pyproject or stealth-check change, so no ruling needed and no new tell possible | pass | `rf1-coder/tests-diff.txt` |
| integration t_abx.py (lane A, screen locked) at 939014a, whose harness and abx code are byte-identical at 9140894 (tests-diff.txt): 121 PASS, 0 FAIL, 5 not exercised (lock only: launch restore, no-steal, 3 restored-after-new-tab lines), exit 0; INFO lines name click e23, click e8, click e8, harness restores within 1 s: 0 | pass | `rf1-coder/integration.txt` |
| issue proof, unlocked machine: operator's Chrome really brought back by PID, focus checks exercised | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); left for #158 as the issue says |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-168-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["issue proof, unlocked machine: operator's Chrome really brought back by PID, focus checks exercised"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD bbf2ce3 (cd abx && uv run pytest -q): 550 passed, exit 0 | pass | `r2-verifier/pytest.txt` |
| V168-1 re-check (finding the fix wave addressed): on HEAD's exported tree, unmutated 9 passed (exit 0); deleting HARNESS_RESTORES.append, recording time.monotonic(), and recording twice each fail both cases of test_harness_gives_the_front_back_to_the_app_recorded_before_launch (2 failed, 7 passed, exit 1). At r1 the deletion left 9 passed. Closed | pass | `r2-verifier/mutation-v168-1.txt` |
| tests-untouched diff: fix wave 939014a..HEAD adds 4 lines to abx/tests/test_it_focus.py, 0 removed or changed, no stealth-check or abx/abx change; whole branch since tests commit 8c18cf0 has no merge commits, its changed t_abx.py lines are already ruled in DECISIONS.md '#168 test-change ruling'; no new ruling needed this round | pass | `r2-verifier/tests-diff.txt` |
| issue proof, synthetic data: HEAD's test_it_focus.py against main's step-14 logic (c06b6ee, moved verbatim) fails 8 of 9 for the issue's reasons (stolen during=['click e8','click e8']; one restored line not three; open -b instead of by-PID; no HARNESS_RESTORES on main), and passes 9/9 at HEAD | pass | `r2-verifier/red-main-logic.txt` |
| issue proof, recorded run with the leave-guard clicks (#106 r2-verifier transcript, unchanged r1-coder/replay.py): main logic FAIL 'no focus steal' stolen during=['click e8','click e8']; branch PASS with 3 INFO and 3 restored lines (click e19, e8, e8); branch --left 0/1/2 FAILs exactly that click with 'harness restores within 1 s: 1' | pass | `r2-verifier/replay-branch.txt` |
| integration t_abx.py at HEAD bbf2ce3 (lane A, screen locked): 121 PASS, 0 FAIL, 5 not exercised (lock only: launch restore, no-steal, 3 restored-after-new-tab lines), exit 0, 310 s; INFO lines name click e23, click e8, click e8 | pass | `r2-verifier/integration.txt` |
| main-vs-branch regression run: origin/main 24b0d8d harness (git archive to scratch; abx/abx, pyproject, uv.lock identical to HEAD per main-abx-identical.txt), screen locked: main 121 PASS 0 FAIL 3 not exercised; branch keeps every check main passes, no FAIL, only 2 more NOT-EXERCISED restored lines (one per extra new-tab click) | pass | `r2-verifier/regression-compare.txt` |
| issue proof, unlocked machine: operator's Chrome really brought back by PID, focus checks exercised | not-exercised | screen-state.txt and screen-state-main.txt: frontmost com.apple.loginwindow (screen locked); the issue leaves this for #158 |

### r1-review — correctness-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-168-review", "round": 1, "role": "correctness-reviewer", "failed_checks": [], "not_exercised": ["issue proof, unlocked machine: operator's Chrome really brought back by PID, focus checks exercised"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at PR head 86620db (cd abx && uv run pytest -q): 550 passed | pass | `r1-review/pytest.txt` |
| tests-untouched diff 8c18cf0..HEAD: abx/tests additions only (test_it_focus.py +4 after the tests commit), no merge commits; the removed/changed lines are all in stealth-check/t_abx.py and ruled accepted by the r1 verifier in DECISIONS.md '#168 test-change ruling'; no abx/abx, allowlist, pyproject or TELLS.md change, so no new CDP method or tell | pass | `r1-review/tests-diff.txt` |
| issue proof, unlocked machine: operator's Chrome really brought back by PID, focus checks exercised | not-exercised | Every integration run in this PR was on a locked screen (r2-verifier/integration.txt:3 'bundle=com.apple.loginwindow'); the issue leaves this for #158 |

Findings:
- **R168-1** (should-fix) The harness's focus instrument is now the code under test. The monitor (:114), the launch check (:824) and restore_front_if_chrome all read abx's chrome.frontmost(), which abx itself uses to decide whether to restore. If frontmost() ever loses the pid (lsappinfo with `-only bundleid` gives none: test_focus.py GHOSTTY fixture), abx silently stops restoring the front AND every harness sample has front pid None, so on an unlocked run the no-steal check (:784, guard is only len(SAMPLES) > 10), the restored-after-new-tab checks (:799, `cpid not in [None, ...]`) and the launch-restore check (:826, `fp != cp`) all PASS while the test Chrome sits in front. Main's independent front_info() copy would have FAILed that run. Reproduced on the branch's check_focus with pid-less samples and the test Chrome never leaving the front: 0 gating FAILs. — r1-review/blind-samples.txt (script blind_samples.py): 'PASS focus: no focus steal ... stolen during=[]', 'PASS focus: frontmost app restored after new-tab click -- click e19: frontmost pids 0.7-1.0 s after: [None, None, None, None] chrome=222', 'gating FAILs: 0'

### rvf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-168-fix", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["issue proof, unlocked machine: operator's Chrome really brought back by PID, focus checks exercised"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: test_samples_that_never_saw_a_front_pid_fail committed alone (76c1826) and red on the unfixed harness for the finding's reason: no-steal ['PASS'] and restored ['PASS', 'PASS', 'PASS'] on samples whose front pid is always None (1 failed, 9 passed) | pass | `rvf1-coder/red.txt` |
| R168-1 closed: the reviewer's blind_samples.py on the fixed harness gives 'FAIL focus: no focus steal ... samples=200 with a front pid=0' and 'FAIL focus: frontmost app restored after new-tab click ... [None, None, None, None]', gating FAILs: 2 (before the fix: 0, repro-before.txt) | pass | `rvf1-coder/repro-after.txt` |
| each half of the fix is pinned: reverting the no-steal gate to len(SAMPLES) > 10, or the restored gate to bool(after), each fails test_samples_that_never_saw_a_front_pid_fail (1 failed, 9 passed); unmutated 10 passed | pass | `rvf1-coder/mutation.txt` |
| full unit suite at 313acb1 (cd abx && uv run pytest -q): 551 passed | pass | `rvf1-coder/pytest.txt` |
| no false FAIL on real data: the r1 verifier's replay_unlocked.py over 9 recorded UNLOCKED runs gives identical statuses before (a2c720a) and after the fix, 9/9; every real sample carries a front pid (e.g. samples=751 with a front pid=751) and every restored window holds the operator's pid | pass | `rvf1-coder/replay-unlocked-compare.txt` |
| tests-untouched diff for this wave (a2c720a..313acb1, no merge commits): abx/tests/test_it_focus.py +10/-0; stealth-check/t_abx.py +4/-2 (the no-steal gate and the restored gate in check_focus) - changed harness lines, recorded in DECISIONS.md 'Harness focus checks fail on samples with no front pid' and needing this round's verifier's ruling; no abx/abx, allowlist, pyproject or TELLS.md change, so no new CDP method or tell | pass | `rvf1-coder/tests-diff.txt` |
| integration t_abx.py at 313acb1's harness (lane A, screen locked), run 2: 121 PASS, 0 FAIL, 5 not exercised (lock only: launch restore, no-steal 'samples=2335 with a front pid=2335', 3 restored lines click e23/e8/e8), exit 0; run 1 FAILed only on the #34 wait-popup check, known flake #149 (open), popup never requested (flake.txt: popup=1 in headers.jsonl 0 times) | pass | `rvf1-coder/integration-run2.txt` |
| issue proof, unlocked machine: operator's Chrome really brought back by PID, focus checks exercised | not-exercised | screen-state.txt and screen-state-run2.txt: frontmost com.apple.loginwindow (screen locked); left for #158 as the issue says |

### rvf1-verifier — verifier round 3

gate: `{"gate": "pass", "stage": "issue-168-verify", "round": 3, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks on an unlocked machine (no-steal, restored after new-tab, launch restore) and the issue's proof that the operator's Chrome comes back by PID"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R168-1 re-check: the reviewer's unchanged blind_samples.py (every sample's front pid None, test Chrome in front from t=10) on a2c720a's harness gives 'PASS no focus steal ... samples=200', 'PASS restored ... [None, None, None, None]', gating FAILs: 0; on HEAD 3ba5e23's harness 'FAIL no focus steal ... samples=200 with a front pid=0' and 'FAIL restored ... [None, None, None, None]', gating FAILs: 2 | pass | `rvf1-verifier/repro-blind.txt` |
| R168-1 test pins the fix: test_it_focus.py at HEAD, pointed (HARNESS path only) at four harness copies: a2c720a 1 failed 9 passed (test_samples_that_never_saw_a_front_pid_fail); HEAD 10 passed; HEAD with the no-steal gate reverted to len(SAMPLES) > 10, 1 failed; HEAD with the restored gate reverted to bool(after), 1 failed | pass | `rvf1-verifier/test-pinned.txt` |
| full unit suite at HEAD 3ba5e23 (cd abx && uv run pytest -q): 551 passed, exit 0 | pass | `rvf1-verifier/pytest.txt` |
| tests-untouched diff, fix wave a2c720a..HEAD, no merge commits on the branch: abx/tests/test_it_focus.py +10/-0; stealth-check/t_abx.py +4/-2 (no-steal gate, restored gate). Changed harness lines ruled accepted by this verifier in DECISIONS.md '#168 test-change ruling: t_abx.py focus checks need a front pid' (both new conditions imply the old ones, so the checks only fail more often). No abx/abx, allowlist, pyproject, TELLS.md or skills change: no new CDP method or tell | pass | `rvf1-verifier/tests-diff.txt` |
| regression on real data: replay_unlocked.py over the 9 recorded UNLOCKED runs through a2c720a's and HEAD's harness: 9/9 identical focus statuses (the one FAIL, 9-iframes r1-coder run4, is the same before and after), and every run has samples == samples with a front pid (475..1093) | pass | `rvf1-verifier/replay-unlocked-compare.txt` |
| integration t_abx.py at HEAD 3ba5e23 (lane A, screen locked): 121 PASS, 0 FAIL, 5 not exercised (lock only: launch restore, no-steal 'samples=2270 with a front pid=2270', restored lines click e23, e8, e8), exit 0 | pass | `rvf1-verifier/integration.txt` |
| focus checks on an unlocked machine (no-steal, restored after new-tab, launch restore) and the issue's proof that the operator's Chrome comes back by PID | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); the issue leaves this for #158 |

### r2-review — correctness-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-168-review", "round": 2, "role": "correctness-reviewer", "failed_checks": [], "not_exercised": ["issue proof, unlocked machine: operator's Chrome brought back by PID, integration focus checks exercised", "integration t_abx.py"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at PR head 36ccd30 (cd abx && uv run pytest -q): 551 passed, exit 0 | pass | `r2-review/pytest.txt` |
| tests-untouched diff 8c18cf0..HEAD, no merge commits: abx/tests additions only (no removed line); stealth-check/t_abx.py changed in c06b6ee, ccc45c1 (ruled accepted, DECISIONS.md:1513) and 313acb1 (ruled accepted, DECISIONS.md:1546); 76c1826 and 9140894 add test lines only. Every changed test line is ruled. No change to abx/abx, test_allowlist.py, pyproject, uv.lock, TELLS.md or skills vs origin/main 24b0d8d (= merge-base), so no new CDP method or automation tell; code unchanged since 313acb1 except DECISIONS.md | pass | `r2-review/tests-diff.txt` |
| issue proof, dry check on recorded data at HEAD: the #106 r2-verifier run (101 commands, 1441 samples, Chrome frontmost during each new-tab click): no stolen entry, 3 INFO lines (click e19, e8, e8), 3 restored PASS, exit 0; with Chrome left in front after click 0/1/2 until the harness restore, exactly that click's restored line FAILs ('harness restores within 1 s: 1') | pass | `r2-review/replay-head.txt` |
| issue proof, unlocked machine: operator's Chrome brought back by PID, integration focus checks exercised | not-exercised | Every integration run in this PR was on a locked screen (rvf1-verifier/screen-state.txt: com.apple.loginwindow); the issue leaves this for #158 |
| integration t_abx.py | not-exercised | Not rerun by the reviewer (lane A is the verifier's). rvf1-verifier/integration.txt ran at 3ba5e23: 121 PASS, 0 FAIL, 5 not exercised (lock only), exit 0; harness and abx code are identical at HEAD (tests-diff.txt, last section) |

Findings:
- **R168-3** (should-fix) Both say the R168-1 harness lines still await a ruling ('The two changed t_abx.py lines need the next verifier's ruling'; 'R168-1 gate lines await a ruling'). The rvf1 verifier ruled them accepted at DECISIONS.md:1546. REPORT.md was last written at 3ba5e23, before that ruling, and has no rvf1-verifier table. A cold reader or the gatekeeper reading the report would see an unruled test change, which Severity (e) makes blocking. The merge rule also wants the report's table to carry the final verifier's checks. — r2-review/stale-ruling.txt (REPORT.md:44 and PR body:34 quoted; REPORT.md last commit 3ba5e23; the only rvf1 table is rvf1-coder at REPORT.md:136)
