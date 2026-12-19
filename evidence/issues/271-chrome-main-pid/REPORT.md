# #271: t_abx.py takes the test Chrome's pid from the browser process, never a helper

Closes #271. Rounds: r1 coder, r1 verifier (gate pass), r1 review (gate pass), then the gatekeeper merged `origin/main`
into the branch.

## What changed

- `chrome_main_pid()` in `stealth-check/t_abx.py` runs `pgrep -f "MacOS/Google Chrome --.*user-data-dir=<profile>"`.
  The pattern needs a flag right after the browser binary. Helper binaries are named `Google Chrome Helper (...)`, so
  no helper matches. Flag order still does not matter.
- The old pattern, `MacOS/Google Chrome .*--user-data-dir=<profile>`, matched the browser and every helper, because
  helpers carry the browser's `--user-data-dir`. `pgrep` lists pids in ascending order and the function took the
  first, so a helper started after a pid wrap stood in for the test Chrome. "launch: exact Chrome flags" then read a
  renderer's argv, and the focus monitor and the harness's front restore (`restore_front_if_chrome()`) used the
  renderer's pid.
- `abx/tests/test_it_focus.py` gains one test. It starts a stand-in renderer, then a stand-in browser, both with the
  harness's `--user-data-dir`, and asserts `chrome_main_pid()` returns the browser's pid.
- `DECISIONS.md` records the change, the verifier's test-change ruling and the deferral of two nits to #383. No file
  under `abx/abx/` changes and no CDP method is added.

## Proof

- The new test fails before the fix: at the tests commit 82eb6233 the harness returns the renderer's pid
  (`r1-coder/red.txt`). The verifier ran it against main's `t_abx.py` (fails) and the branch's (passes)
  (`r1-verifier/new-test-main-vs-branch.txt`).
- On a real throwaway Chrome with three local pages, the old pattern matches the browser and all 12 helpers, and the
  new one matches only the browser, which is also the CDP listener and the SingletonLock pid
  (`r1-verifier/repro-main-vs-branch.txt`, `r1-coder/real-chrome-pids.txt`).
- Main against the branch on the same processes: with a stand-in renderer on a lower pid than a real Chrome, main's
  `chrome_main_pid()` returns the stand-in and "launch: exact Chrome flags" fails with `--type=renderer` among 18
  flags. The branch's returns the browser and the check passes with the five launch flags
  (`r1-verifier/repro-main-vs-branch.txt`).
- Integration, lane A2, four branch runs: "launch: exact Chrome flags" passes in all four, and no line prints
  `--type=`. Run 1's focus monitor sampled only the browser pid (`r1-verifier/fail-tally.txt`).
- The one test line changed after the tests commit, the `pgrep` pattern, is ruled accepted in `DECISIONS.md` ("#271 r1
  verifier: test-change ruling"). The merge of `origin/main` 4b17a7a6 changes no test line
  (`tests-untouched-merged.txt`).
- Unit suite after the merge: 874 passed, exit 0 (`rebased-tests.txt`).

## Unproven or not exercised

- Focus and frontmost checks: the screen was locked in every integration run (`r1-verifier/screen-state*.txt`), so
  the 9 lock rows are NOT-EXERCISED.
- Three tracked flaky checks failed in branch runs: #164 V1 and #164 RV1 (tracked in #209) and the #34 wait-tab check
  (tracked in #149). Main's runs in the same lane failed the #34 check once in three, and earlier main runs failed
  the #164 checks (#340). Under the locked screen the front app is loginwindow in every sample, so
  `restore_front_if_chrome()` never acts, and the verifier and reviewer judged that this diff cannot reach those
  checks (finding V1-PREEXISTING, nit; `r1-verifier/fail-tally.txt`).

## Deferred

- #383: the new test's docstring overstates its stand-ins (DOCSTRING-CLAIM, r1 verifier), and its `SingletonLock`
  setup sits outside the `try` (R2-TEST-CLEANUP, r1 review). Both change test lines and need a verifier's ruling.
- The stale-report nit (R1-STALE-REPORT, r1 review) is fixed by this report.

## Decisions made without you

- The gatekeeper resolved a `DECISIONS.md` merge conflict by keeping both sides: the #271 entries and main's #175
  entries, each appended at the end of the file.
- The two test nits went to #383 instead of a fix round, since the verifier and reviewer gates passed
  (`DECISIONS.md`, "#271 gatekeeper: nits deferred to #383").

## Gates

`gates.txt`: r1 coder pass, r1 verifier pass, r1 review pass.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["tests diff after tests commit 82eb6233 (git diff 82eb6233 6b4244c8 -- abx/tests stealth-check/t_abx.py): 1 added, 1 removed, the pgrep pattern in stealth-check/t_abx.py; the tests commit itself adds 25 lines to abx/tests/test_it_focus.py and removes none", "focus and frontmost checks of the branch run", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: at tests commit 82eb6233 the new test fails because chrome_main_pid() returns the stand-in renderer's pid (92080) instead of the stand-in browser's (92081) | pass | `r1-coder/red.txt` |
| full unit suite on the tests commit plus the one-line fix (the code of fix commit 6b4244c8): 863 passed, exit 0 | pass | `r1-coder/unit.txt` |
| issue proof, real Chrome: throwaway Chrome on port 9350 with three local pages; the old pattern matches the browser and 11 helpers (gpu-process, utility, renderer); the new pattern and t_abx.chrome_main_pid() return one pid, 93269, which is also the port's listener (lsof) and the SingletonLock pid; its flags are the five abx launches with, no --type= | pass | `r1-coder/real-chrome-pids.txt` |
| issue proof, integration run t_abx.py on lane A2 (ports 9350/8871) at tests commit 82eb6233 plus the one-line fix: SUMMARY 227 PASS, 0 FAIL, 9 not exercised, 768 INFO, exit 0; 'launch: exact Chrome flags' PASS with exactly the five launch flags and no --type= anywhere in the output; the focus monitor sampled that same pid, 94596, in all 10019 samples after launch (it/focus-samples.json) | pass | `r1-coder/integration.txt` |
| the new test catches the old pattern and survives an internals change: in scratch copies with the bytecode cache cleared, the old pgrep pattern fails it (renderer pid returned) and a chrome_main_pid() that reads the SingletonLock passes it | pass | `r1-coder/mutations.txt` |
| tests diff after tests commit 82eb6233 (git diff 82eb6233 6b4244c8 -- abx/tests stealth-check/t_abx.py): 1 added, 1 removed, the pgrep pattern in stealth-check/t_abx.py; the tests commit itself adds 25 lines to abx/tests/test_it_focus.py and removes none | not-exercised | tests-untouched.txt shows the one changed t_abx.py line; it awaits the r1 verifier's ruling (the coder may not rule). Reason: DECISIONS.md #271 entry |
| focus and frontmost checks of the branch run | not-exercised | screen locked: screen-state.txt and screen-state-real-chrome.txt show com.apple.loginwindow; integration.txt lists the 9 lock NOT-EXERCISED rows |
| main-vs-branch regression run | not-exercised | left to the verifier; the coder ran the branch only |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of every run"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at branch HEAD 244fbc45 (cd abx && uv run pytest -q): 863 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| tests diff after the tests commit 82eb6233: no merge commits; the tests commit adds 25 lines to abx/tests/test_it_focus.py and removes none; after it one stealth-check/t_abx.py line changes (the pgrep pattern in chrome_main_pid). Ruled accepted by this verifier in DECISIONS.md ('#271 r1 verifier: test-change ruling') | pass | `r1-verifier/tests-untouched.txt` |
| issue proof (Done-when), unit: the new test passes at HEAD (11 passed, exit 0) and fails on origin/main 5d0b1f89's t_abx.py (chrome_main_pid() returned the stand-in renderer 59510, not the browser 59511; 1 failed, exit 1) | pass | `r1-verifier/new-test-main-vs-branch.txt` |
| issue proof (Done-when), real Chrome: phase 1, a throwaway Chrome on ad hoc port 9351 with three local pages runs the browser and 12 helpers; the old pattern matches all 13, the new one only the browser 12463 (= CDP listener = SingletonLock pid). Phase 2, a stand-in carrying a real renderer's copied command line starts before a second Chrome, so it holds a lower pid (13512 < 13543): main's chrome_main_pid() returns the stand-in and 'launch: exact Chrome flags' FAILs with --type=renderer among 18 flags; the branch's returns the browser and PASSes with the five launch flags | pass | `r1-verifier/repro-main-vs-branch.txt` |
| main-vs-branch regression run, same reproduction: the phase-2 run above calls main's and the branch's chrome_main_pid() on the same processes; only main returns a non-browser pid (script exit 1 because main failed, as expected) | pass | `r1-verifier/repro-main-vs-branch.txt` |
| integration run t_abx.py at HEAD 244fbc45, lane A2 (9350/8871), screen locked, 4 runs (run 1 plus 3 repeats of its FAILs): 'launch: exact Chrome flags' PASS in 4 of 4 with exactly the five launch flags, 0 lines print --type=, run 1's focus monitor sampled only the browser pid 52173 (10082 samples, 5 None before launch). Exit 1 in 3 of 4 runs, every FAIL in the #164 V1, #164 RV1 or #34 wait-tab checks, which this diff does not reach (finding V1-PREEXISTING); the other 224-227 checks PASS | pass | `r1-verifier/fail-tally.txt` |
| main-vs-branch regression run, unmodified trees: origin/main 5d0b1f89 scratch tree, same command and lane, 3 runs: 227/226/227 PASS; main's only FAIL is the #34 wait-tab check (1 of 3); 'launch: exact Chrome flags' PASS in 3 of 3. No check PASSes on main in every run while failing on the branch outside the three tracked flaky checks | pass | `r1-verifier/fail-tally.txt` |
| focus and frontmost checks of every run | not-exercised | screen locked: screen-state.txt, screen-state-repeat1..3.txt, screen-state-main*.txt all show com.apple.loginwindow; the 9 lock rows are NOT-EXERCISED in each integration file |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| issue proof (Done-when), unit: the touched test file at HEAD e11fa1bb, including the new #271 test: 11 passed, exit 0 | pass | `r1-review/focus-tests.txt` |
