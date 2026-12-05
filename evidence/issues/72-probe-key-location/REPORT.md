# REPORT — #72 Probe + t_abx.py: assert KeyboardEvent.location == 1 on modifier keys (TELLS C13)

Closes #72

## What changed
- `stealth-check/www/probe.js`: every keydown/keyup logs `loc` (`KeyboardEvent.location`).
- `stealth-check/t_abx.py` (tests commit 9181a7c after the loop-3 rebase, untouched since): `abx press
  Control+Alt+Meta+Shift+End` so all four left modifiers are sent, and a probe-wide check "probe: left
  Shift/Meta/Control/Alt report location 1, every other key 0 (C13)" over every key event of the run (`type`,
  `type --clear`, `press`, `select` type-ahead).
- `TELLS.md`: C13 TODO -> TESTED locally. `DECISIONS.md`: #72 entries. No abx code, CDP method or allowlist change
  (the fix already existed in `human._ev`, unit-tested by `test_focus.py::test_left_modifiers_carry_location_1`).

## Proof (Done-when), on the branch rebased onto main 95cf648
1. Green: the C13 check PASSes; Alt/Control/Meta/Shift keydown and keyup all report location 1, every other key 0,
   120 key events, `bad=[]` — `loop3-r1-verifier/integration.txt` line 80 (opened by the gatekeeper).
2. Red: the same harness with main's probe.js FAILs C13 (`loc=None`) — `loop3-r1-verifier/red-run.txt` line 85.
3. The check can fail on abx: with `human._ev`'s `location: 1` removed (scratch copy) it FAILs with the modifiers at
   0 — `loop3-r1-verifier/mutation-run.txt` line 85.
4. Main vs branch: main 74 PASS / 3 lock FAIL, branch 75 PASS / 3 lock FAIL, regressions `[]`; the only difference is
   the new check — `loop3-r1-verifier/compare.txt`.
5. Unit suite: 333 passed on the final rebased HEAD — `loop3-gatekeeper/rebased-tests.txt`.
6. Tests: diff after the tests commit is empty. The rebase changed one tests-commit line (`ALL_CHECKS[51]` ->
   `ALL_CHECKS[75]`, because main grew the list); ruled accepted by the loop-3 verifier in `DECISIONS.md` —
   `loop3-r1-verifier/tests-diff.txt`.
7. Gates: all five verdicts `pass` — `loop3-gatekeeper/gates.txt`.

## Unproven / not-exercised
- The 3 integration focus/frontmost checks: screen locked (`com.apple.loginwindow`) before every run —
  `loop3-r1-verifier/screen-state.txt`. The diff touches no launch or focus code (only the probe page, `t_abx.py`,
  `TELLS.md`, `DECISIONS.md`).
- The C13 check covers key events on probe pages only (L3V-2, nit): every abx key path goes through `human._ev`
  today (`loop3-r1-verifier/key-paths.txt`), so nothing escapes now.

## Deferred
- No follow-up issue for #72 (not at the loop cap). R72-1 and V72-1 were deferred to #92 in loop 1; triage closed
  #92 as not planned. L3V-1/RV2-1 (stale report) are fixed by this report; RV2-2 (stale DECISIONS line) is reworded.
- Out of scope, filed: #140 — t_abx.py caps check flaky when a random act gap is long (seen in
  `loop3-r1-verifier/mutation-run.txt` lines 66-67).

## Decisions made without you
- Coder: `End` as the key under the four-modifier `press` (no Chrome shortcut, harmless in the focused text field).
- Coder: gate location over the whole run (keydown and keyup; non-modifiers must be 0), not only Shift keydowns.
- Verifier (loop 3): ruled the rebase's `ALL_CHECKS[51]` -> `[75]` index change accepted.
- Gatekeeper (loop 3): merged under the merge rule with nits closed as above and the focus checks not exercised;
  reworded the stale loop-2 `DECISIONS.md` line after the reviewer's pass (text only). Recorded in `DECISIONS.md`.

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
