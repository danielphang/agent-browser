# #173 report: abx no longer waits on a stalled `lsof`

## What changed
- `chrome_pid` (`abx/abx/chrome.py`) runs `lsof -b -nP -t -iTCP:<port> -sTCP:LISTEN` with a 2 s timeout and returns
  None on `TimeoutExpired`. `-b` makes lsof skip the `lstat`/`readlink`/`stat` calls that hang while a network mount
  does not answer. Its two callers already handle None: `user_data_dir` skips the profile-mismatch warning and
  `restore_front` does not restore focus.
- Docs: DESIGN-abx.md (Chrome lifecycle) says how our Chrome's pid is found and what a timeout costs.
- Tests first: commit 17f31ba adds two tests to `abx/tests/test_focus.py` (24 lines added, none removed).

## Proof
| claim | evidence |
|---|---|
| Throwaway Chrome, 20 s fake `lsof` first on PATH: `abx snapshot` prints `ok` in 2.10 s on the branch, 20.13 s on main | `r1-verifier/proof-branch.txt` (#2), `r1-verifier/proof-main.txt` |
| Same, coder's run: 2.13 s on the branch, 20.17 s at the tests commit | `r1-coder/proof-after.txt`, `r1-coder/proof-before.txt` |
| Branch is no worse than main on any case of the same proof script (pipe-holding child, killed shell, empty answer, relaunch 82.36 s -> 10.12 s, profile-mismatch warning still printed) | `r1-verifier/proof-main.txt`, `r1-verifier/proof-branch.txt` |
| Unit: `chrome_pid` returns None in 2.00-2.01 s with a stalled lsof and passes `-b`; both tests red at the tests commit | `r1-verifier/unit-chrome-pid.txt`, `r1-review/chrome-pid-tests.txt`, `r1-coder/red.txt` |
| On this Mac, real `lsof -b` logs `avoiding stat(/Volumes/.timemachine/home._smb._tcp.local./.../Shared): -b was specified`, the mount the issue's warning names, and finds the right pid in 60 of 60 runs | `r1-verifier/lsof-timing.txt:5, 113-115` |
| Full unit suite after `git merge origin/main` (already up to date at 363e48b), macOS: 611 passed | `rebased-tests.txt` |
| Gates: coder, verifier and reviewer all pass; nits only | `gates.txt` |

## Unproven or not exercised
- The real Time Machine SMB stall was not reproduced (it is transient). What is observed is that `-b` keeps lsof
  out of the stat call on that mount (`r1-verifier/lsof-timing.txt`). The 2 s timeout bounds the wait for any lsof
  that dies on SIGKILL. On timeout `subprocess.run` kills lsof and then waits for it with no limit, so an lsof stuck
  in an uninterruptible kernel call would still hold abx (`r1-review/subprocess-run-timeout.txt`).
- Focus checks (front restored after launch, no focus steal, restored after a new-tab click): not exercised. The
  screen was locked before every Chrome run (`r1-coder/screen-state.txt`, `r1-verifier/screen-state.txt`). The diff
  changes `chrome_pid`, which `restore_front` calls, so this PR belongs on the end-of-run unlocked-run list.
- Integration: each `t_abx.py` run on branch and main had one FAIL with open flake #209's signature; main has it too
  (`r1-coder/flakes.txt`, `r1-verifier/keygap.txt`).

## Deferred
- #242: during an lsof stall, a fresh launch leaves Chrome frontmost (`restore_front` has no pid) and each
  `chrome_pid` call still costs 2 s (coder C2, `r1-verifier/proof-branch.txt` #2, #6).
- #241: `stealth-check/t_profiles.py` `listener()` makes the same lsof call without `-b` (coder C4).
- Nits closed in this report rather than by a fix wave: verifier V1 and reviewer R1 (the "caps the wait either way"
  wording, reworded above) and verifier V2 (the 2.0 s figure now cites `r1-verifier/unit-chrome-pid.txt`).

## Decisions made without you
- The issue proposed `-b -w`; `-w` is left out. `man lsof` says `-t` already selects it, and the output is the same
  with or without it (`r1-coder/lsof-man-b.txt`, `r1-coder/lsof-flags.txt`).
- Merged in round 1 with only nits and not-exercised focus checks open, none blocking or should-fix (`gates.txt`).
  Recorded in DECISIONS.md. Undo: revert the squash commit of PR #240.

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

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-173-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (frontmost restored after launch, no focus steal, restored after new-tab click) \u2014 the only integration checks that run restore_front -> chrome_pid with a frontmost app to give back"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at branch head 605531e: 611 passed | pass | `r1-verifier/pytest.txt` |
| tests-untouched diff: tests commit 17f31ba adds 24 lines to abx/tests/test_focus.py and removes none; git log -p --first-parent --no-merges 17f31ba..HEAD -- abx/tests stealth-check/t_abx.py is empty; no merge commits; branch base = origin/main 363e48b. No removed or changed test line, so nothing to rule in DECISIONS.md | pass | `r1-verifier/tests-diff.txt` |
| issue proof, unit: on the branch the stalled-lsof test returns None in 2.01 s and the argv test sees -b; at the tests commit 17f31ba (pre-fix chrome.py, git archive) the same two tests fail for the issue's reasons (20.04 s wait; argv ['-nP','-t','-iTCP:9351','-sTCP:LISTEN'] has no -b) | pass | `r1-verifier/unit-chrome-pid.txt` |
| issue proof, real CLI: throwaway Chrome on 9353 (scratch profile, local probe page on 8795), fake lsof that sleeps 20 s first on PATH: abx snapshot prints ok in 2.10 s with the full 29-line tree; scroll down 100 ok in 5.44 s; a fake lsof whose child keeps the stdout pipe open (sleep 20 &; exec sleep 20) and one whose shell is killed mid-sleep both still return ok in 2.12 s; real lsof -b finds the Chrome and check_profile still warns on a profile mismatch | pass | `r1-verifier/proof-branch.txt` |
| main-vs-branch regression run, same proof.sh: main 363e48b (git archive copy) vs branch 605531e. Every command prints ok/exit 0 on both. Timings main -> branch: stalled snapshot 20.13 -> 2.10 s, stalled scroll 41.27 -> 5.44 s, pipe-holding child 20.19 -> 2.12 s, killed-shell 20.17 -> 2.12 s, relaunch with stalled lsof 82.36 -> 10.12 s; unstalled snapshot 0.15 -> 0.12 s, empty-lsof snapshot 0.11 -> 0.10 s; profile-mismatch warning printed on both. Only output difference: in the killed-shell case main waited 20 s for the fake to print '1' and warned about pid 1's (launchd's) profile, an artifact of the fake; the branch timed out and printed no warning. Branch is no worse anywhere | pass | `r1-verifier/proof-main.txt` |
| integration t_abx.py at 605531e (lane A, screen locked): 129 PASS, 1 FAIL, 5 not exercised. The one FAIL is #164 V1 (latefield2) with open issue #209's signature: key list starts with the previous command's keyup ('u','e','latefield'), key gap 260 ms <= the 300 ms pad (keygap.txt). Main 363e48b run right after (integration-main-1.txt): 129 PASS, 1 FAIL — the #164 RV1 twin of the same flake, key gap 299 ms. Same count on both, so no regression; the FAIL is main's | pass | `r1-verifier/integration.txt` |
| focus checks (frontmost restored after launch, no focus steal, restored after new-tab click) — the only integration checks that run restore_front -> chrome_pid with a frontmost app to give back | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) at start and before every Chrome run; integration.txt and integration-main-1.txt NOT-EXERCISED lines |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-173-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at 919335c: 611 passed | pass | `r1-review/pytest.txt` |
| tests-untouched diff at 919335c: tests commit 17f31ba adds 24 lines to abx/tests/test_focus.py and removes none; git log -p --first-parent --no-merges 17f31ba..HEAD -- abx/tests stealth-check/t_abx.py is empty; no merges. Non-evidence diff is 3 files (+35/-3); no change to test_allowlist.py, DECISIONS.md or TELLS.md and no CDP call touched | pass | `r1-review/tests-diff.txt` |
| issue proof, unit half: test_chrome_pid_gives_up_on_a_stalled_lsof passes in 2.00 s (chrome_pid returns None) and test_chrome_pid_asks_lsof_to_skip_blocking_stat_calls passes (lsof receives -b). CLI half read, not re-run: r1-coder/proof-after.txt shows abx snapshot ok in 2.13 s with the 20 s fake lsof (r1-verifier/proof-branch.txt: 2.10 s) | pass | `r1-review/chrome-pid-tests.txt` |
