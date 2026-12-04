# Issue #77: TELLS.md D1 states what is tested

Closes #77

## What changed
- `TELLS.md` D1: the Test column now names `abx/tests/test_pace.py::test_sample_gap_lognormal` (gap medians,
  0.3 ≤ CV ≤ 0.6) and `test_gap_medians` (Pacer medians, 0.3 ≤ CV ≤ 0.6). Status changes from `TODO` to
  `TESTED (unit: gap CV/medians); per-window caps TODO (#12)`.
- `abx/tests/test_pace.py`: 3 added lines in `test_gap_medians` (lines 129-131) assert 0.3 ≤ CV ≤ 0.6 on the gaps the
  real `Pacer.after` path returns, for both `open` and `act`. Added in fix wave ca2cf0f for verifier finding V1:
  before it, `Pacer.after` returning a constant gap (CV 0, exactly `beh.timing.regular`) passed every test.
  Add-only, so no `DECISIONS.md` ruling is needed. No production code changed.

## Proof
| check | result | evidence file |
|---|---|---|
| Done-when: D1 status is exactly the required text, names both tests, both exist and pass (branch ca2cf0f) | pass | `r2-verifier/proof-branch.txt` |
| The same proof fails on origin/main 1ec5375 (D1 `TODO`, no test named) | pass | `r2-verifier/proof-main.txt` |
| V1 closed: constant-gap mutation of `Pacer.after` passed before the fix wave, now fails `test_gap_medians` (`AssertionError: 0.0`) | pass | `rf1-coder/v1-repro-before.txt`, `rf1-coder/v1-repro-after.txt`, `r2-verifier/v1-mutation-branch.txt` |
| The new CV bound is not seed-brittle: Pacer CV 0.379..0.486 over 200 seeds × {open, act} | pass | `r2-verifier/cv-seeds.txt` |
| A low-CV mutation of `sample_gap` (sigma 0.4 → 0.04) fails the cited tests | pass | `r1-verifier/mutation-low-cv.txt` |
| Unit suite on the branch: 191 passed; on origin/main: 191 passed (no regression) | pass | `rvf1-coder/unit.txt`, `r2-verifier/unit-main.txt` |
| Tests diff vs origin/main is add-only (3 added, 0 removed/changed) | pass | `rvf1-coder/test-diff.txt` |
| Integration `stealth-check/t_abx.py` | not-exercised | not run by the brief (lane A owns its ports); no browser behaviour or CDP call changed |

## Open nits (not fixed here)
- V2: open PR #57 (`issue/12-pacing-window-caps`) rewrites the same D1 row without the unit-test names. Whichever
  merges second keeps #12's caps status and this PR's named tests.
- R2: `TELLS.md:105` coverage row for `beh.timing.*` still says "pacing design"; D1's regular-gap part is now tested.
- R3: `TELLS.md:59` D2's Test cell "same" now reads as if D1's gap-CV tests cover dwell time.

## Decisions made without you
None.

## Stage verdicts

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-77-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["tests-first red run", "integration test (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| issue proof: D1 row names test_sample_gap_lognormal and test_gap_medians and reads 'TESTED (unit: gap CV/medians); per-window caps TODO (#12)'; the named tests exist and assert 0.3 <= CV <= 0.6 | pass | `r1-coder/d1-row.txt` |
| the two tests D1 cites pass on the branch (3 passed) | pass | `r1-coder/d1-tests.txt` |
| unit suite green (cd abx && uv run pytest -q): 191 passed | pass | `r1-coder/unit.txt` |
| no test file changed (abx/tests, stealth-check/t_abx.py) vs origin/main | pass | `r1-coder/test-diff.txt` |
| tests-first red run | not-exercised | Docs-only issue: one TELLS.md row changed, no code; prose cannot have a failing test (brief: docs-only skips tests). |
| integration test (stealth-check/t_abx.py) | not-exercised | Not run by brief (lane A owns its ports); no browser behaviour changed. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-77-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch 7ccf301 (cd abx && uv run pytest -q): 191 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| issue proof (Done-when): d1_proof.py parses the D1 row, status equals 'TESTED (unit: gap CV/medians); per-window caps TODO (#12)', every test it names exists and passes (3 passed) | pass | `r1-verifier/proof-branch.txt` |
| issue proof, teeth: the cited test fails when gaps become too regular (sigma 0.4 -> 0.04, CV 0.04 < 0.3; scratch copy) | pass | `r1-verifier/mutation-low-cv.txt` |
| main-vs-branch, same reproduction: d1_proof.py on origin/main 1ec5375 fails (D1 'TODO', no test named) where the branch passes | pass | `r1-verifier/proof-main.txt` |
| main-vs-branch regression: the cited tests pass on origin/main as on the branch (3 passed each); full suite on main 191 passed | pass | `r1-verifier/d1-tests-main.txt` |
| tests untouched: git diff origin/main...HEAD -- abx/tests stealth-check/t_abx.py is empty; only TELLS.md changed outside evidence/ (no DECISIONS.md ruling needed) | pass | `r1-verifier/test-diff.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | Brief forbids it (lane A owns ports 9335/probe); the diff is one TELLS.md row, no browser behaviour changed. No integration run, so no screen-state.txt. |

Findings:
- **V1** (should-fix) The CV >= 0.3 half of D1's 'TESTED (unit: gap CV/medians)' is guarded only at sample_gap. test_gap_medians checks Pacer medians, not spread: replacing Pacer.after's sample_gap call with a constant median gap (zero CV, exactly beh.timing.regular) passes the cited tests and all 191 unit tests. The row is true today because Pacer calls sample_gap (pace.py:64, :73), but a refactor could make the real path too regular with D1 still reading TESTED. Out of scope for this docs-only issue (needs a test change); proposed as a new issue. — gap-pacer-constant.txt

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-77-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q): 191 passed, exit 0 | pass | `rf1-coder/unit.txt` |
| tests diff vs origin/main is add-only (3 lines in test_gap_medians, 0 removed/changed; no DECISIONS.md ruling needed) | pass | `rf1-coder/test-diff.txt` |
| issue proof: D1 row names test_sample_gap_lognormal and test_gap_medians, status 'TESTED (unit: gap CV/medians); per-window caps TODO (#12)' | pass | `rf1-coder/d1-row.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | Brief forbids it (lane A owns its ports); no browser behaviour changed (test + docs only). |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-77-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch ca2cf0f (cd abx && uv run pytest -q): 191 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| issue proof (Done-when): d1_proof.py on branch ca2cf0f: D1 status equals 'TESTED (unit: gap CV/medians); per-window caps TODO (#12)', names test_sample_gap_lognormal and test_gap_medians, both exist and pass | pass | `r2-verifier/proof-branch.txt` |
| main-vs-branch, same reproduction: d1_proof.py on origin/main 1ec5375 fails (D1 TODO, no test named) where branch passes; full unit suite on main 191 passed, same as branch, so no regression | pass | `r2-verifier/proof-main.txt` |
| main-vs-branch regression: full unit suite on origin/main 1ec5375 (git archive copy): 191 passed | pass | `r2-verifier/unit-main.txt` |
| tests-untouched rule: git diff origin/main...HEAD -- abx/tests stealth-check/t_abx.py is add-only (3 added, 0 removed/changed lines in test_gap_medians), so no DECISIONS.md ruling needed; only TELLS.md and test_pace.py changed outside evidence/ | pass | `r2-verifier/test-diff.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | Brief forbids it (lane A owns ports 9335/probe); the diff is one TELLS.md row plus 3 unit-test lines, no browser behaviour changed. No integration run, so no screen-state.txt. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-77-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch e45c195 (cd abx && uv run pytest -q): 191 passed, exit 0 | pass | `r1-review/unit.txt` |
| issue proof (Done-when): D1 row names test_sample_gap_lognormal and test_gap_medians, status 'TESTED (unit: gap CV/medians); per-window caps TODO (#12)'; both tests pass; each asserts 0.3 <= CV <= 0.6 (test_pace.py:59, :131) | pass | `r1-review/d1-proof.txt` |
| tests-untouched rule: git diff origin/main...HEAD -- abx/tests stealth-check/t_abx.py is add-only (3 added, 0 removed/changed); only TELLS.md and test_pace.py changed outside evidence/; no ruling needed | pass | `r1-review/test-diff.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | Brief forbids it (lane A owns ports); diff is one TELLS.md row plus 3 unit-test lines, no browser behaviour or CDP call changed. |

Findings:
- **R1** (should-fix) The PR body is stale after fix wave ca2cf0f: it says 'No code or test changed' and describes test_gap_medians as checking 'Pacer medians' only, and its evidence table cites r1-coder only (empty test diff). The branch now adds 3 assert lines to abx/tests/test_pace.py:129-131. A reader merging or reverting from the PR text would get the scope wrong. — pr-body.txt (line 5: 'No code or test changed.'); test-diff.txt (3 added lines in test_gap_medians)

### rvf1-coder — coder round 3

gate: `{"gate": "pass", "stage": "issue-77-code", "round": 3, "role": "coder", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q): 191 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| tests diff vs origin/main is add-only (3 added lines in test_gap_medians, 0 removed/changed); only TELLS.md and test_pace.py changed outside evidence/ | pass | `rvf1-coder/test-diff.txt` |
| R1: PR #86 body regenerated from REPORT.md (mentions the 3-line test addition, cites rf1-coder and r2-verifier); live body equals REPORT.md + attribution, ignoring one trailing blank line GitHub trims; the stale phrase now appears only inside the quoted R1 finding | pass | `rvf1-coder/pr-body-after.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | Brief forbids it (lane A owns its ports); this wave changes only REPORT.md and the PR body, no browser behaviour. |

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SCTd1ZDCFZrWSTTpdRWBxU
