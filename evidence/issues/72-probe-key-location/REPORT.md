# REPORT — #72 Probe + t_abx.py: assert KeyboardEvent.location == 1 on modifier keys (TELLS C13)

## What changed
- `stealth-check/www/probe.js`: every keydown/keyup logs `loc` (`KeyboardEvent.location`).
- `stealth-check/t_abx.py` (tests commit 8bdc22c, untouched since): `abx press Control+Alt+Meta+Shift+End` so all
  four left modifiers are sent, and a probe-wide check "probe: left Shift/Meta/Control/Alt report location 1, every
  other key 0 (C13)" over every key event of the run (`type`, `type --clear`, `press`).
- `TELLS.md`: C13 TODO -> TESTED locally. No abx code, CDP method or allowlist change (the fix already existed in
  `human._ev`, unit-tested by `test_focus.py::test_left_modifiers_carry_location_1`).

## Proof (Done-when)
1. Red: the new check FAILs on the unchanged probe (`loc=None`) — `r1-coder/red.txt`.
2. Green: it PASSes on the branch; Alt/Control/Meta/Shift keydown and keyup all report location 1, 96 key events,
   `bad=[]` — `r1-coder/integration.txt`, independently re-run in `r1-verifier/integration.txt` (line 55, opened by
   the gatekeeper).
3. The check can fail: with abx's `location: 1` line removed (not committed) it FAILs with the modifiers at 0 —
   `r1-coder/mutation-run.txt`, `r1-verifier/mutation-run.txt`.
4. Main vs branch: regressions `[]`; the only difference is the new check — `r1-verifier/compare.txt` (opened by the
   gatekeeper).
5. Unit suite green (191 passed) on the branch and on the rebased branch — `r1-verifier/unit.txt`,
   `gatekeeper/rebased-tests.txt`. Tests diff after the tests commit is empty, and the tests commit only adds lines to
   `t_abx.py`, so no test-change ruling is needed — `r1-verifier/tests-diff.txt`.
6. Gates: coder, verifier, reviewer all `pass` — `gatekeeper/gates.txt`.

## Unproven / not-exercised
- The 3 integration focus/frontmost checks: screen locked (`com.apple.loginwindow`) before every run —
  `r1-coder/screen-state.txt`, `r1-verifier/screen-state.txt`. The diff touches no launch or focus code
  (only the probe page, `t_abx.py` and `TELLS.md`).

## Deferred
- Follow-up issue #92: R72-1 (press exit code not surfaced in the C13 detail) and V72-1 (probe key-log cap of 800 /
  keydown-or-keyup `seen` condition). Both nits; neither affects the check's correctness today.

## Decisions made without you
- Coder: `End` as the key under the four-modifier `press` (no Chrome shortcut, harmless in the focused text field).
- Coder: gate location over the whole run (keydown and keyup; non-modifiers must be 0), not only Shift keydowns.
- Gatekeeper: merged under the merge rule with two nits open (not at the loop cap); filed them as #92 instead of
  running a fix wave for diagnosability-only changes. Recorded in `DECISIONS.md`.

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
