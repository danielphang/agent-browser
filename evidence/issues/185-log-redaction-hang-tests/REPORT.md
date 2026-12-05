# #185 Unit guards for typed-text redaction and the hung-page hand-off

## What changed

Tests only. Two promises abx makes held on main, but only `stealth-check/t_abx.py` (real Chrome, not run in CI)
checked them: what an agent types is logged in `actions.jsonl` as its length only, and a page that stops answering
CDP ends the command with the exit-3 `page not responding` hand-off that SKILL.md tells agents to stop on.

- `abx/tests/test_hung_page.py` (tests commit `d183293`, 60 added lines, nothing else in it): drives `cli.main`
  against a fake Chrome on a local websocket. The browser answers `Target.getTargets` and `Target.attachToTarget`; the
  page's session never answers, and the real CDP client times out (timeout cut to 0.2 s).
  - `abx snapshot`: exit 3, line 1 starts `error: page not responding (JS dialog open, or page hung)` and names the
    agent's window (`"shopper" window`).
  - `abx type e12 "hunter2 pw"` after a snapshot of the same tab: the log row's `args.text` is `<10 chars>` and the
    log holds no `hunter2` (`r1-coder/type-run-peek.txt` shows the row; the command itself also hands off, exit 3).
- `DECISIONS.md`: the test shape, and why it differs from the issue's proposal (asserts in `test_frames.py` and a fake
  CDP object whose `send` raises).
- No production code, no CDP method, no TELLS.md change, no doc change (behaviour is unchanged).

## Proof

- Both tests pass on main's code: the unit suite at the tests commit is 500 passed (`r1-coder/unit.txt`), and the
  branch touches no file outside `abx/tests` besides `DECISIONS.md` and evidence (`r1-coder/tests-diff.txt`).
- Each test fails when its guarded block is removed, and only that test (`r1-coder/red.txt`, rerun with
  `sh r1-coder/mutate.sh <worktree>`):
  - delete `cli.py` 661-662 (redaction): the log row reads `"text": "hunter2 pw"` and the log test fails.
  - delete `cli.py` 213-215 (`except TimeoutError`): `abx snapshot` exits 1, not 3, and the hand-off test fails.

## Unproven or not exercised

- Integration run and the main-vs-branch run: not exercised. No browser behaviour or production code changed, and
  `t_abx.py` belongs to lane A in this loop.
- The issue's live observation (a late alert did not block the next command) is not investigated here. It is
  proposed as a follow-up issue (finding C2).

## Gates

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-185-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at the tests commit d183293 (production code = origin/main 8f0411c): 500 passed, both new tests among them; later commits add only DECISIONS.md and evidence | pass | `r1-coder/unit.txt` |
| issue proof, green half: both new tests pass on main's code (the branch changes no file outside abx/tests, per the numstat) | pass | `r1-coder/tests-diff.txt` |
| issue proof, red half: deleting cli.py 661-662 (redaction) fails only test_typed_text_stays_out_of_the_action_log ('hunter2 pw' in the log row); deleting cli.py 213-215 (except TimeoutError) fails only test_hung_page_hands_off_with_exit_3 (exit 1, not 3); cli.py restored clean after each | pass | `r1-coder/red.txt` |
| tests untouched since the tests commit d183293 (empty diff); the tests commit only adds abx/tests/test_hung_page.py (60 lines, 0 removed) | pass | `r1-coder/tests-diff.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | no browser behaviour changed (tests-diff.txt: no production file in the diff) and the kickoff assigns t_abx.py to lane A; screen-state.txt also shows com.apple.loginwindow |
| main-vs-branch regression run | not-exercised | the branch changes no production code (tests-diff.txt numstat lists only abx/tests/test_hung_page.py), so main and the branch run the same abx |
