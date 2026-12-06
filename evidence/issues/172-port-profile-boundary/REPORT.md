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
- Docs: README.md (profiles section), DESIGN-abx.md (Configuration), DECISIONS.md (#172 entry).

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

## Unproven or not exercised
- Focus checks: the screen was locked (`r1-coder/screen-state.txt`), so t_abx.py's launch and focus checks are
  not exercised. This diff does not touch launch or focus code; only the dir string handed to `open` changes, and
  only for a relative dir.
- Main was never launched with a relative profile: from Chrome's cwd `/` it could open the everyday data dir.
- Port range (1-65535) is out of scope (`r1-coder/out-of-scope-edges.txt`), proposed as a new issue.

## Decisions made without you
- Deviation from the issue's proposed fix: `check_profile` keeps its `resolved()` calls, which also equate symlinks
  and firmlinks. Dropping them fails `test_match_prints_nothing[symlink]` (`r1-coder/deviation-check-profile.txt`).
- `absolute()`, not `resolve()`: absolute dirs reach Chrome byte for byte as before.
- A non-numeric `ABX_PORT` with a profile name now says `is not a port number`, not `contradicts profile` (exit 2 both).
- An empty profile dir is exit 2, like an empty `ABX_PORT`, not a fallback to `~/.agent-chrome` (rf1).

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
