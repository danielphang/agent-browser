# #173 report: abx no longer waits on a stalled `lsof`

## What changed
- `chrome_pid` (`abx/abx/chrome.py`) runs `lsof -b -nP -t -iTCP:<port> -sTCP:LISTEN` with a 2 s timeout and returns
  None on `TimeoutExpired`. `-b` makes lsof skip the `lstat`/`readlink`/`stat` calls that hang while a network mount
  does not answer. Its two callers already handle None: `user_data_dir` skips the profile-mismatch warning and
  `restore_front` does not restore focus.
- The issue proposed `-b -w`. `-w` is left out: `man lsof` says `-t` already selects it, and on this Mac the output is
  the same with or without it (`r1-coder/lsof-flags.txt`).
- Docs: DESIGN-abx.md (Chrome lifecycle) says how our Chrome's pid is found and what a timeout costs.

## Proof
| claim | evidence |
|---|---|
| Main code, throwaway Chrome on 9351, 20 s fake `lsof` first on PATH: `abx snapshot` 20.17 s, `abx scroll down 100` 41.24 s | `r1-coder/proof-before.txt` |
| Branch, same script: `abx snapshot` prints `ok` in 2.13 s, `abx scroll down 100` in 5.18 s | `r1-coder/proof-after.txt` |
| Branch, real `lsof -b`: finds the Chrome on 9351 (ps shows the scratch profile); `check_profile` still warns when `ABX_PROFILE` names another dir | `r1-coder/proof-after.txt` |
| Unit: `chrome_pid` returns None in 2.0 s with a stalled lsof and passes `-b`; red at the tests commit, green on the fix | `r1-coder/red.txt`, `r1-coder/pytest.txt` |

## Unproven or not exercised
- The real Time Machine SMB stall was not reproduced (transient). That `-b` avoids it is inferred from `man lsof`; the
  2 s timeout bounds the wait either way (`r1-coder/lsof-man-b.txt`).
- Focus checks: screen locked during every Chrome run (`r1-coder/screen-state.txt`).
- During a stall each `chrome_pid` call still costs 2 s; an act calls it twice.

## Checks by round
### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-173-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click), which run chrome_pid through restore_front"], "blocking": 0, "should_fix": 0, "nit": 5, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: commit 17f31ba adds 24 lines to abx/tests/test_focus.py and removes none; both new tests red at it for the issue's reasons (chrome_pid waited the fake lsof's full 20.1 s; lsof argv ['-nP', '-t', '-iTCP:9351', '-sTCP:LISTEN'] has no -b); the rest of the suite green (609 passed, red-full.txt) | pass | `r1-coder/red.txt` |
| full unit suite (cd abx && uv run pytest -q) at 71ac208: 611 passed | pass | `r1-coder/pytest.txt` |
| issue proof, unit (test_focus.py): with a fake lsof first on PATH that sleeps 20 s, chrome_pid returns None in 2.0 s (< 3 s); with a fake lsof that records its argv and prints 4242, chrome_pid returns 4242 and lsof received -b and -iTCP:9351 | pass | `r1-coder/pytest.txt` |
| issue proof, real CLI against a throwaway Chrome (port 9351, scratch profile, local probe page) at 71ac208: with the 20 s fake lsof first on PATH, abx snapshot prints ok in 2.13 s (main code: 20.17 s, proof-before.txt) and abx scroll down 100 prints ok in 5.18 s (main code: 41.24 s) | pass | `r1-coder/proof-after.txt` |
| real lsof -b still finds our Chrome: lsof -b -nP -t -iTCP:9351 -sTCP:LISTEN gives the pid whose ps command line holds the scratch --user-data-dir, and abx snapshot with ABX_PROFILE set to another dir still prints the check_profile warning naming the running profile | pass | `r1-coder/proof-after.txt` |
| main-vs-branch run of the same proof script: identical ok/warning output on both; only the stalled-lsof timings differ (snapshot 20.17 s -> 2.13 s, scroll 41.24 s -> 5.18 s; unstalled snapshot 0.14 s vs 0.13 s). proof-before.txt = main code at the tests commit 17f31ba, proof-after.txt = 71ac208 | pass | `r1-coder/proof-before.txt` |
| tests-untouched diff: git diff 17f31ba -- abx/tests stealth-check/t_abx.py is empty at 71ac208; the tests commit adds lines only (24 added, 0 removed) | pass | `r1-coder/tests-diff.txt` |
| integration t_abx.py at 71ac208 (lane A, screen locked), two runs: 129 PASS each, 5 not exercised (focus checks only); each run's single FAIL is a different #164 check carrying open issue #209's signature (previous command's keyup caught by the 300 ms lead pad), and each passed in the other run; main has the same FAIL lines | pass | `r1-coder/flakes.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click), which run chrome_pid through restore_front | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before every Chrome run; integration.txt and integration-run2.txt NOT-EXERCISED lines |
