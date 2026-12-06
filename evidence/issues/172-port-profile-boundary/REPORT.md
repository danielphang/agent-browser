# #172 report: profile settings checked once at the boundary

## What changed
- `profile_settings` (`abx/abx/cli.py`) checks `ABX_PORT` once, before the name branch, with `str.isdecimal()`. A
  non-numeric value (`92x2`, empty, `9²22`) prints `error: ABX_PORT=<value> is not a port number` and exits 2 with
  Chrome untouched. On main it was a `ValueError` traceback and exit 1. The named branch's `isdigit` check is gone:
  `isdigit` let `9²22` through to an `int()` that crashed.
- The profile dir is `Path(profile).expanduser().absolute()`. The everyday-Chrome guard, `check_profile` and the
  `--user-data-dir` that `open -na` hands Chrome now name one dir. Chrome runs in `/`, so on main a relative dir could
  pass the guard (checked against abx's cwd) and still name the everyday data dir from Chrome's cwd.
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

## Unproven or not exercised
- Focus checks: the screen was locked (`r1-coder/screen-state.txt`), so t_abx.py's launch and focus checks are
  not exercised. This diff does not touch launch or focus code; only the dir string handed to `open` changes, and
  only for a relative dir.
- Main was never launched with a relative profile: from Chrome's cwd `/` it could open the everyday data dir.
- Port range and empty `ABX_PROFILE` are out of scope (`r1-coder/out-of-scope-edges.txt`), proposed as a new issue.

## Decisions made without you
- Deviation from the issue's proposed fix: `check_profile` keeps its `resolved()` calls, which also equate symlinks
  and firmlinks. Dropping them fails `test_match_prints_nothing[symlink]` (`r1-coder/deviation-check-profile.txt`).
- `absolute()`, not `resolve()`: absolute dirs reach Chrome byte for byte as before.
- A non-numeric `ABX_PORT` with a profile name now says `is not a port number`, not `contradicts profile` (exit 2 both).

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
