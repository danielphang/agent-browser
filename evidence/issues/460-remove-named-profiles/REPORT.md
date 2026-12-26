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

## Deleted and changed tests

The tests commit (df4343d2) only adds lines. The fix commit (bd465fe5) deletes and changes the lines below
(`r1-coder/tests-diff.txt`). "Removed behaviour" means the test covers only the named route or the `ABX_PORT`-alone
exemption that this PR removes. They need the verifier's ruling (r1) in `DECISIONS.md`.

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

## Follow-ups

- The port range check (#238) stays open: it still applies to `ABX_PORT`. Its `profiles.json` port half and its two
  review nits (RV2-1, the `ABX_PROFILE_NAME` case of `test_relative_dir_is_taken_from_the_working_directory`;
  RV2-2, `profile` being a str or a Path by branch) no longer apply.
- The `~name` crash (#239) stays open: it still applies to `ABX_PROFILE`. Its `profiles.json` `dir` half no longer
  applies.
- This PR closes the `lsof` call without `-b` in `t_profiles.py` (#241), which concerns only the deleted script.

## Unproven or not exercised

- The 20 focus and frontmost checks of the integration run: the screen was locked (`r1-coder/screen-state.txt`
  reads `com.apple.loginwindow`). The diff touches no launch or focus code.
- The `ABX_PORT`-alone warning on a real Chrome is proven with a fake `HOME`; a run against the real
  `~/.agent-chrome` was not made, because tests never use that profile.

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
