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
  - `abx type e12 "hunter2 pw"`: the log row's `args.text` is `<10 chars>` and the log holds no `hunter2`.
- `DECISIONS.md`: the test shape, and why it differs from the issue's proposal.
- No production code, no CDP method, no TELLS.md change, no doc change (behaviour is unchanged).

## Proof (Done-when holds)

- Both tests pass on main's code. The verifier exported origin/main `8f0411c` and the branch with `git archive`:
  main 498 passed, main plus the new file 500 passed, branch 500 passed, production code byte-identical
  (`r1-verifier/main-vs-branch.txt`).
- Each test fails when its guarded block is removed, and only that test. Coder: deleting `cli.py` 661-662 puts
  `"text": "hunter2 pw"` in the row; deleting 213-215 (`except TimeoutError`) makes `snapshot` exit 1
  (`r1-coder/red.txt`). Verifier: 8 of 8 mutations killed, unmutated control green (`r1-verifier/mutations.txt`).
- Gatekeeper at HEAD `6e9753c` after `git merge origin/main` (already up to date): 500 passed on macOS
  (`rebased-tests.txt`). Every verdict gates `pass`; no test line removed or changed, so no ruling is needed
  (`gates.txt`).

## Unproven or not exercised

- Integration run (`t_abx.py`): not exercised. No production code changed and lane A owns its ports. The 3 focus
  checks were not run; the diff does not touch launch or focus code, so this PR needs none of them.
- Redaction is exercised only on an error row. `log_row` has no success/error branch, so a successful `type` goes
  through the same code (verifier, code reading, not run).

## Deferred

- Coder C2: a live late alert did not block the next command in the filer's attempt, though SKILL.md:236-238 says it
  should. Not in this issue's scope (needs a real Chrome). Filed as #199.
- Nits not taken (the loop ended in round 1 with no should-fix): C1 (fixture depends on `CDP.connect`'s `timeout`
  keyword), R1 (fixture is a near-copy of `test_output.py`'s; extract when a third copy appears), R3 (the state
  file's `snapshot` entry is there only for the `type` test). R2 (this report understated the main-vs-branch run) is
  fixed above.

## Decisions made without you

- The tests drive `cli.main` instead of adding asserts to `test_frames.py` and faking `CDP.send` (coder, recorded in
  `DECISIONS.md`).
- Nits C1, R1 and R3 left as they are; C2 filed as #199 instead of investigated here.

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

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-185-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 74de0c9, run by the verifier: 500 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| tests-untouched diff: the tests commit d183293 only adds abx/tests/test_hung_page.py (60/0); no test change after it; 0 removed test lines vs origin/main; no production, skill, allowlist or TELLS file in the branch diff, so no ruling is needed in DECISIONS.md | pass | `r1-verifier/tests-untouched.txt` |
| issue proof, green half: both new tests pass on main's code (origin/main 8f0411c exported with git archive, test file copied in: 2 passed; full suite 500 passed); main and branch production code byte-identical (diff -r exit 0) | pass | `r1-verifier/main-vs-branch.txt` |
| issue proof, red half: deleting the redaction (issue's cli.py:661-662) fails only the log test; deleting the except TimeoutError branch (issue's cli.py:213-215) fails only the hand-off test; plus 6 more text-anchored mutations (wrong length, text kept under another key or as a prefix, exit 1, agent name dropped, message reworded) all killed: 8/8; unmutated control 2 passed; cli.py restored | pass | `r1-verifier/mutations.txt` |
| main-vs-branch regression run: main 498 passed, branch 500 passed (498 + the 2 new tests); main code + the new test file also 500 passed | pass | `r1-verifier/main-vs-branch.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | kickoff restricts this lane to unit tests (lane A owns t_abx.py's ports); the branch changes no browser behaviour (tests-untouched.txt, main-vs-branch.txt diff -r exit 0); screen locked (screen-state.txt: com.apple.loginwindow) |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-185-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD a33f437 (origin/main 8f0411c is an ancestor): 500 passed, exit 0; the two new tests also pass with -W error on Python 3.13.13 (no warning from the functools.partial set on CDP.connect) | pass | `r1-review/unit.txt` |
| tests-untouched diff: no change to abx/tests or t_abx.py after the tests commit d183293; 0 removed test lines vs origin/main; no production, skill, allowlist, TELLS, README or DESIGN change, so no ruling and no CDP decision is needed | pass | `r1-review/tests-untouched.txt` |
| issue proof (Done-when): both tests pass on main's code and each fails when its guarded cli.py block is removed. Read the raw files: r1-coder/red.txt (two deletions, each fails only its own test, 'hunter2 pw' in the row / exit 1 not 3) and r1-verifier/mutations.txt (8/8 killed, unmutated control 2 passed), r1-verifier/main-vs-branch.txt (new file on main's code: 2 passed) | pass | `r1-review/../r1-verifier/mutations.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | kickoff gives t_abx.py to lane A; the branch changes no production code (tests-untouched.txt), so no browser behaviour can differ |
