# REPORT — #72 Probe + t_abx.py: assert KeyboardEvent.location == 1 on modifier keys (TELLS C13)

Closes #72

**Status (loop-4 gatekeeper, HEAD 05e7715 on origin/main b2feab3): not merged, PR back to draft.** Merging main
forced one test-line change, C13's `check(ALL_CHECKS[75], ...)` to `check(ALL_CHECKS[104], ...)`, because main's
`[75]` is now a #106 check. Nobody has ruled on it yet, so it is blocking (G4-1, `loop4-gatekeeper/tests-diff.txt`).
Next: one verifier round that rules on it in `DECISIONS.md` and runs `t_abx.py` at this head. Then merge.

## What changed
- `stealth-check/www/probe.js`: every keydown/keyup logs `loc` (`KeyboardEvent.location`).
- `stealth-check/t_abx.py`: `abx press Control+Alt+Meta+Shift+End` (sends all four left modifiers) and a probe-wide
  check "probe: left Shift/Meta/Control/Alt report location 1, every other key 0 (C13)" over every key event.
- `TELLS.md`: C13 TODO -> TESTED locally. `DECISIONS.md`: #72 entries. No abx code, CDP method or allowlist change
  (the fix is already in `human._ev`, unit-tested by `test_focus.py::test_left_modifiers_carry_location_1`).

## Proof (Done-when)
Last run at main 95cf648, not yet at 05e7715:
1. Green: C13 PASS, Alt/Control/Meta/Shift keydown+keyup location 1, every other key 0, 120 key events, `bad=[]`.
   Evidence: `loop3-r1-verifier/integration.txt` line 80.
2. Red: with main's probe.js, C13 FAILs (`loc=None`). Evidence: `loop3-r1-verifier/red-run.txt`.
3. Can fail on abx: with `location: 1` removed from `human._ev`, C13 FAILs with the modifiers at 0. Evidence:
   `loop3-r1-verifier/mutation-run.txt`.
4. Main vs branch at 95cf648: regressions `[]`. Evidence: `loop3-r1-verifier/compare.txt`.
5. Unit suite after merging b2feab3: 474 passed. Evidence: `loop4-gatekeeper/rebased-tests.txt`.

## Unproven / not-exercised
- C13 and the main-vs-branch run at 05e7715 (needs a lane-A `t_abx.py` run). Inferred to pass, not run: every abx key
  event is still built by `human._ev` (`abx/abx/page.py` `keys`/`type_text`).
- Focus/frontmost checks: screen locked in every earlier run. The diff touches no launch or focus code.

## Decisions made without you
- Coder: `End` as the key under the four-modifier `press`; location gated over the whole run (non-modifiers must be 0).
- Loop-3 verifier: accepted the `ALL_CHECKS[51]` -> `[75]` index change from the rebase.
- Loop-4 gatekeeper: reconciled the diverged branch by merging the pushed head 671dd40 (tree unchanged, 74aaa3c),
  with no force-push; merged main (05e7715); turned the PR back to draft over G4-1.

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

### review2 — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-72-review-loop3", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on HEAD 987c625 (rebased on origin/main 95cf648, the current tip): 333 passed | pass | `review2/unit.txt` |
| tests untouched after the rebased tests commit 9181a7c (empty diff over abx/tests and t_abx.py); no abx code or allowlist change vs main (empty diff over abx/) | pass | `review2/tests-diff.txt` |
| issue proof (raw files opened, not re-run): C13 PASS on branch with Alt/Control/Meta/Shift keydown+keyup loc 1, bad=[], 120 key events; FAIL with main's probe.js (loc None); FAIL with human._ev location:1 removed (loc 0) | pass | `review2/../loop3-r1-verifier/integration.txt` |
| main-vs-branch regression (raw files opened, not re-run): main 74 PASS / 3 lock FAIL, branch 75 PASS / 3 lock FAIL, regressions [] | pass | `review2/../loop3-r1-verifier/compare.txt` |
| integration focus/frontmost checks | not-exercised | reviewer did not run t_abx.py; loop3-r1-verifier/screen-state.txt shows com.apple.loginwindow before all 4 runs; the diff touches no launch or focus code |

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
