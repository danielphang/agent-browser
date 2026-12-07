# #172 report: profile settings checked once at the boundary

## What changed
- `profile_settings` (`abx/abx/cli.py`) checks `ABX_PORT` once, before the name branch, with `str.isdecimal()`. A
  non-numeric value (`92x2`, empty, `9²22`) prints `error: ABX_PORT=<value> is not a port number` and exits 2 with
  Chrome untouched. On main it was a `ValueError` traceback and exit 1. The named branch's `isdigit` check is gone:
  `isdigit` let `9²22` through to an `int()` that crashed.
- The profile dir is `Path(profile).expanduser().absolute()`. The everyday-Chrome guard, `check_profile` and the
  `--user-data-dir` that `open -na` hands Chrome now name one dir. Chrome runs in `/`, so on main a relative dir could
  pass the guard (checked against abx's cwd) and still name the everyday data dir from Chrome's cwd.
- Fix wave rf1 (r1 verifier V1): an empty `ABX_PROFILE` or profiles.json `dir` prints `error: the profile dir is
  empty; set ABX_PROFILE or the profiles.json "dir" to a path` and exits 2 with Chrome untouched. `Path('')` is `.`,
  so `.absolute()` had made abx's cwd the profile and a real Chrome wrote `Default/` there.
- Fix wave rvf1 (r1 review RV1): a relative profiles.json `dir` is joined to `$ABX_HOME`, the folder that holds
  profiles.json, before the `ABX_PROFILE` contradiction check. A named profile is one set of logins: with the cwd
  rule, `--profile work` with `{"dir": "work-chrome"}` was a different Chrome profile in every repo abx ran from.
  Absolute and `~` dirs are unchanged; an empty dir is still exit 2.
- Docs: README.md (profiles section), DESIGN-abx.md (Configuration; Chrome lifecycle `--user-data-dir=<profile
  dir>`, RV3), DECISIONS.md (#172 entry).

## Proof
| claim | evidence |
|---|---|
| Main: `ABX_PORT=92x2 abx snapshot` prints a traceback, exit 1 | `r1-coder/repro-main-cli.txt` |
| Branch: the same command prints `error: ABX_PORT=92x2 is not a port number`, exit 2 (also `''`, `9²22`) | `r1-coder/repro-branch-cli.txt` |
| Main: from a scratch cwd, the default data dir spelled relative to `/` passes the guard and names the everyday dir from Chrome's cwd `/` | `r1-coder/repro-main-relative.txt` |
| Branch: the same spelling becomes `<scratch cwd>/Users/.../Chrome` (not the everyday dir); from cwd `/` it is refused, exit 2 | `r1-coder/repro-branch-relative.txt` |
| Branch, real throwaway Chrome on 9335: `ABX_PROFILE=relprof` from a scratch cwd launches Chrome with `--user-data-dir=<scratch cwd>/relprof`, Chrome's cwd is `/`, the profile lands under the scratch cwd | `r1-coder/real-chrome-relative.txt` |
| Unit tests for the Done-when red at the tests commit, green on the fix | `r1-coder/red.txt`, `r1-coder/pytest.txt` |
| Before rf1: an empty `ABX_PROFILE` or `dir` became abx's cwd, and a real Chrome on 9335 wrote its profile there | `r1-verifier/real-chrome-branch.txt`, `rf1-coder/repro-before.txt` |
| rf1: the empty-dir test is red before the fix (`DID NOT RAISE Fail`), green after; 608 unit tests pass | `rf1-coder/red.txt`, `rf1-coder/pytest.txt` |
| rf1, real CLI: `ABX_PROFILE=` and a `{"dir": ""}` profile print the error line, exit 2; nothing listens on 9335 after; the cwd stays empty | `rf1-coder/repro-after-cli.txt` |
| rf1: t_abx.py at aeeeaf4 130 PASS, 0 FAIL; the FAILs in runs 1-2 are the open flakes #209 and #149 (the pre-fix tree passed in the same session) | `rf1-coder/integration-3.txt`, `rf1-coder/flakes.txt` |
| Before rvf1: one profiles.json entry `{"dir": "work-chrome"}` gave `<repoA>/work-chrome` from repoA and `<repoB>/work-chrome` from repoB | `r1-review/named-relative.txt` |
| rvf1: the new test is red before the fix (`repoA/work-chrome`; a matching `ABX_PROFILE` refused as a contradiction), green after; 609 unit tests pass | `rvf1-coder/red.txt`, `rvf1-coder/pytest.txt` |
| rvf1: the review's own script now gives `<home>/work-chrome` from both cwds; absolute and `~` dirs unchanged, empty dir exit 2, the everyday dir spelled relative to `$ABX_HOME` refused | `rvf1-coder/repro-after.txt` |
| rvf1, real throwaway Chrome on 9335: `--profile work` from repoA launches Chrome with `--user-data-dir=<home>/work-chrome`; from repoB the same Chrome answers with no `warning:` line; both cwds stay empty | `rvf1-coder/real-cli-named.txt` |
| rvf1: t_abx.py at 6c2620b 130 PASS, 0 FAIL; t_profiles.py 16/16 | `rvf1-coder/integration.txt`, `rvf1-coder/t_profiles.txt` |
| rvf1 verifier: RV1 re-checked through the real `profile_settings` on main, pre-fix and branch code; a real throwaway Chrome got `--user-data-dir=<home>/work-chrome` from repoA and was reused from repoB with no warning | `rvf1-verifier/named-cases.txt`, `rvf1-verifier/real-cli-named.txt` |
| r2 review, real CLI at 8debdfc: `ABX_PORT=92x2`, `''`, `9²22 abx snapshot` print `error: ABX_PORT=<v> is not a port number`, exit 2 | `r2-review/issue-proof-cli.txt` |
| Gatekeeper: every verdict gated, none fail or invalid; the last verifier (rvf1) and last reviewer (r2) gate pass | `gates.txt` |
| Gatekeeper: `git merge origin/main` is already up to date (merge base 826c34a = origin/main); full unit suite on macOS 609 passed, exit 0 | `rebased-tests.txt` |

## Gatekeeper
- Last verifier: rvf1-verifier, gate pass, no findings. Last reviewer: r2-review, gate pass, 3 nits. No blocking
  finding, no failed check. Spot check: `rvf1-verifier/real-cli-named.txt` shows `--user-data-dir=<scratch>/home/work-chrome`
  from repoA and `exit=0` with 0 `warning:` lines from repoB, as the verdict claims; `r2-review/issue-proof-cli.txt`
  shows the exact error line and `exit=2` for all three ports.
- Test changes: `git log -p --first-parent --no-merges 6791b76..HEAD -- abx/tests stealth-check/t_abx.py` removes
  0 lines (18 added in facfe00 and c470954); the tests commit 6791b76 adds 33 and removes 0. Nothing to rule.
- Code is unchanged since 6c2620b, where the last integration run (130 PASS, 0 FAIL) and the last reviewer's diff
  read happened; later commits add evidence only.

## Unproven or not exercised
- Focus checks: the screen was locked in every round (`*/screen-state.txt`: `com.apple.loginwindow`), so
  t_abx.py's 3 launch/focus checks are not exercised on the final code. This diff does not touch launch or focus
  code (`chrome.py` and `restore_front` unchanged); only the dir string handed to `open` changes, and only for a
  relative dir.
- Main was never launched with a relative profile: from Chrome's cwd `/` it could open the everyday data dir.
- Two t_abx.py runs (rf1 runs 1-2, rvf1 verifier run 1) had FAILs matching the open flakes #209 and #149, in checks
  that use no profile setting; the reruns at the same code were 130 PASS, 0 FAIL (`rf1-coder/flakes.txt`,
  `rvf1-verifier/flakes.txt`).

## Deferred
- #238: a port outside 1-65535 (`ABX_PORT=0`, `99999`, or a profiles.json port) still reaches `chrome.ensure`, which
  launches Chrome (`r1-coder/out-of-scope-edges.txt`; on main too). It also carries the r2 review nits RV2-1
  (the named case of `test_relative_dir_is_taken_from_the_working_directory` now passes only because cwd is
  `$ABX_HOME`, `r2-review/mutation-no-home-join.txt`) and RV2-2 (`profile` is a str or a Path depending on the branch).
- #239: a `~name` profile dir (`~agent-chrome`, missing slash) raises an uncaught `RuntimeError` from `expanduser`,
  traceback and exit 1 (`rvf1-coder/out-of-scope-tilde.txt`; on main too).
- RV2-3 (this report missed the rvf1-verifier round) is fixed here by regenerating the tables.

## Decisions made without you
- Deviation from the issue's proposed fix: `check_profile` keeps its `resolved()` calls, which also equate symlinks
  and firmlinks. Dropping them fails `test_match_prints_nothing[symlink]` (`r1-coder/deviation-check-profile.txt`).
- `absolute()`, not `resolve()`: absolute dirs reach Chrome byte for byte as before.
- A non-numeric `ABX_PORT` with a profile name now says `is not a port number`, not `contradicts profile` (exit 2 both).
- An empty profile dir is exit 2, like an empty `ABX_PORT`, not a fallback to `~/.agent-chrome` (rf1).
- A relative profiles.json `dir` is joined to `$ABX_HOME`, not refused (rvf1): refusing would turn the named case
  of an existing test red, and a path relative to its config file is the common convention.

## Checks by round

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-172-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: commit 6791b76 adds 33 lines to abx/tests/test_profiles.py and removes none; 7 cases red at it for the issue's reasons (ValueError from int() for ABX_PORT '92x2', '' and '9²22' without a name and '9²22' with one; cli.main raises ValueError instead of printing the error line; Run.profile stays PosixPath('rel') for ABX_PROFILE and for a profiles.json dir) | pass | `r1-coder/red.txt` |
| full unit suite (cd abx && uv run pytest -q): 606 passed | pass | `r1-coder/pytest.txt` |
| issue proof, unit (test_profiles.py): ABX_PORT '92x2', '' and '9²22' raise Fail code 2 with and without a name; cli.main(['snapshot']) with ABX_PORT=92x2 prints exactly 'error: ABX_PORT=92x2 is not a port number', exits 2, chrome.ensure not called; ABX_PROFILE='rel' and a profiles.json dir 'rel' give Run.profile == <cwd>/rel; the default data dir spelled relative to cwd / is refused with exit 2 | pass | `r1-coder/pytest.txt` |
| issue proof, real CLI: ABX_HOME=<scratch> ABX_PORT=92x2 abx snapshot prints 'error: ABX_PORT=92x2 is not a port number', exit 2 (also '' and '9²22'); main code prints a ValueError traceback, exit 1 (repro-main-cli.txt) | pass | `r1-coder/repro-branch-cli.txt` |
| issue proof, real Chrome (throwaway, port 9335, branch only): abx snapshot with ABX_PROFILE=relprof from a scratch cwd launches Chrome whose ps command line holds --user-data-dir=<scratch cwd>/relprof; that Chrome's cwd is / (lsof); the profile is created under the scratch cwd and /relprof does not exist; Chrome killed after | pass | `r1-coder/real-chrome-relative.txt` |
| issue proof, guard and launch agree: from a scratch cwd the default data dir spelled relative to / passes the guard and Run.profile is <scratch cwd>/Users/.../Chrome, not the everyday dir; from cwd / the same spelling is refused, exit 2. Main code: the guard passed and the relative path named the everyday dir from Chrome's cwd / (repro-main-relative.txt) | pass | `r1-coder/repro-branch-relative.txt` |
| tests-untouched diff: git diff 6791b76 -- abx/tests stealth-check/t_abx.py is empty at HEAD; the tests commit adds lines only | pass | `r1-coder/tests-diff.txt` |
| integration t_abx.py at 26d322e (lane A, screen locked): 130 PASS, 0 FAIL, 5 not exercised (focus checks only), exit 0; 'launch: exact Chrome flags' passes with the absolute run dir unchanged | pass | `r1-coder/integration.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before both Chrome runs; integration.txt NOT EXERCISED lines |
| main-vs-branch regression run | not-exercised | The verifier's check. The coder ran main only on the issue's scenarios (repro-main-cli.txt, repro-main-relative.txt) and never launched Chrome from main with a relative profile: from Chrome's cwd / it could name the everyday data dir. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-172-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click)"], "blocking": 0, "should_fix": 1, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on branch HEAD bfde7d7 (cd abx && uv run pytest -q): 606 passed, exit 0 | pass | `r1-verifier/pytest.txt` |
| tests-untouched diff: tests commit 6791b76 adds 33 lines to abx/tests/test_profiles.py and removes none; git log -p --first-parent --no-merges 6791b76..HEAD -- abx/tests stealth-check/t_abx.py is empty; no merge commits on the branch. No test line removed or changed, so no DECISIONS.md ruling is needed | pass | `r1-verifier/tests-diff.txt` |
| issue proof, unit: the branch's test_profiles.py run against main's code fails 7 cases for the issue's reasons (ValueError from int() for '92x2', '', '9²22' unnamed and '9²22' named; cli.main traceback case; Run.profile stays PosixPath('rel') twice) and all pass on the branch | pass | `r1-verifier/main-code-branch-tests.txt` |
| issue proof, real CLI: ABX_HOME=<scratch> ABX_PORT=92x2 abx snapshot prints exactly 'error: ABX_PORT=92x2 is not a port number', exit 2 on the branch (also '', '9²22', and '9²22' with --profile work); main prints a ValueError traceback, exit 1, for all four | pass | `r1-verifier/cli-branch.txt` |
| issue proof, real throwaway Chrome on 9335 (branch): from a scratch cwd, ABX_PROFILE=relprof abx open http://127.0.0.1:8799/fields.html (local stealth-check/www page) exits 0 and snapshot shows the page; ps shows --user-data-dir=<scratch cwd>/relprof; lsof shows Chrome's cwd is /; the profile is under the scratch cwd and /relprof does not exist | pass | `r1-verifier/real-chrome-branch.txt` |
| main-vs-branch regression run, same reproduction (repro.py: real profile_settings + real chrome.ensure argv, launch stubbed) over 24 cases: the only cases main handled and the branch refuses are ABX_PORT ' 9222', '9222\n', '+9222', '9_222' (see V2, judged not a regression); relative dirs move from Chrome's cwd / to abx's cwd; the default data dir spelled relative to / passes main's guard and names the everyday dir from Chrome's cwd (everyday data dir: True), on the branch it does not; absolute and ~ dirs reach Chrome byte for byte as on main | pass | `r1-verifier/main-vs-branch.txt` |
| named-profile regression run: stealth-check/t_profiles.py (two throwaway Chromes on 9336/9337) 16/16 PASS on main 826c34a and 16/16 PASS on the branch; the check lists differ only in the run dir timestamp | pass | `r1-verifier/t_profiles-main-vs-branch.txt` |
| integration stealth-check/t_abx.py on branch HEAD bfde7d7 (lane A): SUMMARY 130 PASS, 0 FAIL, 5 not exercised, exit 0; 'launch: exact Chrome flags' passes with the absolute run dir unchanged | pass | `r1-verifier/integration.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before the real-Chrome run and before t_abx.py; integration.txt lists 5 not exercised |

Findings:
- **V1** (should-fix) An empty ABX_PROFILE (e.g. `export ABX_PROFILE=` left in a shell) or an empty profiles.json dir passes the guard and, after this PR's .absolute(), becomes abx's working directory as the Chrome profile: Chrome writes its profile (Default/, BrowserMetrics, caches) straight into whatever directory the agent runs abx from, typically the user's repo. Main passed '.' to a Chrome whose cwd is / (inferred, not run on main since it may fall back to the everyday data dir), so this is not a main-vs-branch regression, but this PR is the line that decides where an empty value lands and the issue asks to validate the profile setting once at this boundary, as it does for an empty ABX_PORT. The coder saw it and deferred it (DECISIONS.md #172, out-of-scope-edges.txt). — real-chrome-branch.txt (=== empty profile: ps shows --user-data-dir=<scratch cwd-empty>; ls <cwd> lists Chrome profile files: Default, BrowserMetrics, component_crx_cache, ...); repro-branch.txt (ABX_PROFILE='' -> argv --user-data-dir=<cwd>)

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-172-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first (fix wave rf1): facfe00 adds test_empty_profile_dir_is_a_usage_error (ABX_PROFILE='' and a profiles.json dir ''); both cases red before the fix with 'DID NOT RAISE Fail' | pass | `rf1-coder/red.txt` |
| full unit suite (cd abx && uv run pytest -q) with the fix: 608 passed, exit 0 (606 from r1 plus the 2 new cases) | pass | `rf1-coder/pytest.txt` |
| V1 fix, real CLI from an empty scratch cwd with ABX_PORT=9335: ABX_PROFILE='', --profile blank ({"dir": ""}) and ABX_PROFILE_NAME=blank with ABX_PROFILE='' each print 'error: the profile dir is empty; set ABX_PROFILE or the profiles.json "dir" to a path', exit 2; nothing listens on 9335 before or after; the cwd has 0 entries after. Before the fix Run.profile equalled the cwd for both spellings (repro-before.txt) | pass | `rf1-coder/repro-after-cli.txt` |
| tests-untouched diff: git log -p --first-parent --no-merges 6791b76..HEAD -- abx/tests stealth-check/t_abx.py shows only facfe00, 7 added lines, 0 removed or changed; no merge commits. No DECISIONS.md ruling needed | pass | `rf1-coder/tests-diff.txt` |
| integration stealth-check/t_abx.py (lane A, screen locked), run 3 at committed aeeeaf4: 130 PASS, 0 FAIL, 5 not exercised, exit 0. Runs 1 and 2 on the same abx/ content had FAILs that are open-issue flakes with matching signatures: #164 RV1 (#209, previous keyup in the key window) once and #34 (#149, no ?popup=1 request) twice; #34 tracks abx wait duration (>= 5.5 s fail, <= 5.1 s pass), and the pre-fix tree passed it in the same session at 4.8 s (integration-prefix.txt, 130 PASS). See flakes.txt | pass | `rf1-coder/integration-3.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before every integration run; integration-3.txt lists 5 not exercised |
| main-vs-branch regression run | not-exercised | The verifier's check (r1-verifier/main-vs-branch.txt covers r1). Main passed '.' to a Chrome in / for an empty profile; not launched from main, since Chrome may fall back to the everyday data dir. |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-172-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on branch HEAD b3561c1 (cd abx && uv run pytest -q): 608 passed, exit 0 | pass | `r2-verifier/pytest.txt` |
| tests-untouched diff: 6791b76..HEAD touches only abx/tests/test_profiles.py, 7 insertions, 0 removed or changed lines (facfe00); no merge commits on the branch, origin/main 826c34a is the merge base. No DECISIONS.md ruling needed | pass | `r2-verifier/tests-diff.txt` |
| issue proof, unit: branch test_profiles.py on main 826c34a's code fails 9 cases for the issue's reasons (ValueError from int() for '92x2', '', '9²22' unnamed and named; the cli.main traceback case; Run.profile stays PosixPath('rel') twice; the two rf1 empty-dir cases DID NOT RAISE Fail); 34 pass. All 43 pass on the branch | pass | `r2-verifier/main-code-branch-tests.txt` |
| issue proof, real CLI: ABX_PORT=92x2 and ABX_PORT='' abx snapshot print 'error: ABX_PORT=<v> is not a port number', exit 2 on the branch; main prints a ValueError traceback, exit 1 (section 2 of the file) | pass | `r2-verifier/real-cli-chrome.txt` |
| V1 (fix wave rf1), real CLI on the branch from an empty scratch cwd with ABX_PORT=9335: ABX_PROFILE='', ABX_PROFILE_NAME=blank, ABX_PROFILE_NAME=blank with ABX_PROFILE='', and --profile blank (profiles.json dir '') each print 'error: the profile dir is empty; set ABX_PROFILE or the profiles.json "dir" to a path', exit 2; nothing listens on 9335 before or after; the cwd holds 0 entries after (r1 reproduced Chrome writing Default/ there) (section 1 of the file) | pass | `r2-verifier/real-cli-chrome.txt` |
| issue proof, real throwaway Chrome on 9335 (branch HEAD): from a scratch cwd, ABX_PROFILE=relprof abx open http://127.0.0.1:8799/fields.html (local stealth-check/www) exits 0, snapshot shows 'Fields page'; ps shows --user-data-dir=<cwd-rel>/relprof; lsof shows Chrome's cwd is /; the profile files are under <cwd-rel>/relprof and /relprof does not exist (section 3 of the file; script real_cli_chrome.sh) | pass | `r2-verifier/real-cli-chrome.txt` |
| main-vs-branch regression run, same reproduction (repro.py: each tree's real profile_settings and chrome.ensure argv, launch stubbed), 28 cases: every difference is the issue's intended change or a refusal. ABX_PORT crashes become exit 2; relative dirs ('rel', '../x', '.', ' ') move from Chrome's cwd / to abx's cwd; the default data dir spelled relative to / names the everyday dir from Chrome's cwd on main (everyday data dir: True) and not on the branch; all four empty-dir spellings, which main sent to Chrome as --user-data-dir=. (Chrome opens /), are exit 2 on the branch. The only inputs main ran and the branch refuses are ABX_PORT ' 9222', '9222\n', '+9222', '9_222' (r1 V2, judged not a regression) and the empty dirs (refused on purpose by rf1). Absolute and ~ dirs reach Chrome byte for byte as on main (raw runs repro-main.txt, repro-branch.txt; script repro.py) | pass | `r2-verifier/main-vs-branch.txt` |
| integration stealth-check/t_abx.py on branch HEAD b3561c1 (lane A, first attempt): SUMMARY 130 PASS, 0 FAIL, 5 not exercised, exit 0; 'launch: exact Chrome flags' passes with the absolute run dir | pass | `r2-verifier/integration.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before the real-Chrome run and before t_abx.py; integration.txt lists the 5 as NOT-EXERCISED |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-172-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py", "main-vs-branch regression run"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on branch HEAD 95b9f2d (cd abx && uv run pytest -q): 608 passed, exit 0 | pass | `r1-review/pytest.txt` |
| tests-untouched diff: origin/main...HEAD touches only abx/tests/test_profiles.py, 40 added and 0 removed lines, in the two test commits 6791b76 and facfe00; no merge commits; origin/main 826c34a is still the merge base. No DECISIONS.md ruling needed | pass | `r1-review/tests-diff.txt` |
| integration stealth-check/t_abx.py | not-exercised | Reviewer round, no code change since the r2 verifier ran it at b3561c1 (130 PASS, 0 FAIL, ../r2-verifier/integration.txt); 95b9f2d adds evidence files only. Screen locked (screen-state.txt: com.apple.loginwindow). |
| main-vs-branch regression run | not-exercised | The verifier's check, done at the current code in ../r2-verifier/main-vs-branch.txt (28 cases, no case where main does better); the reviewer re-read it, did not rerun it. |

Findings:
- **RV1** (should-fix) A relative profiles.json "dir" is now resolved against abx's working directory, so one named profile becomes a different Chrome profile in every directory the agent runs abx from. `--profile work` with {"dir": "work-chrome"} gives <repoA>/work-chrome from repoA and <repoB>/work-chrome from repoB. A named profile exists to be one persistent set of logins (#19): from the second repo, either the Chrome already on the port gets a check_profile warning, or a fresh profile with no logins is created inside that repo (the same harm as V1, a Chrome profile written into the user's working tree). The cwd rule fits ABX_PROFILE, an env var set per shell. It does not fit a value in a config file under $ABX_HOME. Main was broken differently (Chrome resolved it against /), so this is not a main-vs-branch regression, but this PR is where the meaning of a relative dir gets set and documented. — named-relative.txt (script named_relative.py: real cli.profile_settings, no Chrome; the same profiles.json from two cwds gives two dirs)

### rvf1-coder — coder round 3

gate: `{"gate": "pass", "stage": "issue-172-code", "round": 3, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first (fix wave rvf1): c470954 adds test_relative_registry_dir_is_taken_from_the_folder_of_profiles_json (11 lines, none removed). Red at b6ffcbc for both reasons RV1 names: from cwd repoA the profile is <tmp>/repoA/work-chrome, not <home>/work-chrome; and an ABX_PROFILE of <home>/work-chrome is refused as 'contradicts profile' (contradiction.py) | pass | `rvf1-coder/red.txt` |
| full unit suite (cd abx && uv run pytest -q) with the fix: 609 passed, exit 0 (608 from rf1 plus the new test) | pass | `rvf1-coder/pytest.txt` |
| RV1 fix at 6c2620b: the r1 review's own reproduction (r1-review/named_relative.py, unchanged) gives <scratch>/home/work-chrome from both repoA and repoB; the matching ABX_PROFILE case is accepted; through the real profile_settings an absolute dir and a ~ dir are unchanged, an empty dir is still exit 2 'profile dir is empty', the everyday data dir spelled relative to $ABX_HOME is refused exit 2, a cwd-relative ABX_PROFILE against a relative dir is a contradiction (exit 2), and a relative ABX_HOME puts profiles.json and the dir in the same folder; repoA and repoB stay empty | pass | `rvf1-coder/repro-after.txt` |
| RV1 fix, real CLI and real throwaway Chrome on 9335 (script real_cli_named.sh, local stealth-check page): profiles.json {"work": {"dir": "work-chrome", "port": 9335}}; from repoA `abx --profile work open http://127.0.0.1:8799/fields.html` exits 0 and ps shows --user-data-dir=<scratch>/home/work-chrome; from repoB `abx --profile work snapshot` exits 0 on the same page, no warning: line, same Chrome pid; the profile lands in <home>/work-chrome, repoA and repoB stay empty, /work-chrome does not exist; Chrome killed after (empty listener lines mean no listener) | pass | `rvf1-coder/real-cli-named.txt` |
| tests-untouched diff: no merge commits, merge base is origin/main 826c34a; git log -p --first-parent --no-merges 6791b76..HEAD -- abx/tests stealth-check/t_abx.py shows facfe00 and c470954 only, 18 added and 0 removed lines; this wave adds 11 and removes 0. No DECISIONS.md ruling needed | pass | `rvf1-coder/tests-diff.txt` |
| integration stealth-check/t_abx.py at 6c2620b (lane A, screen locked): SUMMARY 130 PASS, 0 FAIL, 5 not exercised, exit 0; 'launch: exact Chrome flags' passes with the absolute run dir unchanged | pass | `rvf1-coder/integration.txt` |
| named-profile regression: stealth-check/t_profiles.py at 6c2620b (two throwaway Chromes on 9336/9337, absolute dirs): 16/16 passed, exit 0 | pass | `rvf1-coder/t_profiles.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before the real-Chrome run, t_abx.py and t_profiles.py; integration.txt lists 5 NOT-EXERCISED lines, all focus checks |
| main-vs-branch regression run | not-exercised | The verifier's check. RV1 is not a main-vs-branch regression (main handed Chrome the relative dir, which Chrome resolved from /); main was not launched with a relative dir because from Chrome's cwd / it could name the everyday data dir. |

### rvf1-verifier — verifier round 3

gate: `{"gate": "pass", "stage": "issue-172-verify", "round": 3, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| RV1 re-check through the real cli.profile_settings (named_cases.py, no Chrome) on main 826c34a, pre-fix b6ffcbc and branch c98dada: on the branch {"dir": "work-chrome"} gives <home>/work-chrome from both repoA and repoB; ABX_PROFILE=<home>/work-chrome is accepted from both; ABX_PROFILE=<repoA>/work-chrome is now the contradiction (exit 2); absolute and ~ dirs are identical on all three codes; empty dir still exit 2; repoA/repoB stay empty. The r1 review's own named_relative.py, unchanged, now prints one dir for both cwds | pass | `rvf1-verifier/named-cases.txt` |
| the fix wave's test pins RV1: test_relative_registry_dir_is_taken_from_the_folder_of_profiles_json fails on the pre-fix code (b6ffcbc tree + c470954 test file: profile is repoA/work-chrome) and passes at c98dada | pass | `rvf1-verifier/red-green.txt` |
| RV1 end to end, real abx CLI and a real throwaway Chrome on 9335 (rvf1-coder's real_cli_named.sh rerun by the verifier, local stealth-check page): from repoA `abx --profile work open` exit 0 and ps shows --user-data-dir=<scratch>/home/work-chrome; from repoB `snapshot` exit 0, same Chrome pid, no warning: line; nothing written into repoA, repoB or /work-chrome; Chrome killed after | pass | `rvf1-verifier/real-cli-named.txt` |
| full unit suite at c98dada (cd abx && uv run pytest -q): 609 passed, exit 0 | pass | `rvf1-verifier/pytest.txt` |
| tests-untouched diff: no merge commits, merge base origin/main 826c34a; 6791b76..HEAD touches abx/tests only in facfe00 and c470954, 18 added lines and 0 removed; this fix wave adds 11 and removes 0. No DECISIONS.md ruling needed | pass | `rvf1-verifier/tests-diff.txt` |
| integration stealth-check/t_abx.py at c98dada: rerun 130 PASS, 0 FAIL, 5 not exercised, exit 0. Run 1 (integration.txt) had 2 FAILs, both known flakes main already has (#209 keyup lead pad, #149 wait popup); t_abx.py uses no named profile, the only code this wave changed (run 1 in integration.txt, flake analysis in flakes.txt) | pass | `rvf1-verifier/integration-rerun.txt` |
| main-vs-branch regression run (named_cases.py, same cases on main's and the branch's profile_settings): no case where main does better. Relative dir: main hands Chrome the bare 'work-chrome' (Chrome resolves it from /), branch <home>/work-chrome; absolute and ~ identical; empty dir: main '.', branch exit 2 (the V1 fix) | pass | `rvf1-verifier/named-cases.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before every run; integration-rerun.txt lists the 5 NOT-EXERCISED lines, all focus checks |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "issue-172-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 8debdfc (cd abx && uv run pytest -q): 609 passed, exit 0 | pass | `r2-review/pytest.txt` |
| tests-untouched diff: origin/main 826c34a..HEAD touches only abx/tests/test_profiles.py, 51 added and 0 removed lines; 0 removed test lines in git log -p --first-parent --no-merges 6791b76..HEAD; no merge commits. No DECISIONS.md ruling needed | pass | `r2-review/tests-diff.txt` |
| issue proof, real CLI at 8debdfc: ABX_PORT=92x2, '' and 9²22 abx snapshot print 'error: ABX_PORT=<v> is not a port number', exit 2; code unchanged since the rvf1 fix commit 6c2620b | pass | `r2-review/issue-proof-cli.txt` |
| integration stealth-check/t_abx.py | not-exercised | Reviewer round; no code change since 6c2620b (issue-proof-cli.txt, empty diff), where rvf1-verifier ran it: 130 PASS 0 FAIL (../rvf1-verifier/integration-rerun.txt). Screen locked (screen-state.txt). |
| main-vs-branch regression run | not-exercised | The verifier's check; done in ../r2-verifier/main-vs-branch.txt (28 cases) and for the rvf1 named cases in ../rvf1-verifier/named-cases.txt; re-read, not rerun. |
