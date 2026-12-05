# #189 A pacing wait longer than the agent can wait out is refused, not slept

Status: verifier round 1 gate `fail` on one blocking finding (V1, a mistyped `ABX_MAX_WAIT` crashed every command
with a traceback where main runs it). Fix wave rf1 makes it a usage error (`rf1-coder/repro-after.txt`); awaiting the
round 2 re-verify. The fix itself is proven end to end (`r1-verifier/killed-cli-*.txt`).

## What changed

- `abx/abx/pace.py`: `Pacer(max_wait=math.inf)`. `Pacer.before` computes the slot as before. If `slot - now` is over
  `max_wait`, it raises `pace.TooLong` inside the locked block before anything is written, so `pacing.json` is
  byte-identical: no slot reserved, nothing added to `hist`. The `paced: waiting` line now names a backoff
  (`(backoff after HTTP 429/503 on <domain>)`) the way it already named a cap.
- `abx/abx/cli.py`: `Run` passes `max_wait` from `ABX_MAX_WAIT` (default 540). Anything but a number of seconds
  >= 0 (`10m`, `abc`, `nan`, `-1`) ends every command with `error: ABX_MAX_WAIT must be a number of seconds, 0 or
  more, not '10m'`, exit 2, before Chrome is touched (rf1, V1). `Run.main` prints
  `error: paced: next act on <domain> allowed in Ns (<cap N per W | backoff after HTTP 429/503>); not waiting`,
  exit 1, no error screenshot (nothing reached the page).
- Docs: SKILL.md (run acts with a 10-minute timeout; what to do with the refusal; `ABX_MAX_WAIT`), README.md,
  DESIGN-abx.md, DECISIONS.md (default 540 s and why, decided without the user).
- Tests (9cc503a): five FakeTime tests in `abx/tests/test_pace.py` (added lines only), a new
  `abx/tests/test_paced_refusal.py` driving `cli.main` against a fake Chrome, and two changed rows in
  `abx/tests/CONTRACT.md` (`Pacer`, `Pacer.before`) for the r1 verifier to rule.

## Proof

| claim | main (8d4086f) | branch | evidence |
|---|---|---|---|
| the 7 #189 tests | 7 failed (no limit; cli.main sleeps 3600 s / 120 s) | pass | `r1-coder/red.txt`, `r1-coder/unit.txt` |
| killed-wait reproduction: cap 1 per 1h, retry every 600 s, tool kill at 600 s | asks 3600, 6600, 9600 ... 24600 s; `hist` grows each attempt; never acts in 8 | refused at once with the time left; `hist` stays `[0]`; acts at +3600 s | `r1-coder/killed-wait-main.txt`, `r1-coder/killed-wait-branch.txt` |
| full unit suite | | 507 passed | `r1-coder/unit.txt` |
| no test line changed after the tests commit | | empty diff | `r1-coder/test-diff.txt` |
| `ABX_MAX_WAIT=10m` / `abc` on `snapshot` and `scroll down` (V1) | runs the command (4 CDP methods) | before rf1: traceback, 0 CDP; after rf1: `error: ABX_MAX_WAIT must be …`, exit 2, 0 CDP, no traceback | `r1-verifier/bad-max-wait-main.txt`, `rf1-coder/repro-before.txt`, `rf1-coder/repro-after.txt` |
| rf1 unit suite | | 511 passed; new bad-value test red then green | `rf1-coder/unit.txt`, `rf1-coder/red.txt`, `rf1-coder/green.txt` |

## Unproven / not-exercised

- `stealth-check/t_abx.py` was not run (lane A owns its ports). No browser behaviour changed: the refusal happens
  before anything is sent to the page, and `test_paced_refusal.py` checks that through `cli.main` with a fake Chrome.
- Seen on main and left alone: a non-numeric `ABX_PORT` ends in an uncaught `ValueError` traceback, not an `error:`
  line (`r1-coder/bad-env-value.txt`). Open issue #172 covers it. `ABX_MAX_WAIT` no longer does (rf1).
- Open nits from r1-verifier, left for the reviewer or the follow-up: V2 (an act run without the 10-minute timeout
  can still be killed mid-wait under a short cap) and V4 (the refusal rounds the seconds down, so 540.4 s reads
  `540s`).

### Verifier round 1: end-to-end proof

`r1-verifier/killed_cli.py` runs `abx open https://paced.test/` three times as real processes on the real clock
against a fake Chrome (`abx_child.py`, nothing launched, nothing fetched), cap 1 per 1h, last act 10 s earlier, each
killed with SIGKILL after 5 s as a tool timeout would. Main keeps every killed slot: it asks 3589.9, 7184.9, 10779.9 s
and `hist` grows to `[-10, 3590, 7190, 10790]`. The branch prints the refusal, exits 1 in 0.1 s, sends only
`Target.getTargets`/`Target.attachToTarget`, and leaves `pacing.json` byte-identical. The two changed `CONTRACT.md`
rows are ruled accepted in `DECISIONS.md`.

## Gates

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-189-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red run: the 7 new #189 tests fail on main's code (8d4086f) for the reason they target: the 5 FakeTime tests have no max_wait/TooLong to call; both cli.main tests show abx sleeping the hold (`error: AssertionError: abx slept 3600s` / `120s`) instead of refusing; the other 73 pace tests pass | pass | `r1-coder/red.txt` |
| unit suite green at cfd8f4b (507 passed) | pass | `r1-coder/unit.txt` |
| tests-untouched: nothing under abx/tests or stealth-check/t_abx.py changed after tests commit 9cc503a (empty diff); the tests commit itself changes two CONTRACT.md rows (Pacer, Pacer.before) for the r1 verifier to rule, and only adds lines to test_pace.py and the new test_paced_refusal.py (tests-commit.txt) | pass | `r1-coder/test-diff.txt` |
| issue proof (Done when): a wait over the limit raises TooLong naming domain, seconds and reason (cap 1 per 1h / backoff after HTTP 429/503) with pacing.json byte-identical and no sleep; a wait at the limit sleeps as today; the killed-wait reproduction keeps hist at [t0] through 5 refused retries and acts at t0+3600; cli.main `open` on a held site prints the refusal on line 1, exit 1, no screenshot, no Page.navigate/Input/captureScreenshot sent, pacing.json unchanged; ABX_MAX_WAIT=60 refuses a 120 s hold | pass | `r1-coder/unit.txt` |
| main-vs-branch regression run, killed_wait.py (cap 1 per 1h, a retry every 600 s, tool kill at 600 s): main asks 3600, 6600, 9600 ... 24600 s, hist grows by one slot per attempt and it never acts in 8 attempts (killed-wait-main.txt); the branch refuses at once with the remaining time, hist stays [0], and acts at +3600 s with hist [0, 3600] | pass | `r1-coder/killed-wait-branch.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run: the brief reserves t_abx.py for lane A (fixed ports); unit tests only. The refusal happens before anything is sent to the page, and cli.main is driven end to end against a fake Chrome websocket in test_paced_refusal.py; no screen-state was recorded because no browser was launched. |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-189-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 1, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 6c82482, re-run by the verifier: 507 passed | pass | `r1-verifier/unit.txt` |
| tests-untouched: git log -p --first-parent --no-merges 9cc503a..HEAD -- abx/tests stealth-check/t_abx.py is empty (no merge commits on the branch); the tests commit's only changed lines are the Pacer and Pacer.before rows of CONTRACT.md, ruled accepted in DECISIONS.md by this verifier | pass | `r1-verifier/test-diff.txt` |
| issue proof (Done when), end to end: real `abx open https://paced.test/` processes on the real clock against a fake Chrome, cap 1 per 1h, last act 10 s ago, three attempts: each prints `error: paced: next act on paced.test allowed in 3590s (cap 1 per 1h); not waiting`, exit 1 in 0.1 s, only Target.getTargets/attachToTarget sent, no screenshot, pacing.json byte-identical, hist stays [-10]. Also the 7 #189 FakeTime/cli.main tests pass (unit-189.txt) and the issue's fake-clock reproduction keeps hist [0] and acts at +3600 s (killed-wait-fakeclock-branch.txt) | pass | `r1-verifier/killed-cli-branch.txt` |
| main-vs-branch regression run, same reproduction: main (8d4086f) sleeps 3589.9 s, is SIGKILLed, and keeps the slot; the next attempts ask 7184.9 s and 10779.9 s and hist grows [-10, 3590, 7190, 10790] (killed-cli-main.txt); the branch refuses at once with pacing.json unchanged (killed-cli-branch.txt). Fake-clock run of the issue's repro: main never acts in 8 attempts, branch acts at +3600 s (killed-wait-fakeclock-main.txt / -branch.txt) | pass | `r1-verifier/killed-cli-main.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run: the brief reserves t_abx.py for lane A (fixed ports), unit tests only. The screen was locked anyway (screen-state.txt: com.apple.loginwindow). The refusal happens before anything page-level is sent; killed-cli-branch.txt drives the real CLI in its own process against a fake Chrome. |

Findings:
- **V1** (blocking) Severity (a), main does better on the same reproduction. A non-numeric ABX_MAX_WAIT (e.g. `10m`, the window syntax pacing.json caps use, or `abc`) makes every abx command, observe commands like `snapshot` included, die in Run() with a Python traceback: no `error:` line on stdout, no action-log row, nothing sent to Chrome. On main the same environment runs the command (it reaches Chrome and sends its CDP calls). Main has the same class of crash for ABX_PORT (open #172), but this PR adds a new variable that breaks commands that never pace. — bad-max-wait-branch.txt (4/4 runs: `ValueError: could not convert string to float: '10m'`, traceback True, 0 CDP methods sent) vs bad-max-wait-main.txt (4/4 runs reach Chrome, 4 CDP methods, an `error:` line from the fake Chrome's empty replies, no traceback)

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-189-coder", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V1 reproduced before the fix with the verifier's script at 9d90c82: ABX_MAX_WAIT=10m/abc on snapshot and scroll down, 4/4 runs `ValueError: could not convert string to float`, traceback, 0 CDP methods sent | pass | `rf1-coder/repro-before.txt` |
| red run: the new cli.main test (ABX_MAX_WAIT 10m, abc, nan, -1 on `snapshot` must give exit 2, an `error: ABX_MAX_WAIT` line and no CDP) fails 4/4 at 5d0adff: 10m/abc raise ValueError out of cli.main, nan/-1 are accepted and the command runs (exit 1 from the fake Chrome's empty replies) | pass | `rf1-coder/red.txt` |
| green: test_paced_refusal.py 6 passed after the fix | pass | `rf1-coder/green.txt` |
| V1 reproduction after the fix, same script: 4/4 runs print `error: ABX_MAX_WAIT must be a number of seconds, 0 or more, not '10m'` (or 'abc') on line 1, exit 2, no traceback, 0 CDP methods sent | pass | `rf1-coder/repro-after.txt` |
| full unit suite at 152e657: 511 passed | pass | `rf1-coder/unit.txt` |
| tests-untouched: git log -p --first-parent --no-merges 9cc503a..HEAD -- abx/tests stealth-check/t_abx.py shows only the added bad-value test (0 removed or changed lines, no merge commits), so no ruling is needed | pass | `rf1-coder/test-diff.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run: the brief reserves t_abx.py for lane A (fixed ports), unit tests only. The change only parses an environment variable before Chrome is touched; repro-after.txt drives the real CLI in its own process against a fake Chrome. |
