# Remove named profiles; ABX_PORT alone keeps the wrong-profile warning (#460)

## What changed

abx picks its Chrome from `ABX_PROFILE` and `ABX_PORT` only. The fix commit (bd465fe5) sits on the tests commit
(df4343d2).

- `abx --profile x snapshot` is an argparse usage error (exit 2, before any run starts). `ABX_PROFILE_NAME` is
  ignored, and no code reads it or `$ABX_HOME/profiles.json`. `cli.profile_settings` reads only `ABX_PROFILE` and
  `ABX_PORT`; the agent name is `ABX_AGENT` or `main`.
- `Run.any_profile` goes. With `ABX_PORT` alone, abx compares the running Chrome's profile with the default
  `~/.agent-chrome` and prints `warning: the Chrome on port N runs profile X, not Y …` on a mismatch. abx adds no
  refusal to launch. The warning's hint now reads `check ABX_PORT / ABX_PROFILE`.
- Kept, each with a test: the refusal of the everyday Chrome's data dir, the numeric check on `ABX_PORT`, the
  empty-dir check and the warning line.
- `stealth-check/t_profiles.py` goes. The skill sentence on named profiles, the README rows and paragraph, the
  `DESIGN-abx.md` entries and the named-profile clause of TELLS A7 go too. The README's second-profile row now
  shows the three variables, and a shell function gives such a Chrome one name. `DECISIONS.md` records the removal.
- The fake-Chrome fixtures of eleven test files stub `chrome.user_data_dir`. They set `ABX_PORT` alone, so
  `check_profile` now runs there and would read the pytest process's own command line.
- Fix wave 1 (24fe1134 for the test, then the fix): a program on the port whose command line has no
  `--user-data-dir` and does not start with Google Chrome's executable has an unknown profile, and abx prints no
  warning for it. Such a program is an ssh tunnel or port forward to a Chrome elsewhere, or another Chrome build.
  Google Chrome without the flag still runs the everyday Chrome's data dir (`chrome.parse_user_data_dir`).

## Proof

### The named route is gone

On the branch, `--profile` stops argparse before any run starts (`r1-coder/usage.txt`):

```
$ abx --profile x snapshot   # branch, no ABX_* set (argparse stops before any run)
abx: error: argument command: invalid choice: 'x' (choose from snapshot, text, screenshot, open, click, hover, drag, type, select, press, scroll, upload, back, wait)
exit=2
```

After the command, `abx snapshot --profile x` gives `abx: error: unrecognized arguments: --profile x`, exit 2, and
`abx --help` no longer lists `--profile`. A search of `abx/abx/` for `profiles.json`, `ABX_PROFILE_NAME`,
`any_profile`, `"--profile"` and `args.profile` finds nothing on the branch (exit 1); on main the same search finds
9 lines of `cli.py` (`r1-coder/no-named-grep.txt`).

### `ABX_PORT` alone warns, main against the branch

`r1-coder/port_alone.py` started one throwaway Chrome on CDP port 9340 with profile `<scratch>/other`, then ran
each case with main's abx (6ce90c93) and with the branch's. Every run had `HOME=<scratch>/fakehome`, so the default
`~/.agent-chrome` is `<scratch>/fakehome/.agent-chrome` (`r1-coder/port-alone.txt`; `<scratch>` stands for the
run's scratch folder):

```
[main] port alone: $ ABX_PORT=9340 abx snapshot
exit=0 seconds=0.36
  stdout: ok
  stdout: about:blank · 

[branch] port alone: $ ABX_PORT=9340 abx snapshot
exit=0 seconds=0.20
  stdout: ok
  stdout: warning: the Chrome on port 9340 runs profile <scratch>/other, not <scratch>/fakehome/.agent-chrome; commands go to that Chrome — check ABX_PORT / ABX_PROFILE
  stdout: about:blank · 
```

With `ABX_PROFILE` set to the Chrome's dir, both builds print `ok` and the page line, with no warning. With a
`profiles.json` that maps `x` to that Chrome, main runs `--profile x` and `ABX_PROFILE_NAME=x` as agent `x`
(`x.json` appears); the branch exits 2 on `--profile x` and runs `ABX_PROFILE_NAME=x` as agent `main` with the
default profile, so it prints the warning. Every other line is the same in both builds, and no branch run took
longer than main's run of the same case. The Chrome was stopped after the run (`after pkill: listener on 9340: none`).

The unit tests prove the same. On main's code, the tests commit fails exactly the three new red tests
(`r1-coder/red.txt`: `3 failed, 1198 passed`): `ABX_PROFILE_NAME` picked port 9336 from `profiles.json`
(`At index 0 diff: 9336 != 9222`), `--profile` reached `Run` (`Failed: abx accepted --profile`), and `ABX_PORT`
alone printed no warning (`assert 0 == 1`). The three pins for kept behaviour pass there.

### Each kept check still has a test

`r1-coder/mutants.py` broke each kept check in a copy of the branch's `abx/` and ran `tests/test_profiles.py`
(`r1-coder/mutants.txt`):

```
CAUGHT everyday-dir refusal removed: 8 failed, 19 passed in 0.32s
CAUGHT numeric ABX_PORT check removed: 4 failed, 23 passed in 0.28s
CAUGHT empty-dir check removed: 1 failed, 26 passed in 0.22s
CAUGHT warning line removed: 2 failed, 25 passed in 0.08s
CAUGHT ABX_PORT-alone exemption put back: 1 failed, 26 passed in 0.07s
unmutated: 27 passed in 0.06s
```

### Unit suite and integration

The full unit suite on the fix commit passes in parallel and serially (`r1-coder/unit.txt`,
`r1-coder/unit-serial.txt`): `1178 passed`. Before the fixture stubs, six tests failed, each on the new warning
line, because `lsof` found the pytest process on the fake server's port (`r1-coder/unit-before-stubs.txt`):

```
At index 1 diff: ['ok', 'warning: the Chrome on port 58633 runs profile /Users/dphang/Library/Application Support/Google/Chrome, not /Users/dphang/.agent-chrome; commands go to that Chrome — check ABX_PORT / ABX_PROFILE', 'about:blank · '] != ['ok', …
6 failed, 1172 passed in 48.74s
```

`stealth-check/t_abx.py` on the fix, screen locked (`r1-coder/integration.txt`, `r1-coder/screen-state.txt`):

```
SUMMARY: 302 PASS, 0 FAIL, 20 not exercised, 1555 INFO; exit 0
```

This PR does not change `t_abx.py`, which sets `ABX_PORT` and `ABX_PROFILE` together, so the removed exemption never
applied to it. Each of the 20 not-exercised lines says `screen locked`.

### A tunnel to a Chrome gets no false warning (fix wave 1)

The round 1 verifier pointed `ABX_PORT` alone at a forwarder to a Chrome that runs the default `~/.agent-chrome`
(finding V460-1). The branch warned that the everyday Chrome's data dir runs there, and main printed nothing. abx
read the forwarder's own command line as Chrome's and took the missing `--user-data-dir` for the default dir.

`rf1-coder/repro.py` reruns the verifier's 13 cases on two throwaway Chromes (CDP 9340 and 9341), a forwarder on
9343 and the local probe page, with main (6ce90c93), the branch before the fix (fbf5dc35) and the branch with it.
Case 10 before and after the fix (`rf1-coder/repro.txt`; `<scratch>` stands for the run's scratch folder):

```
[before] 10 ABX_PORT alone, forwarder to Chrome B (which runs the default profile)
$ ABX_PORT='9343' abx snapshot --max 8
exit=0 seconds=0.11
  stdout: ok
  stdout: warning: the Chrome on port 9343 runs profile <scratch>/fakehome/Library/Application Support/Google/Chrome, not <scratch>/fakehome/.agent-chrome; commands go to that Chrome — check ABX_PORT / ABX_PROFILE

[after] 10 ABX_PORT alone, forwarder to Chrome B (which runs the default profile)
$ ABX_PORT='9343' abx snapshot --max 8
exit=0 seconds=0.11
  stdout: ok
  stdout: … truncated (1 more lines; use --max)
```

`rf1-coder/compare.py` compares the builds case by case (`rf1-coder/compare.txt`). The fix changes only cases 10
and 10b. Case 10 now prints what main prints. In case 10b (`ABX_PROFILE` set to the forwarded Chrome's own dir), the
false warning that main and the pre-fix branch print is gone. Cases 1 and 1b, a Chrome on another profile with
`ABX_PORT` alone, still print the warning:

```
10 ABX_PORT alone, forwarder to Chrome B (which runs the default profile): after same as main; before differs from main
1 ABX_PORT alone, Chrome A (another profile) on it: same in before, after
```

The new test, `test_only_google_chrome_without_a_user_data_dir_runs_the_everyday_profile`, fails on fbf5dc35 for
an `ssh -L`, a `socat` and a Chrome Canary listener, with and without `ABX_PROFILE`. It passes there for Google
Chrome without the flag (`rf1-coder/red.txt`: `6 failed, 4 passed`). On the fix the full unit suite passes
(`rf1-coder/unit.txt`: `1188 passed`). The everyday Chrome's browser process on this Mac has no flags at all, so
Google Chrome without `--user-data-dir` keeps the warning (`rf1-coder/chrome-argv0.txt`):

```
argv0: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' | ends with /Contents/MacOS/Google Chrome: True | has --user-data-dir=: False
```

The same fault caused the six failures that led round 1 to stub `chrome.user_data_dir` in the fake-Chrome
fixtures: there the listener is the pytest process. With the stubs deleted in a scratch copy, the eleven fixture
files fail six tests before the fix and pass after it (`rf1-coder/no-stubs.txt`):

```
6 failed, 142 passed in 15.71s
148 passed in 12.83s
```

### Fix wave 1 re-verified (r2) and reviewed

The round 2 verifier reran the unit suite, `t_abx.py` and the 13 main-against-branch cases on the fix (ff00b33f).
The unit suite gives `1188 passed` (`r2-verifier/unit.txt`). `t_abx.py` on the fix, screen locked, load 5.46
(`r2-verifier/integration.txt`, `r2-verifier/screen-state.txt`, `r2-verifier/loadavg.txt`):

```
SUMMARY: 302 PASS, 0 FAIL, 20 not exercised, 1555 INFO; exit 0
```

Case 10, `ABX_PORT` alone through the forwarder, now gives the same lines on main and the branch. Case 10b loses the
false warning that main prints. No case shows main doing better (`r2-verifier/compare.txt`):

```
10 ABX_PORT alone, forwarder to Chrome B (which runs the default profile): same; branch -0.06 s
2 ABX_PORT alone, Chrome B (the default ~/.agent-chrome) on it: same; branch +0.05 s
```

The reviewer read the whole diff at 7cbd5991, whose code is the same as ff00b33f, and found no blocking or
should-fix item (`r1-review/verdict.json`; unit suite there `1188 passed`, `r1-review/unit.txt`).

The gatekeeper ran `git merge origin/main`, which printed `Already up to date.`: main is still 6ce90c93, the
branch's merge-base. The full unit suite on the branch after it (`rebased-tests.txt`):

```
1188 passed in 47.72s
exit=0
```

`gates.txt` holds `gate.py` on every verdict: each passes (exit 0) except round 1's verifier (exit 20, finding
V460-1), which fix wave 1 closed and round 2 re-checked.

## Deleted and changed tests

The tests commit (df4343d2) only adds lines. The fix commit (bd465fe5) deletes and changes the lines below
(`r1-coder/tests-diff.txt`). "Removed behaviour" means the test covers only the named route or the `ABX_PORT`-alone
exemption that this PR removes. The round 1 verifier ruled them accepted in `DECISIONS.md` ("Ruling: the #460 removed and changed test lines").

### `abx/tests/test_profiles.py`

| test | change | reason |
|---|---|---|
| `test_env_name_picks_dir_port_and_agent`, `test_flag_wins_over_env_and_expands_home`, `test_matching_env_vars_are_allowed_with_a_name`, `test_port_is_compared_as_a_number`, `test_unknown_name_lists_the_known_ones`, `test_name_without_a_registry_is_a_usage_error`, `test_bad_entry_is_a_usage_error` (4 cases), `test_relative_registry_dir_is_taken_from_the_folder_of_profiles_json`, `test_default_chrome_data_dir_is_refused_from_registry`, and the `registry` helper | deleted | removed behaviour; the everyday-dir refusal keeps its three `ABX_PROFILE` tests |
| `test_conflicting_env_var_is_a_usage_error` (2 cases) | deleted | removed behaviour: the check exists only because both routes could be set at once |
| `test_abx_agent_still_names_the_window` | deleted | removed behaviour; `ABX_AGENT` without a name is `test_abx_agent_names_the_window_and_its_state_file` (tests commit), which also takes the `state_path` assertion of `test_env_name_picks_dir_port_and_agent` |
| `test_usage_error_exits_2_before_chrome_is_touched` | deleted | it used `--profile nope`; the kept half (a profile usage error exits 2 with one `error:` line, Chrome untouched) is `test_the_everyday_chrome_dir_exits_2_before_chrome_is_touched` (tests commit), and `--profile` itself is `test_the_profile_flag_is_a_usage_error` |
| `test_mismatch_prints_a_warning` | deleted | it set the profile by name; its rewrite with `ABX_PROFILE` and `ABX_PORT`, as the issue asks, is the `work` case of `test_a_chrome_with_another_profile_on_the_port_prints_the_warning` (tests commit), which passes on main |
| `test_abx_port_alone_means_whatever_chrome_is_on_that_port` | deleted | it asserts the exemption the issue removes; the `None` case of the new warning test asserts the warning |
| `test_non_numeric_port_is_a_usage_error` | the `name` parameter and its three `work` cases go | removed behaviour (named half); the three `ABX_PORT` cases stay |
| `test_relative_dir_is_taken_from_the_working_directory`, `test_empty_profile_dir_is_a_usage_error` | the `ABX_PROFILE_NAME` case and its `registry` line go | removed behaviour (named half); the `ABX_PROFILE` case stays |
| `test_no_name_keeps_the_defaults`, renamed `test_nothing_set_keeps_the_defaults` | name only | "name" meant a profile name |
| module docstring | drops `profiles.json`, `ABX_PROFILE_NAME` and `--profile` | removed behaviour |

### Other test files

| file | change | reason |
|---|---|---|
| `test_it_scripts.py` | `SCRIPTS` drops `t_profiles.py`; `test_docs_list_both_integration_scripts` is renamed `test_docs_list_the_integration_scripts` | the script is deleted |
| `test_slow_page.py`, `test_hung_page.py`, `test_tab_closes.py`, `test_output.py`, `test_new_tab_loading.py`, `test_download.py`, `test_challenge_count.py`, `test_paced_refusal.py`, `test_leave_site.py` | the environment variables each fixture clears drop `ABX_PROFILE_NAME` | no code reads it |
| `test_launch.py` | `monkeypatch.delenv("ABX_PROFILE_NAME", raising=False)` goes | no code reads it |
| `test_challenge_count.py` | the fixture docstring drops "ABX_PORT alone (see `command`) means no profile check probes a port." | no longer true: the exemption is gone, and the added stub keeps the check off the port |
| the fake-Chrome fixtures of `test_challenge_count.py`, `test_download.py`, `test_frames.py`, `test_hung_page.py`, `test_leave_site.py`, `test_move.py`, `test_new_tab_loading.py`, `test_output.py`, `test_paced_refusal.py` (two), `test_slow_page.py`, `test_tab_closes.py` | one added line each: `monkeypatch.setattr(chrome, "user_data_dir", lambda port: None)` | added only; see "Decisions made without you" |

### `stealth-check/t_profiles.py` (14 checks)

Deleted whole, as the issue asks. Its checks of the named route (launch by name, two profiles side by side, state
per profile, no warning per profile, `ABX_PORT` contradicting a profile) cover removed behaviour. Its check that
`ABX_PORT` alone gives no warning asserts the removed exemption. Unit tests cover its kept-behaviour checks: the
warning on a stale entry (`test_a_chrome_with_another_profile_on_the_port_prints_the_warning`) and the
everyday-dir refusal (`test_default_chrome_data_dir_is_refused_from_env`,
`test_the_everyday_chrome_dir_exits_2_before_chrome_is_touched`). The main-against-branch run above shows the
warning end to end on a real Chrome.

## Decisions made without you

Each is recorded in `DECISIONS.md`, in the entry for this issue (#460).

- `--profile` is a usage error with argparse's own message, because the flag no longer exists. In front of the
  command, argparse reads the value as the command: `invalid choice: 'x'`. `ABX_PROFILE_NAME` is an ignored
  variable. The issue allowed either for each, and a refusal of the variable would need code that reads it.
- The fake-Chrome fixtures that set `ABX_PORT` alone stub `chrome.user_data_dir` to return `None`. Without the
  exemption, `check_profile` ran `lsof` there, found the pytest process listening on the fake server's port, read
  no `--user-data-dir` from its command line, and six tests failed on the warning line
  (`r1-coder/unit-before-stubs.txt`). The stub fakes the Chrome's profile as the fixtures already fake `ensure`.
- No integration check replaces `t_profiles.py`.
- The dated pages under `docs/` and the loop walkthrough keep their named-profile text. The lane instructions in
  `dev-skills/devel-loop-workflow/scripts/burn-down.js` still name `t_profiles.py`; a proposed issue covers them.
- Fix wave 1: another Chrome build without `--user-data-dir` (Canary, Beta, Chrome for Testing) also counts as an
  unknown profile, because each has its own default data dir. The fixture stubs from round 1 stay: with the fix the
  fixtures pass without them (`rf1-coder/no-stubs.txt`), and the stubs keep those tests from calling `lsof` and
  `ps`.

## Follow-ups

- The port range check (#238) stays open: it still applies to `ABX_PORT`. Its `profiles.json` port half and its two
  review nits (RV2-1, the `ABX_PROFILE_NAME` case of `test_relative_dir_is_taken_from_the_working_directory`;
  RV2-2, `profile` being a str or a Path by branch) no longer apply.
- The `~name` crash (#239) stays open: it still applies to `ABX_PROFILE`. Its `profiles.json` `dir` half no longer
  applies.
- This PR closes the `lsof` call without `-b` in `t_profiles.py` (#241), which concerns only the deleted script.

## Unproven or not exercised

- The 20 focus and frontmost checks of the integration run, in every run on this branch: the screen was locked
  (`r1-coder/screen-state.txt`, `r1-verifier/screen-state.txt` and `r2-verifier/screen-state.txt` read
  `com.apple.loginwindow`). The diff changes one line of `chrome.profile_pid`, which `chrome.launch` calls before it
  starts Chrome; it changes no focus code. An unlocked `t_abx.py` run on main covers these checks.
- The `ABX_PORT`-alone warning on a real Chrome is proven with a fake `HOME`; a run against the real
  `~/.agent-chrome` was not made, because tests never use that profile.
- The forwarder runs used a Python forwarder on the same Mac. An `ssh -L` and a `socat` listener are proven by the
  unit test and the round 2 in-process probe only (`r2-verifier/parse-probe.txt`).
- The round 2 verifier's nit on the Google Chrome command-line match (V460r2-1, below) is shown only in-process: an
  end-to-end run needs the everyday Chrome on a debugging port, which the project rules forbid.

## Deferred

None. No should-fix finding is open, and the only not-exercised items are the focus checks a locked screen forces,
so no follow-up issue was filed.

## Nits

- **C460-1** (coder) `abx --profile x snapshot` prints argparse's `invalid choice: 'x'`, which names the value and not
  the flag (`r1-coder/usage.txt`).
- **C460-2** (coder) The `#460:` docstring of `test_a_chrome_with_another_profile_on_the_port_prints_the_warning`
  restates what its `expected` line computes; it sits in the tests commit.
- **V460-2** (round 1 verifier) A loop over the one-element tuple `("ABX_PROFILE",)` could be one `monkeypatch.delenv`
  call (`r1-verifier/tests-diff.txt`).
- **V460-3** (round 1 verifier) Commands with `ABX_PORT` alone now pay `chrome.user_data_dir` (`lsof` and `ps`) each
  time: median 43 ms of 20 calls (`r1-verifier/repro.txt`).
- **V460r2-1** (round 2 verifier) `chrome.parse_user_data_dir` keeps the default dir only when the text before the
  first ` -` ends in `/Contents/MacOS/Google Chrome`. A Google Chrome command line whose first argument is not a flag,
  or whose install path holds ` -`, now gives `None` where main gave the everyday data dir
  (`r2-verifier/parse-probe.txt`). Suggested fix: match the executable with
  `re.match(r".*?/Contents/MacOS/Google Chrome(?= |$)", cmdline)`.
- **R460-1** (reviewer) The PR body's Verification section cited `t_abx.py` only at round 1. The gatekeeper replaced
  it with the round 2 result.

## Gatekeeper decisions

- Merge rule: the last verifier (round 2) and the last reviewer (round 1) have no blocking finding and no failed
  check; the reviewer read the final code; the unit suite passes after `git merge origin/main`; this report proves the
  Done-when. The PR merges with no deferred follow-up issue.
- Test changes: the removed and changed test lines are all in bd465fe5 and are ruled in `DECISIONS.md` ("Ruling: the
  #460 removed and changed test lines"). Every later commit adds test lines only, and the branch has no merge commit.
- The out-of-scope note on `dev-skills/devel-loop-workflow/scripts/burn-down.js`, which still names `t_profiles.py`,
  became one issue (#489); the three proposals for it were the same finding.
- An open issue about `t_profiles.py` waiting for its probe server through the environment's proxy (#388) also
  names `stealth-check/rt_enable.py` as having the same defaults. This PR deletes `t_profiles.py` only, so #388 stays
  open with a comment that only its `rt_enable.py` note still applies.

## Checks by round

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (20 NOT-EXERCISED lines, each saying screen locked)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red: the tests commit df4343d2 on main's code: 3 failed (ABX_PROFILE_NAME picked port 9336 from profiles.json; --profile reached Run; ABX_PORT alone printed no warning), 1198 passed; the three pins for kept behaviour pass | pass | `r1-coder/red.txt` |
| full unit suite on the fix commit bd465fe5, -n 12: 1178 passed | pass | `r1-coder/unit.txt` |
| full unit suite on the fix commit bd465fe5, serial: 1178 passed | pass | `r1-coder/unit-serial.txt` |
| integration t_abx.py on the fix, CDP 9335 / web 8771, screen locked: SUMMARY: 302 PASS, 0 FAIL, 20 not exercised, 1555 INFO; exit 0 (t_abx.py is unchanged and sets ABX_PORT with ABX_PROFILE) | pass | `r1-coder/integration.txt` |
| focus and frontmost checks of the integration run (20 NOT-EXERCISED lines, each saying screen locked) | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow, so the run records them as NOT-EXERCISED |
| tests diff from the tests commit (git diff df4343d2 bd465fe5 -- abx/tests stealth-check/t_abx.py, plus the stat of the t_profiles.py deletion): it removes and changes only the lines listed with a reason in REPORT.md 'Deleted and changed tests', which await the r1 verifier's ruling; the 12 fixture stub lines are added only | pass | `r1-coder/tests-diff.txt` |
| issue proof: `abx --profile x snapshot` exits 2 with argparse's message before any run starts (`invalid choice: 'x'`); `abx snapshot --profile x` exits 2 (`unrecognized arguments: --profile x`); --help lists no --profile | pass | `r1-coder/usage.txt` |
| issue proof: no code reads profiles.json or ABX_PROFILE_NAME: rg for profiles.json, ABX_PROFILE_NAME, any_profile, "--profile" and args.profile in abx/abx/ finds nothing on the branch (exit 1) and 9 lines of cli.py on main | pass | `r1-coder/no-named-grep.txt` |
| issue proof and main-vs-branch regression run on one throwaway Chrome (CDP 9340, profile <scratch>/other, HOME=<scratch>/fakehome): ABX_PORT alone prints no warning on main and line 2 `warning: the Chrome on port 9340 runs profile <scratch>/other, not <scratch>/fakehome/.agent-chrome; …` on the branch; ABX_PORT with the matching ABX_PROFILE prints ok and the page line on both; with a profiles.json mapping x to that Chrome, main runs --profile x and ABX_PROFILE_NAME=x as agent x, the branch exits 2 on --profile x and runs ABX_PROFILE_NAME=x as agent main with the warning; no branch run took longer than main's | pass | `r1-coder/port-alone.txt` |
| issue proof: each kept check still has a test: mutants of the everyday-dir refusal, the numeric ABX_PORT check, the empty-dir check and the warning line each fail tests/test_profiles.py (8, 4, 1 and 2 failures), and putting the ABX_PORT-alone exemption back fails the new warning test; unmutated 27 passed | pass | `r1-coder/mutants.txt` |
| issue proof: skills/browser/SKILL.md loses the named-profile sentence (8216 to 8179 words) | pass | `r1-coder/skill-words.txt` |
| issue proof: a case-insensitive search of README.md, SKILL.md, DESIGN-abx.md, TELLS.md and abx/abx/ for profiles.json, ABX_PROFILE_NAME, --profile, named profile and t_profiles finds 18 lines on main and one on the branch, README's mention of the unit test file test_profiles.py | pass | `r1-coder/docs-grep.txt` |

Nits:
- **C460-1** In front of the command, `abx --profile x snapshot` prints argparse's `invalid choice: 'x'`, which names the value and not the flag; after the command the message is `unrecognized arguments: --profile x`. Both exit 2. A message naming --profile would need code that knows the removed flag; left as argparse prints it. — usage.txt
- **C460-2** The `#460:` docstring of test_a_chrome_with_another_profile_on_the_port_prints_the_warning restates what its `expected` line computes. It sits in the tests commit, so removing it now would be a changed test line; left as is. — abx/tests/test_profiles.py at bd465fe5

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": ["main-vs-branch regression run of the same 13 cases on throwaway Chromes and the local probe page: every case gives the same exit code and lines on both builds except the intended ones (1, 1b, 5, 6, 9's message, the warning hint without `/ profiles.json` in 4 and 10b) and case 10 (finding V460-1); the branch is at most 0.06 s slower per case"], "not_exercised": ["focus and frontmost checks of the integration run"], "blocking": 1, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at c30e043b, -n 12: 1178 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at c30e043b (CDP 9335, web 8771, screen locked, load 5.74): SUMMARY 302 PASS, 0 FAIL, 20 not exercised, exit 0 | pass | `r1-verifier/integration.txt` |
| focus and frontmost checks of the integration run | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow; t_abx.py records 20 NOT EXERCISED lines |
| tests-untouched diff df4343d2..HEAD (no merge commits): removed and changed test lines only in bd465fe5, each ruled accepted in DECISIONS.md ('Ruling: the #460 removed and changed test lines') | pass | `r1-verifier/tests-diff.txt` |
| issue proof, ABX_PORT alone: Chrome A on 9340 runs <scratch>/other; main prints no warning, the branch prints line 2 `warning: the Chrome on port 9340 runs profile <scratch>/other, not <scratch>/fakehome/.agent-chrome` on snapshot and on `open` of the local page (cases 1, 1b) | pass | `r1-verifier/repro.txt` |
| issue proof, named routes gone: `abx --profile x snapshot` exits 2 (argparse invalid choice) where main ran it as agent x; ABX_PROFILE_NAME=x with a profiles.json is ignored (exit 0, agent main) where main exited 2, and an audit hook records profiles.json opened `never` on the branch and once on main (cases 5, 5b, 6) | pass | `r1-verifier/repro.txt` |
| issue proof, docs and code: no line in README.md, DESIGN-abx.md, TELLS.md, skills/ or abx/abx/ names --profile, ABX_PROFILE_NAME, profiles.json, named profiles or any_profile (rg exit 1; 19 lines on main) | pass | `r1-verifier/no-named-grep.txt` |
| issue proof, kept checks end to end: everyday data dir, non-numeric ABX_PORT and empty ABX_PROFILE exit 2 on both builds with nothing started on 9342; a matching ABX_PROFILE prints no warning and another one prints the warning on both builds (cases 2, 3, 4, 7, 8, 9) | pass | `r1-verifier/repro.txt` |
| main-vs-branch regression run of the same 13 cases on throwaway Chromes and the local probe page: every case gives the same exit code and lines on both builds except the intended ones (1, 1b, 5, 6, 9's message, the warning hint without `/ profiles.json` in 4 and 10b) and case 10 (finding V460-1); the branch is at most 0.06 s slower per case | fail | `r1-verifier/repro.txt` |

Findings:
- **V460-1** (blocking) When the program listening on ABX_PORT is not Chrome (an ssh -L tunnel, socat, a container port forward, all ways to reach a Chrome started elsewhere), chrome.user_data_dir reads that program's command line, finds no --user-data-dir and returns the everyday Chrome's data dir. With ABX_PORT alone the branch now prints `warning: the Chrome on port 9343 runs profile ~/Library/Application Support/Google/Chrome, not ~/.agent-chrome` on every command, even when the Chrome behind the forwarder runs ~/.agent-chrome; main printed nothing. The line is false, it names the user's everyday Chrome, and SKILL.md tells the agent to stop on it. No setting silences it on the branch: ABX_PROFILE set to the Chrome's real dir warns the same way (pre-existing on main, case 10b), and ABX_PORT alone was the one route that did not. — repro.txt cases [main] 10 (exit 0, `ok`, no warning) and [branch] 10 (line 2 `warning: the Chrome on port 9343 runs profile <scratch>/fakehome/Library/Application Support/Google/Chrome, not <scratch>/fakehome/.agent-chrome`), Chrome B's command line holds --user-data-dir=<scratch>/fakehome/.agent-chrome (launch 9341 line); tunnel-unit.txt (ssh -L command line: [] on main, the warning on the branch)

Nits:
- **V460-2** `for name in ("ABX_PROFILE",): monkeypatch.delenv(name, raising=False)` loops over a one-element tuple; `monkeypatch.delenv("ABX_PROFILE", raising=False)` says the same in one line. — tests-diff.txt
- **V460-3** Commands with ABX_PORT alone now pay chrome.user_data_dir (lsof + ps) each time: median 43 ms of 20 calls with a Chrome on the port, 42 ms with none (one machine, load about 6). Inside the 10 s bound; the same cost every ABX_PROFILE command already pays. — repro.txt (chrome.user_data_dir x20 lines)

### rf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py on the fix"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the fix (24fe1134 + chrome.py, DESIGN-abx.md, README.md, DECISIONS.md), -n 12: 1188 passed (1178 + the 10 cases of the new test) | pass | `rf1-coder/unit.txt` |
| tests-untouched diff of this wave (git log -p --first-parent --no-merges fbf5dc35..HEAD -- abx/tests stealth-check/t_abx.py): only the test commit 24fe1134, which adds one parametrized test to abx/tests/test_profiles.py; 0 removed or changed lines, nothing uncommitted | pass | `rf1-coder/tests-diff.txt` |
| issue proof on the fix: ABX_PORT alone with a throwaway Chrome on another profile (CDP 9340) still prints line 2 `warning: the Chrome on port 9340 runs profile <scratch>/other, not <scratch>/fakehome/.agent-chrome; ...` on snapshot and on open (cases 1, 1b), the same lines as before the fix | pass | `rf1-coder/repro.txt` |
| main-vs-branch regression run of the r1 verifier's 13 cases on two throwaway Chromes (CDP 9340, 9341), a forwarder on 9343 and the local probe page, with main 6ce90c93, the branch before the fix (fbf5dc35) and with it: the fix changes only cases 10 and 10b; in case 10 (ABX_PORT alone through the forwarder) it prints what main prints, no warning; in 10b it drops the false warning that main and the pre-fix branch print; every other difference from main is one r1 intended (1, 1b, 4's hint, 5, 6, 9's message); screen locked, no case depends on focus | pass | `rf1-coder/compare.txt` |
| integration stealth-check/t_abx.py on the fix | not-exercised | this fix wave's brief says no full t_abx.py run: the verifier after the fix runs it; the wave changes no launch, focus or CDP code |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at ff00b33f, -n 12: 1188 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at ff00b33f (CDP 9335, web 8771, load 5.46, screen locked): SUMMARY 302 PASS, 0 FAIL, 20 not exercised, exit 0 | pass | `r2-verifier/integration.txt` |
| focus and frontmost checks of the integration run | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow; all 20 NOT-EXERCISED lines in integration.txt name the locked screen |
| tests-untouched diff: the fix wave fbf5dc35..HEAD removes or changes 0 test lines (24fe1134 adds one parametrized test); no merge commits on the branch; the 129 removed lines of bd465fe5 are ruled in DECISIONS.md ('Ruling: the #460 removed and changed test lines'); nothing uncommitted under abx/tests or t_abx.py | pass | `r2-verifier/tests-diff.txt` |
| issue proof at ff00b33f: ABX_PORT alone with Chrome A on another profile prints line 2 `warning: the Chrome on port 9340 runs profile <scratch>/v460r2/other, not <scratch>/v460r2/fakehome/.agent-chrome` on snapshot and open, main prints none (1, 1b); `abx --profile x snapshot` exits 2 invalid choice (5); ABX_PROFILE_NAME=x is ignored and the audit hook records profiles.json opened `never` (6); the kept checks exit 2 on both builds (7, 8, 9); rg finds no named-profile mention in README.md, DESIGN-abx.md, TELLS.md, skills/, abx/abx/ (exit 1) | pass | `r2-verifier/repro.txt` |
| V460-1 re-check: with ABX_PORT alone through a forwarder to Chrome B, branch and main both print `ok` and no warning (case 10, same lines); with ABX_PROFILE set to Chrome B's dir the branch prints no warning where main prints the false `runs profile <scratch>/v460r2/fakehome/Library/Application Support/Google/Chrome` (10b); in-process, an ssh -L listener gives user_data_dir None and no line on the branch | pass | `r2-verifier/compare.txt` |
| main 6ce90c93 vs branch ff00b33f regression run, the r1 verifier's 13 cases on two throwaway Chromes (CDP 9340, 9341), a forwarder on 9343 and stealth-check/www on 8790: 2, 3, 5b, 7, 8, 10 give the same exit code and lines; 1, 1b, 4 (hint loses `/ profiles.json`), 5, 6, 9 (message) differ as the issue intends; 10b loses main's false warning; no case where main does better; branch at most 0.16 s slower in one run per case (case 6) | pass | `r2-verifier/compare.txt` |

Nits:
- **V460r2-1** parse_user_data_dir keeps the default dir only when the text before the first ` -` ends in `/Contents/MacOS/Google Chrome`. A Google Chrome command line whose first argument is not a flag (`... Google Chrome https://example.test/`) or whose install path holds ` -` (`/Volumes/Apps - Work/Google Chrome.app/...`) now gives None where main gave the everyday data dir, so with ABX_PROFILE set the warning main printed is gone. Not reproduced end to end: it needs the everyday Chrome on a debugging port, which the project rules forbid; the in-process probe shows the parse difference only. — parse-probe.txt ([main] and [branch] lines for `Google Chrome https://example.test/` and `/Volumes/Apps - Work/...`)

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 7cbd5991 (code identical to ff00b33f), -n 12: 1188 passed, exit 0 | pass | `r1-review/unit.txt` |

Nits:
- **R460-1** The Verification section is stale: it cites t_abx.py only at r1 and says 'the next verifier runs it on fix wave 1'. The r2 verifier ran it at ff00b33f (SUMMARY: 302 PASS, 0 FAIL, 20 not exercised, exit 0) and the forwarder case is fixed. A reader of the PR body sees a pending check that already passed. — gh pr view 488 body: 't_abx.py at r1: 302 PASS, 0 FAIL, 20 not exercised (screen locked); the next verifier runs it on fix wave 1.'; r2-verifier/integration.txt line 112: 'SUMMARY: 302 PASS, 0 FAIL, 20 not exercised, 1555 INFO; exit 0'
