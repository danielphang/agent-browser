# Issue #81: t_abx.py reports lock-forced focus checks as NOT-EXERCISED, not FAIL + exit 1

**Outcome: merged by the loop-3 gatekeeper under the merge rule (PR #84).** Closes #81.

## What changed

- `stealth-check/t_abx.py`: when the screen is locked (frontmost app before launch is `com.apple.loginwindow`),
  the gating focus/front-app checks get a new status, `NOT-EXERCISED`, instead of `FAIL`. They still return
  `False`, so they never count as a pass. Which checks qualify has not changed. The exit-code rule moved into
  `exit_code()` and still exits 1 only on a `FAIL`. The SUMMARY line comes from `summary()` and now also counts
  `N not exercised`. Exit 2 on a setup error is unchanged.
- `abx/tests/test_it_status.py` (new, added lines only): status, return value, exit code and exact summary in
  the locked and unlocked cases.
- `README.md`: the docs now describe the NOT-EXERCISED status and the exit-code meaning.
- No `abx/abx` change, no new CDP method, no new tell.

## Proof

- On local probe pages with the screen locked, the branch ends `SUMMARY: 74 PASS, 0 FAIL, 3 not exercised, 92 INFO; exit 0`
  (`r1-verifier/integration.txt`).
- Main `95cf648` on the same pages ends `SUMMARY: 74 PASS, 3 FAIL, 92 INFO; exit 1`
  (`r1-verifier/main-integration.txt`). Both runs have the same 169 check names, and only the 3 lock-forced focus
  checks differ: FAIL on main, NOT-EXERCISED on the branch (`r1-review2/proof-recheck.txt`).
- A forced real failure on the branch still exits 1: `73 PASS, 1 FAIL, 3 not exercised; exit 1`
  (`r1-verifier/real-fail-integration.txt`, `real-fail-mutation.diff`).
- The new unit tests fail on main's harness (7 failed, `r1-verifier/main-red-unit.txt`). The full suite passes on
  the branch rebased onto origin/main `95cf648`: 344 passed (`r1-gatekeeper2/rebased-tests.txt`).
- Test-change rule: the 7 removed or changed `t_abx.py` lines since tests commit `ab2a195` are ruled
  **accepted** by the r1 verifier in `DECISIONS.md` ("Test-change ruling for #81"). `abx/tests/` has added lines
  only (`r1-verifier/tests-diff.txt`, `r1-review2/tests-untouched.txt`). The loop-2 blocking item is resolved, so
  `POSTMORTEM.md` is superseded.
- Gates: all four verdicts pass (`r1-gatekeeper2/gates.txt`). Spot-checks of the verifier's integration and
  main-integration tails, its screen-state file, rebased-tests and the reviewer's proof-recheck matched what the
  verdicts claim.

## Unproven / not exercised

- **Unlocked end-to-end run unchanged (0 not exercised)** was not exercised. The screen was locked before every
  run (`r1-verifier/screen-state.txt`: `com.apple.loginwindow`), so only the unit tests `test_unlocked_*` cover it.
- **The 3 focus/frontmost checks** were not exercised on the final code (locked screen). This diff does not touch
  `abx/abx/chrome.py` launch/focus code or the `cli.py` command flow around `restore_front`.

## Deferred

- **#142** (Follow-up to #81): V81-1/R1 (stale devel-workflow SKILL.md sentence about `FAIL … NOT EXERCISED`
  lines, which needs the Learning reviewer), RV2-2 (README example SUMMARY numbers), R2 (test readability).
- **#141**: focus checks pass without measuring anything if the screen locks *after* launch. Main behaves the
  same (V81-2).
- RV2-1 (stale REPORT.md) is fixed by this report.

## Decisions made without you

- Merged with the focus checks and the unlocked end-to-end run marked not-exercised, because the screen was
  locked. The project rule says a locked screen never holds a merge. Undo: revert the squash commit.
- Moved the open nits to #142 rather than running another fix wave. They are nits, and the merge rule does not
  require one. Recorded in `DECISIONS.md`.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-81-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["issue proof, unlocked integration run unchanged (0 not exercised)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: abx/tests/test_it_status.py red on the tests commit c05f23d (7 failed: FAIL != NOT-EXERCISED, no exit_code/summary) | pass | `r1-coder/red.txt` |
| full unit suite green (cd abx && uv run pytest -q): 202 passed | pass | `r1-coder/unit.txt` |
| issue proof, locked screen: t_abx.py exits 0 with 'SUMMARY: 49 PASS, 0 FAIL, 3 not exercised, 35 INFO; exit 0' | pass | `r1-coder/integration.txt` |
| issue proof, real FAIL still exits 1 alongside NOT-EXERCISED (unit: test_real_fail_still_exits_1_alongside_not_exercised, test_locked_screen_does_not_hide_a_real_failure) | pass | `r1-coder/unit.txt` |
| issue proof, unlocked integration run unchanged (0 not exercised) | not-exercised | screen-state.txt: frontmost bundleID=com.apple.loginwindow (screen locked); covered only by unit test_unlocked_focus_check_unchanged / test_unlocked_summary_reports_zero_not_exercised |
| tests-untouched diff since tests commit: abx/tests unchanged; stealth-check/t_abx.py changed (it is the subject of the issue: check() status, exit_code(), summary(), docstring) - needs the verifier's ruling in DECISIONS.md | pass | `r1-coder/test-diff.txt` |
| main-vs-branch regression run | not-exercised | Left to the verifier (one integration lane at a time); branch run only in integration.txt |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-81-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["issue proof, locked-screen integration run exits 0 with '3 not exercised' (reviewer did not re-run; lane A only, one at a time)", "issue proof, unlocked run unchanged", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on PR head 63215b3 (cd abx && uv run pytest -q): 202 passed | pass | `r1-review/unit.txt` |
| tests-untouched diff: abx/tests unchanged since tests commit c05f23d (t_abx.py change is the issue's subject; ruling is the verifier's, see nit R3) | pass | `r1-review/tests-untouched.txt` |
| issue proof, locked-screen integration run exits 0 with '3 not exercised' (reviewer did not re-run; lane A only, one at a time) | not-exercised | Reviewer is not lane A. Opened ../r1-coder/integration.txt: lines 3,55,57 are the 3 NOT-EXERCISED lines, no ^FAIL lines, line 91 'SUMMARY: 49 PASS, 0 FAIL, 3 not exercised, 35 INFO; exit 0', line 92 '[exit 0]'; grep counts 49 PASS / 36 INFO lines (one INFO is the bare print at t_abx.py:403, not a check), consistent with the summary. |
| issue proof, unlocked run unchanged | not-exercised | Screen locked per ../r1-coder/screen-state.txt (com.apple.loginwindow); unit-only coverage (test_unlocked_focus_check_unchanged, test_unlocked_summary_reports_zero_not_exercised). |
| main-vs-branch regression run | not-exercised | Not run by reviewer (integration lane A only); verifier's job this round. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-81-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["issue proof: unlocked run unchanged (end to end)", "focus/frontmost checks (3) on unlocked screen"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch rebased onto origin/main 95cf648 (344 passed) | pass | `r1-verifier/rebased-tests.txt` |
| integration t_abx.py on branch (74 PASS, 0 FAIL, 3 not exercised, exit 0) | pass | `r1-verifier/integration.txt` |
| tests-untouched diff since tests commit ab2a195: only t_abx.py lines changed, ruled accepted in DECISIONS.md | pass | `r1-verifier/tests-diff.txt` |
| issue proof: locked-screen run exits 0 with '3 not exercised' when all other checks pass | pass | `r1-verifier/integration.txt` |
| issue proof: a real FAIL still exits 1 alongside NOT-EXERCISED (one check forced false, end to end) | pass | `r1-verifier/real-fail-integration.txt` |
| issue proof: unlocked run unchanged (end to end) | not-exercised | screen-state.txt: frontmost was com.apple.loginwindow before every run; unlocked path covered only by unit tests test_unlocked_* in rebased-tests.txt |
| focus/frontmost checks (3) on unlocked screen | not-exercised | screen-state.txt: com.apple.loginwindow |
| main-vs-branch regression: same check names, same statuses except the 3 lock-forced FAIL -> NOT-EXERCISED; main exit 1, branch exit 0 | pass | `r1-verifier/main-integration.txt` |
| new tests are red on main's harness (7 failed, 4 passed) | pass | `r1-verifier/main-red-unit.txt` |

### r1-review2 — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-81-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["issue proof: unlocked run unchanged (end to end)", "integration re-run by reviewer"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on rebased branch head faf52e6 (cd abx && uv run pytest -q): 344 passed | pass | `r1-review2/unit.txt` |
| tests-untouched diff since tests commit ab2a195: abx/tests 0 removed lines; the 7 removed t_abx.py lines are ruled accepted in DECISIONS.md:614 | pass | `r1-review2/tests-untouched.txt` |
| issue proof + main-vs-branch regression (from the verifier's raw runs, re-derived not re-run): 169 identical check names; only the 3 lock-forced focus checks differ FAIL->NOT-EXERCISED; branch exit 0, main exit 1, forced real FAIL on branch exit 1 | pass | `r1-review2/proof-recheck.txt` |
| issue proof: unlocked run unchanged (end to end) | not-exercised | ../r1-verifier/screen-state.txt: com.apple.loginwindow before every run; unit tests test_unlocked_* only |
| integration re-run by reviewer | not-exercised | Not re-run: the r1 verifier's three lane-A runs on this exact code (ab2a195..8eb25fc unchanged since) are opened and re-derived in proof-recheck.txt |
