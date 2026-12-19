# #271: t_abx.py takes the test Chrome's pid from the browser process, never a helper

Closes #271. Rounds so far: r1 coder.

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
- DECISIONS.md records the change (#271 entry). No file under `abx/abx/` changes and no CDP method is added.

## Proof

- Tests first. At the tests commit 82eb6233 the new test fails: the harness returns the renderer's pid
  (`r1-coder/red.txt`).
- Real Chrome. A throwaway Chrome on port 9350 with three local pages runs the browser and 11 helpers. The old pattern
  matches all 12 processes. The new one matches one pid, which is also the CDP port's listener and the SingletonLock
  pid, and its flags are the five abx launches with (`r1-coder/real-chrome-pids.txt`).
- Why the failure was intermittent: `pgrep` output is sorted by pid, and on this machine a process started at
  21:00:21 holds pid 370 while one started at 21:00:12 holds pid 99909 (`r1-coder/pgrep-order.txt`).
- The new test fails with the old pattern. It still passes when `chrome_main_pid()` reads the SingletonLock in place of
  `pgrep` (`r1-coder/mutations.txt`).
- Integration run, lane A2, on the tests commit plus the fix: 227 PASS, 0 FAIL, 9 not exercised, exit 0.
  "launch: exact Chrome flags" passes with the five launch flags, and no line of the run prints `--type=`. The focus
  monitor sampled that same pid in all 10019 samples after launch (`r1-coder/integration.txt`,
  `r1-coder/it/focus-samples.json`).
- Unit suite: 863 passed (`r1-coder/unit.txt`).

## Unproven or not exercised

- Focus and frontmost checks: the screen was locked (`r1-coder/screen-state.txt`), so the 9 lock rows are
  NOT-EXERCISED.
- The main-vs-branch regression run is left to the verifier.
- One existing `stealth-check/t_abx.py` line, the `pgrep` pattern, changed after the tests commit. It needs the r1
  verifier's ruling (`r1-coder/tests-untouched.txt`).

## Checks by round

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
