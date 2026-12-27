# REPORT — #72 Probe + t_abx.py: assert KeyboardEvent.location == 1 on modifier keys (TELLS C13)

Closes #72

**Status (loop-6 gatekeeper, HEAD 5c11381a, origin/main 0594742b already merged): meets the merge rule.** The last
verifier (`r4-verifier`) and the last reviewer (`loop6-review`) both gate pass, with no blocking or should-fix
finding and no failed check (`loop6-gatekeeper/gates.txt`). The r4 verifier ruled every changed test line in
`DECISIONS.md`, and no test file changed after that round (`loop6-gatekeeper/tests-diff.txt`). The unit suite passes
at HEAD: `1201 passed in 57.64s` (`loop6-gatekeeper/rebased-tests.txt`).

## What changed
- `stealth-check/www/probe.js`: every keydown and keyup logs `loc` (`KeyboardEvent.location`).
- `stealth-check/t_abx.py`: one `abx press Control+Alt+Meta+Shift+End` step, which sends all four left modifiers, and
  one probe-wide check over every key event: "probe: left Shift/Meta/Control/Alt report location 1, every other key
  0 (C13)". The check passes that name as text.
- `abx/tests/test_it_c13_name.py`: fails when C13 is read by index or is not reported by exactly one `check()` call.
- `TELLS.md`: C13 moves from TODO to TESTED locally. `DECISIONS.md`: the #72 entries and test-line rulings.
- No abx code, CDP method or allowlist change, so no new tell (`r4-verifier/branch-vs-main.txt`). The behaviour
  already lives in `human._ev` and is unit-tested by `test_focus.py::test_left_modifiers_carry_location_1`.

## Proof (Done-when)
1. Green at 48268999 (main 0594742b merged; later commits add only `DECISIONS.md` and evidence). C13 PASSes once
   under its own name (`r4-verifier/name-counts.txt`; line 286 of the full `r4-verifier/integration.txt`):
   `PASS probe: left Shift/Meta/Control/Alt report location 1, every other key 0 (C13) — modifier (type, key,
   location) seen=[('d', 'Alt', 1), ('d', 'Control', 1), ('d', 'Meta', 1), ('d', 'Shift', 1), ('u', 'Alt', 1),
   ('u', 'Control', 1), ('u', 'Meta', 1), ('u', 'Shift', 1)] bad=[] key events checked=1646  [C13]`
2. The check can fail on abx. With `location: 1` removed from `human._ev`, C13 FAILs with every modifier at 0
   (`r2-verifier/mutation-run.txt` line 63, head 589b447): `seen=[('d', 'Alt', 0), ('d', 'Control', 0), ...]`.
3. Red with main's probe (`loop3-r1-verifier/red-run.txt` line 29): `seen=[('d', 'Alt', None), ...]`.
4. Main vs branch, back to back on the same ports (`r4-verifier/compare.txt`):
   `main: {'PASS': 303, 'NOT-EXERCISED': 20, 'INFO': 1556}  branch: {'PASS': 304, 'NOT-EXERCISED': 20, 'INFO': 1557}`
   and `regressions (PASS on main, not all PASS on branch): []`. The one status difference is the new C13 PASS.
5. The name test passes at HEAD and fails on four mutated copies of `t_abx.py` (`r4-verifier/red.txt`):
   `by index [306] (C13's index now): FAIL`, `by index [222] (...): FAIL`, `C13 call duplicated: FAIL`,
   `C13 name dropped from ALL_CHECKS: FAIL`.

## Unproven / not-exercised
- Focus/frontmost checks: the screen was locked before both integration runs (`r4-verifier/screen-state.txt`,
  `bundleID="com.apple.loginwindow"`). The diff touches no abx code, so no launch or focus code.
- The mutation and red runs come from earlier heads. The C13 condition and the probe's `loc` field have not changed
  since.
- The drawer check reports its one name twice on main and on the branch alike (#481).

## Deferred
- None. No should-fix finding is open, and the only not-exercised item is the focus checks the locked screen forces.

## Nits
- L6R-1 (`loop6-review`): REPORT.md and the PR body called the test-line rulings pending. This report and the
  updated PR body fix it.
- L6R-2 (`loop6-review`) and R4V-1 (`r4-verifier`): `test_it_c13_name.py` pins the form of C13's call. Once PR #480
  (#374, every `check()` passes its own name) merges, its name tests cover C13, and the merge of #480 can drop this
  file with a ruling in `DECISIONS.md`.

## Decisions made without you
- Coder: `End` as the key under the four-modifier `press`, and location gated over the whole run (non-modifiers must
  be 0).
- Verifiers accepted each forced index move, [51]->[75]->[104]->[217]->[219]->[222], and the switch to the name as
  text (112268ae).
- Loop-4 gatekeeper: reconciled the diverged branch by merging rather than force-pushing.
- Loop-5 gatekeeper: merged main dd3b3f3b and moved C13 to `[222]`. Left the PR draft over G5-1. Filed #374 in place
  of the four near-identical by-name proposals.
- Loop-6 c2 coder: keyed C13 by name before #374 merged.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-72-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red: new C13 check FAILs on the tests commit (probe does not log location; loc=None) | pass | `r1-coder/red.txt` |
| issue proof: t_abx.py 'probe: left Shift/Meta/Control/Alt report location 1, every other key 0 (C13)' PASSes; all four modifiers seen with loc 1 on keydown and keyup, 96 key events, bad=[] | pass | `r1-coder/integration.txt` |
| check can fail: with human.py's location:1 line removed (mutation.diff, not committed) the C13 check FAILs (modifiers loc 0) | pass | `r1-coder/mutation-run.txt` |
| integration run: every non-focus check PASS (50 PASS; the 3 FAILs are lock-forced NOT EXERCISED lines) | pass | `r1-coder/integration.txt` |
| integration focus/frontmost checks | not-exercised | screen-state.txt: frontmost=com.apple.loginwindow (screen locked) before every run |
| unit suite (191 passed) | pass | `r1-coder/unit.txt` |
| tests untouched after the tests commit (empty diff) | pass | `r1-coder/tests-diff.txt` |
| main-vs-branch: red.txt is main's abx+probe with the new check (49 PASS; FAILs = C13 + 3 lock-forced), integration.txt the branch (50 PASS; FAILs = 3 lock-forced); no other check changed | pass | `r1-coder/red.txt` |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-72-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (191 passed) | pass | `r1-verifier/unit.txt` |
| tests untouched after tests commit 8bdc22c (git diff 8bdc22c HEAD -- abx/tests stealth-check/t_abx.py is empty) | pass | `r1-verifier/tests-diff.txt` |
| integration run on branch: 50 PASS; the 3 FAILs are lock-forced NOT EXERCISED focus lines | pass | `r1-verifier/integration.txt` |
| issue proof: C13 check PASSes, Shift/Meta/Control/Alt keydown+keyup all loc 1, 96 key events, bad=[] | pass | `r1-verifier/integration.txt` |
| issue proof: the check can fail - with human.py location:1 removed (mutation.diff, scratch copy only) C13 FAILs with all modifiers loc 0 | pass | `r1-verifier/mutation-run.txt` |
| main-vs-branch regression: origin/main 1ec5375 run 49 PASS/3 lock-forced FAIL vs branch 50 PASS/3 lock-forced FAIL; only difference is the new C13 check; no regressions | pass | `r1-verifier/compare.txt` |
| integration focus/frontmost checks | not-exercised | screen-state.txt: frontmost=com.apple.loginwindow (screen locked) before each of the 3 runs |

Nits:
- **V72-1** The C13 check is probe-wide over the logged key events, but probe.js silently stops logging after 800 key events per page; and the 'seen' condition is satisfied by a keydown OR keyup per modifier. Today 96 events are logged and both keydown and keyup of all four modifiers are present, so nothing is missed now; a future harness that types much more on one page could drop the press events out of the log and fail the check for an unrelated reason. — integration.txt line 55 (key events checked=96)

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-72-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD 131be8e (191 passed) | pass | `r1-review/unit.txt` |
| tests untouched after tests commit 8bdc22c (empty diff) | pass | `r1-review/tests-diff.txt` |
| issue proof (reviewed, not re-run): C13 check FAILs on unchanged probe (loc=None, red.txt:56), PASSes on branch with all four modifiers d+u loc 1 and bad=[] (r1-coder/integration.txt:55, r1-verifier/integration.txt:55), FAILs with abx's location:1 removed (r1-coder/mutation-run.txt:55) | pass | `r1-review/../r1-verifier/integration.txt` |
| main-vs-branch regression (reviewed, not re-run): regressions [] ; only difference is the new C13 check | pass | `r1-review/../r1-verifier/compare.txt` |
| no abx code / CDP method / allowlist change in the PR | pass | `r1-review/pr-code-diff.txt` |
| integration focus/frontmost checks | not-exercised | not re-run by reviewer; coder and verifier screen-state.txt show com.apple.loginwindow (screen locked) |

Nits:
- **R72-1** The new `abx press Control+Alt+Meta+Shift+End` step ignores its exit code and the wait_for result; if the press itself fails (parse error, non-zero exit), the only symptom is the probe-wide C13 check ~180 lines later reporting Alt/Control missing from `seen`, with no exit code in its detail. The check still fails correctly, so this is diagnosability only. — t_abx.py:518 `r = abx("press", "Control+Alt+Meta+Shift+End")` followed by a bare `wait_for(...)`; C13 detail (t_abx.py:699) prints seen/bad/count only

### loop3-r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-72-verify-loop3", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the rebased branch (onto origin/main 95cf648): 333 passed | pass | `loop3-r1-verifier/unit.txt` |
| tests untouched after the tests commit 9181a7c (diff empty); the tests commit's only changed line across the rebase is ALL_CHECKS[51] -> [75], ruled in DECISIONS.md | pass | `loop3-r1-verifier/tests-diff.txt` |
| integration run on the rebased branch: 75 PASS; the 3 FAILs are lock-forced NOT EXERCISED focus lines | pass | `loop3-r1-verifier/integration.txt` |
| issue proof: C13 check PASSes - Alt/Control/Meta/Shift keydown and keyup all location 1, every other key 0, 120 key events (index.html typebox 96 + select.html type-ahead 24), bad=[] | pass | `loop3-r1-verifier/integration.txt` |
| issue proof: same harness with main's probe.js (red.diff) FAILs C13 with loc=None; the only non-lock FAIL | pass | `loop3-r1-verifier/red-run.txt` |
| issue proof: the check can fail on abx - with human._ev's location:1 removed (mutation.diff, scratch copy) C13 FAILs with all modifiers at 0 | pass | `loop3-r1-verifier/mutation-run.txt` |
| main-vs-branch regression: origin/main 95cf648 74 PASS / 3 lock FAIL vs branch 75 PASS / 3 lock FAIL; only difference is the new C13 check; regressions [] | pass | `loop3-r1-verifier/compare.txt` |
| integration focus/frontmost checks | not-exercised | screen-state.txt: frontmost=com.apple.loginwindow (screen locked) before each of the 4 runs |

Nits:
- **L3V-1** REPORT.md and the loop-2 DECISIONS entry are stale after the rebase: they cite 191 unit tests on 1ec5375 (now 333 on 95cf648), 96 key events (now 120), say the PR was 'Merged by the burn-down gatekeeper' (it was not; push refused) and defer V72-1/R72-1 to #92 (closed by triage). The Done-when proof itself still holds on the new raw files. — unit.txt (333 passed), integration.txt line 80 (key events checked=120), gh issue list: '92 CLOSED'
- **L3V-2** The C13 check covers key events on probe pages only (index.html, select.html). fields.html (snapshot #105 typing) and showmodal/stackedmodal/waitpopup do not load probe.js, so their keys are unchecked. Every abx key path goes through human._ev (key-paths.txt), so no gap in abx today; a future key path used only on non-probe pages would escape. V72-1 (800-event cap) also still applies; now 96 events on the busiest page. — key-paths.txt; grep -l probe.js stealth-check/www/* excludes fields.html, showmodal.html, stackedmodal.html, waitpopup.html

### review2 — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-72-review-loop3", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on HEAD 987c625 (rebased on origin/main 95cf648, the current tip): 333 passed | pass | `review2/unit.txt` |
| tests untouched after the rebased tests commit 9181a7c (empty diff over abx/tests and t_abx.py); no abx code or allowlist change vs main (empty diff over abx/) | pass | `review2/tests-diff.txt` |
| issue proof (raw files opened, not re-run): C13 PASS on branch with Alt/Control/Meta/Shift keydown+keyup loc 1, bad=[], 120 key events; FAIL with main's probe.js (loc None); FAIL with human._ev location:1 removed (loc 0) | pass | `review2/../loop3-r1-verifier/integration.txt` |
| main-vs-branch regression (raw files opened, not re-run): main 74 PASS / 3 lock FAIL, branch 75 PASS / 3 lock FAIL, regressions [] | pass | `review2/../loop3-r1-verifier/compare.txt` |
| integration focus/frontmost checks | not-exercised | reviewer did not run t_abx.py; loop3-r1-verifier/screen-state.txt shows com.apple.loginwindow before all 4 runs; the diff touches no launch or focus code |

Nits:
- **RV2-1** REPORT.md (pasted into the PR body) is stale after the loop-3 rebase: it names tests commit 8bdc22c (now 9181a7c), 191 unit tests (now 333), 96 key events (now 120), says the gatekeeper merged the PR, and defers R72-1/V72-1 to #92, which triage closed as NOT_PLANNED. The Done-when proof it rests on still holds in loop3-r1-verifier/. Same as L3V-1; repeated because the merge rule (4) reads this file. — REPORT.md lines quoted; review2/unit.txt (333 passed); loop3-r1-verifier/integration.txt C13 line (key events checked=120); gh issue view 92 -> CLOSED NOT_PLANNED
- **RV2-2** The loop-2 entry still says 'Merged by the burn-down gatekeeper ... Deferred to #92'; both are false. The correction is appended at DECISIONS.md:628, so a cold reader gets it right only if they read the next entry. — DECISIONS.md:617 vs :628; gh pr view 91 -> state OPEN

### loop4-gatekeeper — gatekeeper round 1

gate: `{"gate": "fail", "stage": "issue-72-gatekeeper-loop4", "round": 1, "role": "gatekeeper", "failed_checks": ["tests-untouched diff: branch commits after tests commit 9181a7c touch no test file (empty); merge 74aaa3c's resolution keeps the loop-3-ruled ALL_CHECKS[75]; merge 05e7715's resolution changes ALL_CHECKS[75] -> ALL_CHECKS[104], not yet ruled"], "not_exercised": ["issue proof (C13 PASS / red / mutation) at this head 05e7715", "integration run and main-vs-branch regression run at 05e7715 vs origin/main b2feab3"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on HEAD 05e7715 after git merge origin/main (b2feab3): 474 passed | pass | `loop4-gatekeeper/rebased-tests.txt` |
| tests-untouched diff: branch commits after tests commit 9181a7c touch no test file (empty); merge 74aaa3c's resolution keeps the loop-3-ruled ALL_CHECKS[75]; merge 05e7715's resolution changes ALL_CHECKS[75] -> ALL_CHECKS[104], not yet ruled | fail | `loop4-gatekeeper/tests-diff.txt` |
| issue proof (C13 PASS / red / mutation) at this head 05e7715 | not-exercised | gatekeeper runs the unit suite only; the proof was last run at 95cf648 (../loop3-r1-verifier/integration.txt line 80). Needs a t_abx.py run at 05e7715 in lane A. |
| integration run and main-vs-branch regression run at 05e7715 vs origin/main b2feab3 | not-exercised | gatekeeper role does not run t_abx.py (one lane at a time); last run at 95cf648: ../loop3-r1-verifier/compare.txt |

Findings:
- **G4-1** (blocking) Merging origin/main b2feab3 grew ALL_CHECKS from 75 to 104 main entries. ALL_CHECKS[75] is now main's #106 check 'back: no previous page in an adopted tab closes it, url= is its opener', so the conflict resolution changed the C13 line to check(ALL_CHECKS[104], ...). That is a changed test line in a conflict resolution. It has no verifier ruling, and the gatekeeper made it, so it cannot rule on it. Left as [75], C13 would be reported under the #106 check's name. The same class was accepted in loop 3 ([51] -> [75]). — tests-diff.txt (remerge-diff of 05e7715: '-    check(ALL_CHECKS[75], ...' '+    check(ALL_CHECKS[104], ...'); index map checked by parsing ALL_CHECKS: 105 entries, C13 string at 104, no index used twice

### loop5-r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-72-verify-loop5", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD dcd5722 (after git merge origin/main 41c5f95): 769 passed | pass | `loop5-r1-verifier/unit.txt` |
| tests-untouched diff: branch commits after tests commit 9181a7c touch no test file; the remerge-diffs of merges 05e7715 and dcd5722 each change one test line, C13's ALL_CHECKS index (75 -> 104 -> 217), ruled accepted in DECISIONS.md this round; 74aaa3c's resolution was ruled in loop 3 | pass | `loop5-r1-verifier/tests-diff.txt` |
| integration run at dcd5722, same command 4 times: repeat1 and repeat3 216 PASS / 0 FAIL / exit 0; integration and repeat2 215 PASS / 1 FAIL, the FAIL being the #34 wait-popup check, which the diff does not touch and which also FAILs on origin/main (finding V5-1, flake-34.txt) | pass | `loop5-r1-verifier/repeat1.txt` |
| issue proof: C13 'probe: left Shift/Meta/Control/Alt report location 1, every other key 0' PASSes under its own name in 4 of 4 branch runs: Alt/Control/Meta/Shift keydown and keyup all location 1, 258 key events, bad=[] | pass | `loop5-r1-verifier/integration.txt` |
| issue proof: the gate catches abx - with human._ev's location:1 removed (mutation.diff) C13 FAILs, every modifier at location 0, and it is the run's only FAIL | pass | `loop5-r1-verifier/mutation-run.txt` |
| main-vs-branch regression run (origin/main 41c5f95 vs dcd5722, lane A2): no check PASSes on main and fails on the branch; differences are the new C13 PASS and #164 RV1 (FAIL on main, PASS on branch); every branch ALL_CHECKS name is reported exactly once except one that main also never reports (#270) | pass | `loop5-r1-verifier/compare.txt` |
| focus/frontmost checks in t_abx.py | not-exercised | screen-state.txt: frontmost=com.apple.loginwindow (screen locked) before all 6 runs |

Findings:
- **V5-1** (should-fix) The #34 check FAILed in 2 of 4 runs of the same command at this head (integration, repeat2) and in the 1 origin/main run, so under the flake rule it is a finding, not a flake. It is pre-existing and not this PR's: the diff touches no tab-adoption or wait code, and main fails it the same way. Every FAIL has `wait` at 5.3-5.4 s and every PASS at 4.7-5.0 s, with no tie to load average (main failed at 2.66). That matches #149: the page opens its tab 4 s after the click, inside Chrome's roughly 5 s user-activation window. — flake-34.txt (per-run #34 line, wait time, loadavg); integration.txt, repeat2.txt, main-integration.txt (FAIL); repeat1.txt, repeat3.txt (PASS)

Nits:
- **V5-2** C13 is looked up by position, so every main merge that appends checks moves it (51 -> 75 -> 104 -> 217), and each move is a changed test line that needs a ruling. That held PR #91 back for loop 4. The same positional pattern is used for most checks in t_abx.py, so the fix is repo-wide, not this PR's. — tests-diff.txt (three remerge-diffs, each changing only the index); index-map.txt

### rf1-coder — coder round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-72-fix-wave-loop5", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 7004f07 (after git merge origin/main 2c4ac47): 771 passed | pass | `rf1-coder/unit.txt` |
| tests-untouched diff: the branch's own commits after tests commit 9181a7c touch no test file; this round's merge 7004f07 has an empty remerge-diff on abx/tests and t_abx.py; the earlier merges' C13 index changes (74aaa3c, 05e7715, dcd5722) were ruled in DECISIONS.md by the loop-3 and loop-5 verifiers; C13 is still ALL_CHECKS[217] (index-check.txt) | pass | `rf1-coder/tests-diff.txt` |
| integration run at 7004f07 (lane A2): 215 PASS, 6 not-exercised (5 lock-forced, 1 prerender, both as on main), 1 FAIL; that FAIL is the #34 wait-popup check, the reproduction of V5-1, which main fails the same way; no other FAIL | pass | `rf1-coder/integration.txt` |
| issue proof: C13 'probe: left Shift/Meta/Control/Alt report location 1, every other key 0' PASSes under its own name at 7004f07: Alt/Control/Meta/Shift keydown and keyup all location 1, 258 key events, bad=[] | pass | `rf1-coder/integration.txt` |
| main-vs-branch: no check PASSes on main and fails on the branch (main side: the loop-5 verifier's origin/main 41c5f95 run; 41c5f95..2c4ac47 changes only abx/abx/cli.py outside tests and evidence); differences are the new C13 PASS and #164 RV1 (FAIL on main, PASS here) | pass | `rf1-coder/compare.txt` |
| focus/frontmost checks in t_abx.py | not-exercised | screen-state.txt: frontmost=com.apple.loginwindow (screen locked) before the run |

Findings:
- **V5-1** (should-fix) Reproduced: the #34 check FAILed again at 7004f07, so it has now failed in 4 of 7 lane-A2 runs today: 3 of 5 unmutated branch runs (this one included), the 1 main run, and 0 of 1 mutation run. New fact from the probe server's request log: in every FAIL run Chrome never requested waitpopup.html?popup=1. Inferred from that and from the next snapshot listing no new tab: the page's window.open opened no tab, so abx had nothing to adopt. In every PASS run the request came 5.05-5.41 s after the click command started. The verifier's wait-time split does not hold: the mutation run PASSed with wait at 5.33 s. The fault is the page's timing against Chrome's popup rule (window.open 4 s after the click, inside the roughly 5 s user-activation window). It is not in abx's tab adoption. PR #91 does not touch that path: no abx, skill or waitpopup.html change, check_wait_popup is identical to main, and waitpopup.html does not load probe.js. — popup34.txt (per-run #34 result, timings and popup request count; script popup34.py); integration.txt line 167 (FAIL); v5-1-scope.txt (the PR diff against main leaves the #34 path untouched)

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-72-verify-loop5", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["issue proof (red: unchanged probe FAILs C13)", "focus/frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 589b447a (git merge origin/main 2c4ac47: already up to date, merge.txt): 771 passed | pass | `r2-verifier/unit.txt` |
| tests-untouched diff: branch commits after tests commit 9181a7c touch no test file; each merge's remerge-diff changes only C13's ALL_CHECKS index (51->75 in 74aaa3c, 75->104 in 05e7715, 104->217 in dcd5722; 7004f07 empty). All are ruled accepted in DECISIONS.md (loop-3 and loop-5 r1 verifiers). This round re-derived the [75]->[104] ruling's facts by parsing ALL_CHECKS at each merge: the C13 line names the C13 string every time, C13 is the last entry, no other check() uses its index, and at 05e7715 [75] would have been main's #106 back: check (index-map.txt) | pass | `r2-verifier/tests-diff.txt` |
| integration run at HEAD 589b447a (lane A2, screen locked): 216 PASS, 0 FAIL, 6 not-exercised (5 lock-forced, 1 prerender, as on main), exit 0 | pass | `r2-verifier/integration.txt` |
| issue proof (green): C13 'probe: left Shift/Meta/Control/Alt report location 1, every other key 0' PASSes under its own name: Alt/Control/Meta/Shift keydown and keyup all location 1, 258 key events checked, bad=[] | pass | `r2-verifier/integration.txt` |
| issue proof (gate catches a regression): HEAD tree with human._ev's location:1 line removed (mutation.diff) FAILs C13 in 4 of 4 runs, every modifier at location 0 over the same 258 key events | pass | `r2-verifier/mutation-run.txt` |
| issue proof (red: unchanged probe FAILs C13) | not-exercised | narrowed round; probe.js and the C13 check text are unchanged since the loop-3 red run (../loop3-r1-verifier/red-run.txt), and the fix wave's diff touches neither (fixwave-diff.txt) |
| main-vs-branch regression run: origin/main 2c4ac47 and HEAD 589b447a, same lane A2 command back to back: main 215 PASS / 0 FAIL, branch 216 PASS / 0 FAIL; the only difference is the new C13 PASS; regressions [] | pass | `r2-verifier/compare.txt` |
| focus/frontmost checks in t_abx.py | not-exercised | screen-state.txt: frontmost=com.apple.loginwindow (screen locked) before all 6 runs |

Nits:
- **V5-1** Ruled out of this PR, down from should-fix: main has the same failure, the PR diff leaves the #34 path untouched (../rf1-coder/v5-1-scope.txt, fixwave-diff.txt), and no change on this branch could fix it. This round: PASS on the branch run and the main run, FAIL in 1 of 4 mutation-tree runs (mutation-repeat3, wait 5.3 s). Main also PASSed it with wait 5.3 s, which agrees with rf1's point that wait time does not split PASS from FAIL. Tracked in open #149. — v5-1-recheck.txt; flake-rv1.txt (second section)
- **V5-2** C13 is looked up by position, so every main merge that appends checks moves it and makes a changed test line that needs a ruling (51 -> 75 -> 104 -> 217). The next one is near: #372 says main's #345 work adds a check 218. No issue tracks a by-name lookup (dedup search 'ALL_CHECKS'). The positional pattern is repo-wide, so it is not this PR's to fix. — tests-diff.txt; index-map.txt

### loop5-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-72-review-loop5", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run by the reviewer at HEAD", "focus/frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 336a4d99: 771 passed, exit 0 | pass | `loop5-review/unit.txt` |
| tests-untouched diff: the branch's own commits after tests commit 9181a7c touch no test file; the remerge-diffs of 05e7715b and dcd5722f each change only C13's ALL_CHECKS index (75->104, 104->217), 7004f078 is empty, and 74aaa3cd's resolution is the loop-3 [51]->[75] change; all are ruled accepted in DECISIONS.md (loop-3 and loop-5 r1 verifiers) | pass | `loop5-review/tests-diff.txt` |
| no code, test or doc change since the r2 verifier's head 589b447a, and no abx code, CDP method, allowlist or skill change against main, so the r2 verifier's runs apply to this head and there is no new tell | pass | `loop5-review/code-since-verifier.txt` |
| issue proof (raw files opened, not re-run): C13 PASSes under its own name at 589b447a, Alt/Control/Meta/Shift keydown and keyup location 1, 258 key events, bad=[] (line 198); with human._ev's location:1 removed it FAILs with every modifier at 0 (mutation-run.txt line 203) | pass | `loop5-review/../r2-verifier/integration.txt` |
| main-vs-branch regression run (opened, not re-run): origin/main 2c4ac47 215 PASS / 0 FAIL, branch 589b447a 216 PASS / 0 FAIL, the only difference the new C13 PASS, regressions [] | pass | `loop5-review/../r2-verifier/compare.txt` |
| integration run by the reviewer at HEAD | not-exercised | reviewer role; the r2 verifier ran t_abx.py at 589b447a and code-since-verifier.txt shows no non-evidence change since |
| focus/frontmost checks in t_abx.py | not-exercised | ../r2-verifier/screen-state.txt: frontmost=com.apple.loginwindow before all 6 runs; the diff touches no launch or focus code |

Findings:
- **R5-1** (should-fix) origin/main moved to 3ca93db0 (#345) after the r2 verifier, so the planned 'merge origin/main again' is not a no-op. #345 appends two ALL_CHECKS names and uses [217] and [218]. A trial merge conflicts in ALL_CHECKS, but the C13 call auto-merges with no conflict and still reads [217] (trial tree line 2778), the same index as #345's first check (line 1443). A resolution that keeps both list entries and touches nothing else makes C13 report its result under #345's 'type --settle: ...' name; the C13 name is never reported, #345's name is reported twice, and t_abx.py still exits 0 (#270). The correct resolution changes C13 to [219] (or to a by-name lookup), which is a changed test line in a conflict resolution: Severity (e) until a verifier rules it in DECISIONS.md. This loop's plan (merge, reviewer, gatekeeper) has no verifier after that merge, so the gatekeeper would hold an unruled test change. — tests-diff.txt, last section (git merge-tree --write-tree HEAD origin/main: exit 1, conflicts DECISIONS.md and t_abx.py; trial-tree lines 590-597 conflict, 1443 and 1445 main's [217]/[218], 2778 C13's [217]); code-since-verifier.txt (HEAD..origin/main = 3ca93db0)

Nits:
- **R5-2** REPORT.md and the PR body still say G4-1 is unruled and blocking, cite unit 474 and the proof at main 95cf648. The loop-5 verifiers ruled G4-1 and re-proved C13 at 589b447a (258 key events, mutation FAIL 4 of 4, regressions []). Merge rule (4) reads REPORT.md, so it must be regenerated before merging. — REPORT.md lines 5-8 quoted in this review; ../r2-verifier/integration.txt:198; unit.txt (771 passed)

### rvf1-coder — coder round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-72-review-fix-wave-loop5", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["test-change ruling for merge 838bb354: its remerge-diff changes one test line, C13's check(ALL_CHECKS[217]) -> [219] (the name line only moves inside the conflict block); the branch's own commits after tests commit 9181a7c touch no test file; earlier merges are ruled", "focus/frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 2, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R5-1 fix: after `git merge origin/main` (3ca93db0) at 838bb354, ALL_CHECKS has 220 names, [217] and [218] are #345's, [219] is C13, and no constant check(ALL_CHECKS[i]) index is used twice | pass | `rvf1-coder/index-check.txt` |
| R5-1 fix in the real run: in all four branch runs at 838bb354, #345's [217] and [218] and C13's [219] are each reported exactly once under their own names, all PASS; the only name never reported is [70], which main also never reports (#270) | pass | `rvf1-coder/name-counts.txt` |
| unit suite at 838bb354 (after git merge origin/main 3ca93db0): 775 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| issue proof: C13 'probe: left Shift/Meta/Control/Alt report location 1, every other key 0' PASSes under its own name in 4 of 4 branch runs at 838bb354: Alt/Control/Meta/Shift keydown and keyup all location 1, 300 key events, bad=[] | pass | `rvf1-coder/integration.txt` |
| integration at 838bb354, lane A2, 4 runs of the same command: repeat3 218 PASS / 0 FAIL exit 0; integration 217/1, repeat1 216/2, repeat2 216/2. Every FAIL is a tracked flake the diff does not touch: #164 RV1 (2 of 4) and #164 V1 (1 of 4) under #209, #34 wait-popup (2 of 4) under #149; see findings RVF1-1 and RVF1-2 | pass | `rvf1-coder/flakes.txt` |
| main-vs-branch, origin/main 3ca93db0 vs 838bb354, lane A2 back to back: main 217 PASS / 0 FAIL; the only status differences are the new C13 PASS and #164 RV1 (main PASS, branch FAIL in that pair, RVF1-1); no other check PASSes on main and fails on the branch | pass | `rvf1-coder/compare.txt` |
| branch vs main outside evidence and docs: no abx/, skills/ or other www change; only t_abx.py's C13 lines and probe.js's `loc` field, so no new CDP method and no new tell | pass | `rvf1-coder/branch-vs-main-code.txt` |
| test-change ruling for merge 838bb354: its remerge-diff changes one test line, C13's check(ALL_CHECKS[217]) -> [219] (the name line only moves inside the conflict block); the branch's own commits after tests commit 9181a7c touch no test file; earlier merges are ruled | not-exercised | a coder cannot rule its own test change (SKILL.md Gates); the next verifier rules it in DECISIONS.md, where the coder's entry '#72 rvf1 coder' records it as not yet ruled; raw diff in tests-diff.txt |
| focus/frontmost checks in t_abx.py | not-exercised | screen-state.txt and screen-state-*.txt: frontmost=com.apple.loginwindow (screen locked) before every run; the diff touches no launch or focus code |

Findings:
- **RVF1-1** (should-fix) #164 RV1 FAILed in the first branch run and in 1 of 3 repeats (repeat1); #164 V1 FAILed in repeat2. Each time the page did the right thing (Banana picked with one click, or every key in latefield2) and the key list starts with the previous `type`'s last keyup. Measured in every run that kept its probe log, 30 cases: a check FAILs exactly when that keyup is under 300 ms before the next command's t0 (FAIL 242-299 ms, PASS 309 ms and up). The harness step between the commands is a steady 65-95 ms; the spread is how long `abx type` returns after its last keyup (150-1002 ms). abx's code is the same on main and the branch, and on main's code (#345's runs) V1/RV1 fail 2 of 10 on the same boundary. So this is the #209 lead-pad flake. It is not severity (a): main does not do better on the same reproduction; the one main run passed because its tail was 326 ms. — flakes.txt (FAIL lines, load averages, gap table from rv1_gap.py over this round's runs, earlier rounds' runs and #345's main-code runs); compare.txt; branch-vs-main-code.txt
- **RVF1-2** (should-fix) The #34 wait-popup check FAILed in repeat1 and repeat2 with new tab=False from click and wait, the V5-1 signature deferred to #149 in this loop's rf1 fix wave. main's 3ca93db0 run passed it once; main failed it in the loop-5 r1 verifier's run. PR #91 leaves the #34 path untouched (branch-vs-main-code.txt). — flakes.txt (repeat1 and repeat2 FAIL lines); ../rf1-coder/verdict.json V5-1; branch-vs-main-code.txt

### rvf1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-72-review-fix-wave-verify-loop5", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| merge origin/main again: origin/main is still 3ca93db0, already merged at 838bb354; `git merge origin/main` at HEAD cc5d051a says Already up to date | pass | `rvf1-verifier/tests-diff.txt` |
| tests-untouched diff: the branch's own commits after tests commit 9181a7c touch no test file; merge 838bb354's --remerge-diff keeps both of #345's ALL_CHECKS names and changes one test line, C13's check(ALL_CHECKS[217]) -> [219]; ruled accepted in DECISIONS.md by this verifier; the earlier [75]->[104]->[217] changes were already ruled (loop-5 r1 verifier entry) | pass | `rvf1-verifier/tests-diff.txt` |
| R5-1 fixed, static: independent AST audit at HEAD, 220 ALL_CHECKS names, [217] read once (line 1440) and [218] once (1442) by #345's checks, [219] once by C13 (2775), no index used twice or out of range; branch has exactly one more constant-index check() call than main (189 vs 188) | pass | `rvf1-verifier/index-check.txt` |
| R5-1 fixed, in the real run: in all 4 branch runs, [217] and [218] (#345) and [219] (C13) are each reported exactly once under their own names, all PASS; the only name never reported is [70], same on main (#270) | pass | `rvf1-verifier/name-counts.txt` |
| unit suite at HEAD cc5d051a: 775 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| issue proof: C13 'probe: left Shift/Meta/Control/Alt report location 1, every other key 0' PASSes under its own name in 4 of 4 branch runs; first run: Alt/Control/Meta/Shift keydown and keyup all location 1, bad=[], 300 key events checked (line 201) | pass | `rvf1-verifier/integration.txt` |
| integration at HEAD, lane A2, same command 4 times: repeat2 and repeat3 218 PASS / 0 FAIL exit 0; first run's only FAIL (#164 RV1) failed 0 of 3 repeats, a flake under the rule (reported on #340); repeat1's only FAIL (#34 wait-popup) is the #149 signature, 1 of 4 runs | pass | `rvf1-verifier/flakes.txt` |
| main-vs-branch regression run, origin/main 3ca93db0 vs HEAD back to back: main 217 PASS / 0 FAIL; differences are the new C13 PASS and #164 RV1 (main PASS, branch FAIL in that pair), which then PASSed 3 of 3 branch repeats; key-window gap 287 ms on the FAIL vs the 300 ms pad, 388 ms on main's PASS, identical abx code; no other status difference | pass | `rvf1-verifier/compare.txt` |
| branch vs main outside evidence/DECISIONS: no abx/ or skills/ change, only t_abx.py's C13 lines (all added), probe.js's `loc` field and TELLS C13 row; no new CDP method, no new tell | pass | `rvf1-verifier/branch-vs-main-code.txt` |
| focus/frontmost checks in t_abx.py | not-exercised | screen-state.txt and screen-state-*.txt: frontmost com.apple.loginwindow (screen locked) before all 5 runs; the diff touches no launch or focus code |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-72-review-loop5-round2", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run by the reviewer at HEAD", "focus/frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD ddc5b5fe: 775 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests-untouched diff: the branch's own commits after tests commit 9181a7c touch no test file; the remerge-diffs change only C13's ALL_CHECKS index (74aaa3cd [51]->[75], 05e7715b [75]->[104], dcd5722f [104]->[217], 838bb354 [217]->[219]; 7004f078 empty), each ruled accepted in DECISIONS.md (lines 3192-3201, 3227-3240, 3252-3261) | pass | `r2-review/tests-diff.txt` |
| no code, test or doc change since the rvf1 verifier's tested code (838bb354): git diff 838bb354 HEAD outside evidence/ is DECISIONS.md only (+12, the ruling); so its runs apply to this head | pass | `r2-review/tests-diff.txt` |
| issue proof (raw files opened, not re-run): C13 PASSes under its own name, Alt/Control/Meta/Shift keydown and keyup all location 1, 300 key events, bad=[] (rvf1-verifier/integration.txt:201); with human._ev's location:1 removed it FAILs with every modifier at 0 (r2-verifier/mutation-run.txt:203) | pass | `r2-review/../rvf1-verifier/integration.txt` |
| main-vs-branch regression run (opened, not re-run): main 3ca93db0 217 PASS / 0 FAIL vs branch; the only differences are the new C13 PASS and #164 RV1, a #209 lead-pad flake that PASSed 3 of 3 branch repeats (name-counts.txt: repeat2/repeat3 FAIL []) | pass | `r2-review/../rvf1-verifier/compare.txt` |
| branch vs main outside evidence/DECISIONS.md: no abx/, skills/ or allowlist change, so no new CDP method and no new tell; TELLS C13 row updated to match the new check | pass | `r2-review/pr-code-diff.txt` |
| integration run by the reviewer at HEAD | not-exercised | reviewer role; the rvf1 verifier ran t_abx.py 4 times on code identical to this head (tests-diff.txt, last-ruled-merge stat) |
| focus/frontmost checks in t_abx.py | not-exercised | ../rvf1-verifier/screen-state.txt: frontmost com.apple.loginwindow (screen locked) before every run; the diff touches no launch or focus code |

Findings:
- **R2R-1** (should-fix) origin/main moved to dd3b3f3b (#346) after the rvf1 verifier, so the next `git merge origin/main` is again not a no-op: it is R5-1 a second time. #346 appends three range names to ALL_CHECKS and reads them at [219], [220] and [221]. A trial merge conflicts in ALL_CHECKS and DECISIONS.md, while the C13 call auto-merges unchanged at [219]. Resolved the way every earlier merge was (main's names, then C13 last), C13's name lands at [222] and nothing reads it, and [219] is read twice: C13 would report under #346's first range name, its own name would never be reported, and t_abx.py would still exit 0 (#270). The correct resolution moves C13 to [222]. That is a changed test line in a conflict resolution, Severity (e) until a verifier rules it, and this loop's plan (merge, reviewer, gatekeeper) has no verifier after the merge. I did not merge: a reviewer edits no code, and its own resolution would be just as unruled. — pending-merge.txt (pending_merge.py over trial tree 2242e108: 223 names, C13 at [222] read by nothing, [219] read at lines 1514 and 2854; origin/main alone: [219]-[221] read once each); tests-diff.txt tail (merge-base 3ca93db0, origin/main dd3b3f3b, merge-tree exit 1, conflicts DECISIONS.md and t_abx.py)

Nits:
- **R2R-2** R5-2 is still open. REPORT.md (last written at 777bbb86, loop 4) and the PR body still say G4-1 is unruled and blocking, cite unit 474 and the proof at main 95cf648. Every index change is now ruled and C13 is re-proved at 838bb354-equivalent code (300 key events). Merge rule (4) reads REPORT.md. — REPORT.md lines 5-8; ../rvf1-verifier/integration.txt:201; unit.txt (775 passed)

### loop5-gatekeeper — gatekeeper round 1

gate: `{"gate": "fail", "stage": "issue-72-gatekeeper-loop5", "round": 1, "role": "gatekeeper", "failed_checks": ["tests-untouched diff: the branch's own commits after tests commit 9181a7c touch no test file; merge 5e361888's remerge-diff keeps #346's three range names, puts the C13 name last and changes one test line, C13's check(ALL_CHECKS[219]) -> [222]; no verifier ruling yet"], "not_exercised": ["issue proof (C13 PASS under its own name) and integration run at 5e361888", "main-vs-branch regression run against origin/main dd3b3f3b", "focus/frontmost checks in t_abx.py"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite after git merge origin/main dd3b3f3b (merge 5e361888): 841 passed, exit 0 | pass | `loop5-gatekeeper/rebased-tests.txt` |
| tests-untouched diff: the branch's own commits after tests commit 9181a7c touch no test file; merge 5e361888's remerge-diff keeps #346's three range names, puts the C13 name last and changes one test line, C13's check(ALL_CHECKS[219]) -> [222]; no verifier ruling yet | fail | `loop5-gatekeeper/tests-diff.txt` |
| index audit of the resolution: 223 names, [219]-[221] read once each by #346's checks, [222] once by C13, no index read twice, never-read list identical to origin/main's | pass | `loop5-gatekeeper/index-check.txt` |
| issue proof (C13 PASS under its own name) and integration run at 5e361888 | not-exercised | gatekeeper role runs no t_abx.py; last run at 838bb354-equivalent code: ../rvf1-verifier/integration.txt line 201 |
| main-vs-branch regression run against origin/main dd3b3f3b | not-exercised | gatekeeper role runs no t_abx.py; last run against 3ca93db0: ../rvf1-verifier/compare.txt |
| focus/frontmost checks in t_abx.py | not-exercised | ../rvf1-verifier/screen-state.txt: com.apple.loginwindow (screen locked) before every run; the diff touches no launch or focus code |

Findings:
- **G5-1** (blocking) Main dd3b3f3b (#346) appended three range names that its checks read at [219]-[221]. git auto-merged C13's check() at [219], so C13 would have reported under #346's first range name with exit 0 (R2R-1). The resolution moved it to check(ALL_CHECKS[222], ...). That is a changed test line in a conflict resolution with no verifier ruling, and the gatekeeper made it, so it cannot rule on it. — tests-diff.txt (remerge-diff: '-    check(ALL_CHECKS[219], ...' '+    check(ALL_CHECKS[222], ...'); index-check.txt

### c2-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-72-coder-loop6", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["test-change ruling: branch commit 112268ae changes one test line, C13's check(ALL_CHECKS[222], ...) -> check(\"probe: left ... (C13)\", ...), and adds test_it_c13_name.py (added lines only); merge d6b1eb6b's remerge-diff changes no check() line (C13's name line moves to the end of ALL_CHECKS, same text); merge 5e361888's [219] -> [222] (G5-1) is still unruled", "focus/frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at d6b1eb6b (branch + git merge origin/main 0594742b): 1201 passed, exit 0 | pass | `c2-coder/unit.txt` |
| issue proof: C13 'probe: left Shift/Meta/Control/Alt report location 1, every other key 0' PASSes under its own name at d6b1eb6b, reported exactly once ([306] of 307 names): Alt/Control/Meta/Shift keydown and keyup all location 1, 1646 key events, bad=[] | pass | `c2-coder/name-counts.txt` |
| integration run at d6b1eb6b (CDP 9335, web 8771): SUMMARY 304 PASS, 0 FAIL, 20 not exercised, exit 0; the only name reported twice is the drawer check, which main also reports twice (#481) | pass | `c2-coder/integration.txt` |
| main-vs-branch: origin/main 0594742b (303 PASS, 0 FAIL, 20 not exercised, exit 0) vs d6b1eb6b back to back, same command and ports; the only status difference is the new C13 PASS; regressions [] | pass | `c2-coder/compare.txt` |
| branch vs main outside evidence and DECISIONS.md: TELLS.md C13 row, probe.js `loc`, t_abx.py C13 step and check, test_it_c13_name.py; no abx/abx, skills or allowlist change, so no new CDP method or tell | pass | `c2-coder/branch-vs-main-code.txt` |
| test-change ruling: branch commit 112268ae changes one test line, C13's check(ALL_CHECKS[222], ...) -> check("probe: left ... (C13)", ...), and adds test_it_c13_name.py (added lines only); merge d6b1eb6b's remerge-diff changes no check() line (C13's name line moves to the end of ALL_CHECKS, same text); merge 5e361888's [219] -> [222] (G5-1) is still unruled | not-exercised | a coder cannot rule its own test change (SKILL.md Gates); the next verifier rules both in DECISIONS.md, where the entry '#72 c2 coder' records them as not yet ruled; raw diffs in tests-diff.txt |
| focus/frontmost checks in t_abx.py | not-exercised | screen-state.txt and screen-state-main-integration.txt: frontmost=com.apple.loginwindow (screen locked) before both runs; the diff touches no launch or focus code |

Nits:
- **C2-1** The by-name fix (#374) has not merged: its PR #480 is OPEN, held for a fix wave (R2-1). C13 is keyed by name in this PR anyway, in the same form #480 gives every call (check("<name>", ...)), so #480's two name tests pass on C13 when it merges. Main's #279 check already passes its name as text, so this adds no second convention. — gh pr view 480: state OPEN, mergedAt null; tests-diff.txt; red.txt

### r4-verifier — verifier round 4

gate: `{"gate": "pass", "stage": "issue-72-verifier-loop6", "round": 4, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 48268999 (origin/main 0594742b already merged, origin/main unchanged at the end of this round): 1201 passed, exit 0 | pass | `r4-verifier/unit.txt` |
| tests-untouched diff: the branch's own commits after tests commit 9181a7c1 touch a test file once, 112268ae (C13's check() passes its name as text; test_it_c13_name.py added lines only); merge 5e361888 changes C13's [219] -> [222] (G5-1); merge d6b1eb6b changes no check() line, only moves the C13 name line below main's 84 new names; merge 7004f078 touches no test file; earlier merges were ruled before. All three unruled changes ruled accepted by this verifier in DECISIONS.md ('#72 test-line rulings for merge 5e361888, commit 112268ae and merge d6b1eb6b') | pass | `r4-verifier/tests-diff.txt` |
| fix wave's own test: test_it_c13_name.py passes at HEAD and fails on four mutated copies of t_abx.py (C13 read as ALL_CHECKS[306], as [222], call duplicated, name dropped from ALL_CHECKS) | pass | `r4-verifier/red.txt` |
| issue proof: C13 'probe: left Shift/Meta/Control/Alt report location 1, every other key 0' PASSes under its own name at 48268999, reported exactly once ([306] of 307 names): Alt/Control/Meta/Shift keydown and keyup all location 1, bad=[], 1646 key events checked (integration.txt line 286) | pass | `r4-verifier/name-counts.txt` |
| integration run at HEAD 48268999 (CDP 9335, web 8771, load 4.39 at start): SUMMARY 304 PASS, 0 FAIL, 20 not exercised, exit 0; the only name reported twice is the drawer check, which main also reports twice (#481) | pass | `r4-verifier/integration.txt` |
| main-vs-branch regression run: origin/main 0594742b (303 PASS, 0 FAIL, 20 not exercised, exit 0; load 7.32 at start) right after the branch run, same command and ports; the only status difference is the new C13 PASS; regressions []; no FAIL line on either side | pass | `r4-verifier/compare.txt` |
| branch vs main outside evidence and DECISIONS.md: TELLS.md C13 row, probe.js `loc` field, t_abx.py C13 name, press step and check, test_it_c13_name.py; no abx/abx, skills or allowlist change, so no new CDP method or tell | pass | `r4-verifier/branch-vs-main.txt` |
| focus/frontmost checks in t_abx.py | not-exercised | screen-state.txt and screen-state-main-integration.txt: bundleID com.apple.loginwindow (screen locked) before both runs; the PR diff touches no launch or focus code |

Nits:
- **R4V-1** When PR #480 (#374, every check() passes its own name) merges, its name tests cover C13 too, and this C13-only test duplicates them. It could be deleted in that merge. It costs nothing until then. — gh pr view 480: OPEN; red.txt shows the test does its job today

### loop6-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-72-review-loop6", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD cdc48766 (origin/main 0594742b already merged): 1201 passed, exit 0 | pass | `loop6-review/unit.txt` |
| tests-untouched diff at HEAD: the branch's own commits after tests commit 9181a7c1 change one test line (112268ae, C13's check() passes its name as text) and add test_it_c13_name.py; each merge's remerge-diff changes only C13's index ([51]->[75]->[104]->[217]->[219]->[222]) or moves its ALL_CHECKS name line with the same text; every changed line has a verifier ruling in DECISIONS.md (loop-3, loop-5, rvf1 and loop-6 r4 entries) | pass | `loop6-review/tests-diff.txt` |
| issue proof re-read from the r4 verifier's raw files: C13 PASS once under its own name at 48268999, all four left modifiers at location 1 on keydown and keyup, bad=[] (full raw integration.txt line 286); C13 FAIL with abx's location fix removed (r2-verifier/mutation-run.txt line 63) and with main's probe (loop3-r1-verifier/red-run.txt line 29); the code diff since 48268999 is DECISIONS.md only | pass | `loop6-review/../r4-verifier/name-counts.txt` |
| main-vs-branch regression run (r4 verifier, main 0594742b, same ports): regressions [], no FAIL on either side; origin/main has not moved since | pass | `loop6-review/../r4-verifier/compare.txt` |

Nits:
- **L6R-1** REPORT.md and the PR body still say the branch is 'ready for the verifier' and that two test changes 'wait for a verifier ruling'. The r4 verifier ruled all three accepted in DECISIONS.md (commit cdc48766), and REPORT.md has no r4-verifier section. A reader of the PR sees an open blocker that is closed. — REPORT.md line 5: '**Status (loop-6 c2 coder, ...): ready for the verifier.**'; line 9: 'Two test changes wait for a verifier ruling'; ../r4-verifier/verdict.json summary: 'I ruled all three unruled test changes accepted in DECISIONS.md'
- **L6R-2** The test pins the form of C13's call (an ast.Constant first argument), not only the behaviour (C13 reported under its own name). A refactor to check(C13_NAME, ...) reports the same name and fails this test. At runtime, fail_unreported() (stealth-check/t_abx.py:117) already FAILs an ALL_CHECKS name nothing reported. Same conclusion as R4V-1: delete it when PR #480 merges, since #480's name tests cover every call. — test_it_c13_name.py:18 'by_text = [a for a in firsts if isinstance(a, ast.Constant) and a.value == C13]'; t_abx.py:117-121 fail_unreported(); origin/issue/374-check-by-name has no ALL_CHECKS[i] reads

### loop6-gatekeeper — gatekeeper round 1

gate: `{"gate": "pass", "stage": "issue-72-gatekeeper-loop6", "round": 1, "role": "gatekeeper", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite after git merge origin/main (already up to date: origin/main 0594742b is in HEAD 5c11381a): 1201 passed, exit 0 | pass | `loop6-gatekeeper/rebased-tests.txt` |
| tests-untouched diff at HEAD 5c11381a: no test file changed since cdc48766, the head the r4 verifier and loop-6 reviewer checked; 112268ae and every merge's changed test line have a verifier ruling in DECISIONS.md | pass | `loop6-gatekeeper/tests-diff.txt` |
| issue proof (spot-checked): C13 PASS once under its own name at 48268999, all four left modifiers at location 1, bad=[], 1646 key events; the code diff since 48268999 is DECISIONS.md and evidence only | pass | `loop6-gatekeeper/../r4-verifier/name-counts.txt` |
| integration run at 48268999 (spot-checked): SUMMARY 304 PASS, 0 FAIL, 20 not exercised, exit 0 | pass | `loop6-gatekeeper/../r4-verifier/integration.txt` |
| main-vs-branch regression run against origin/main 0594742b, still main's head (spot-checked): regressions [], no FAIL line on either side | pass | `loop6-gatekeeper/../r4-verifier/compare.txt` |
| focus/frontmost checks in t_abx.py | not-exercised | ../r4-verifier/screen-state.txt: bundleID com.apple.loginwindow (screen locked) before the integration runs; the PR diff touches no abx code, so no launch or focus code |
