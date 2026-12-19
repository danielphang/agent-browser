# #189 A pacing wait longer than the agent can wait out is refused, not slept

Status at merge (head 46bd009, the merge of origin/main 53960da): **merged under the "at the cap" branch of the merge
rule.** No blocking finding and no failed check is open. The last verifier round (rvf1, round 3) passed, and the last
review round (r2) passed with fixes: 0 blocking, one should-fix (RR1) and two nits (RR2, RR3). The review loop used
both of its reviewer rounds, so RR1 and the open nits are deferred to #256 (see "Deferred"), not sent to another fix wave.
RR3 (this report lacked the last two rounds) is closed: the Gates section below is a fresh `report.py` run.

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
- Tests: tests commit 9cc503a adds five FakeTime tests to `abx/tests/test_pace.py` (added lines only) and a new
  `abx/tests/test_paced_refusal.py` driving `cli.main` against a fake Chrome, and changes two rows in
  `abx/tests/CONTRACT.md` (`Pacer`, `Pacer.before`), ruled accepted in DECISIONS.md by the r1 verifier. rf1 adds one
  parametrized bad-value test (5d0adff, added lines only).

## Proof

| claim | main (8d4086f) | branch | evidence |
|---|---|---|---|
| the 7 #189 tests | 7 failed (no limit; cli.main sleeps 3600 s / 120 s) | pass | `r1-coder/red.txt`, `r1-coder/unit.txt` |
| killed-wait reproduction on a fake clock: cap 1 per 1h, retry every 600 s, tool kill at 600 s | asks 3600, 6600, 9600 ... 24600 s; `hist` grows each attempt; never acts in 8 | refused at once with the time left; `hist` stays `[0]`; acts at +3600 s | `r1-coder/killed-wait-*.txt`, rerun at the PR head `rvf1-coder/killed-wait-*.txt` |
| real `abx open` processes on the real clock against a fake Chrome, cap 1 per 1h, last act 10 s earlier, SIGKILL after 5 s | sleeps each attempt until killed; asks 3590, 7185, 10780 s; `hist` grows to `[-10, 3590, 7190, 10790]` | `error: paced: … allowed in 3590s (cap 1 per 1h); not waiting`, exit 1 in 0.1 s, only `Target.getTargets`/`attachToTarget` sent, `pacing.json` byte-identical | `r1-verifier/killed-cli-*.txt`, `r2-verifier/killed-cli-*.txt` |
| a valid `ABX_MAX_WAIT` reaches the Pacer | | `ABX_MAX_WAIT=4000`: the 3590 s wait is slept as on main | `r2-verifier/killed-cli-branch-under-limit.txt` |
| `ABX_MAX_WAIT=10m` / `abc` / `nan` / `-1` / `''` (V1, V3) | runs the command (no such variable), 4 CDP methods | before rf1: `10m`/`abc` traceback, `nan`/`-1` accepted as a limit; after: `error: ABX_MAX_WAIT must be …`, exit 2, 0 CDP, no traceback | `r2-verifier/max-wait-values-main.txt`, `rf1-coder/repro-before.txt`, `rf1-coder/red.txt`, `r2-verifier/max-wait-values-branch.txt` |
| `ABX_MAX_WAIT` unset / `0` / `30` / `inf` | reaches Chrome, 4 CDP methods | the same | `r2-verifier/max-wait-values-main.txt`, `r2-verifier/max-wait-values-branch.txt` |
| full unit suite | | 511 passed at the PR head | `rvf1-coder/unit.txt` |
| no test line removed or changed after the tests commit | | 0 removed or changed lines; only rf1's added test | `rvf1-coder/test-diff.txt` |


## Merge rule at the gatekeeper

| condition | state | evidence |
|---|---|---|
| (1) no open blocking finding, no failed check in the last verifier (rvf1) and last reviewer (r2) verdicts | holds | `gates.txt` |
| (2) a reviewer read the final diff | holds: r2 read the diff at 5787421; nothing outside `evidence/` changed since | `gatekeeper/test-diff.txt` |
| test-change rule | holds: 0 removed or changed test lines in the branch's own commits after 9cc503a, and an empty `--remerge-diff` of merge 46bd009 on the test paths; the tests commit's two `CONTRACT.md` rows are ruled accepted in DECISIONS.md | `gatekeeper/tests-untouched-merged.txt`, `gatekeeper/test-diff.txt` |
| (3) unit suite after `git merge origin/main` | holds: merge 46bd009 of origin/main 53960da (conflicts in `cli.py` and DECISIONS.md, both sides kept), 665 passed on macOS | `rebased-tests.txt` |
| (4) REPORT.md proves the Done-when | holds | Proof table above |
| at the cap, open should-fix/nit/not-exercised go to one follow-up issue | review cap reached (r1 and r2 reviewer rounds used); RR1 and the nits are deferred to #256 | `r2-review/verdict.json`, #256 |

Spot checks of raw files the last two verdicts cite: `rvf1-verifier/report-tables-diff.txt` (diff exit 0),
`rvf1-verifier/unit.txt` (511 passed), `r2-review/mutations.txt` (MAX_WAIT_S 0, 3, 3000 each leave 511 passing),
`r2-review/killed-wait-branch.txt` (refused 6 times with `hist=[0]`, acts at +3600 s). Each says what its verdict
claims (`gatekeeper/spot-check.txt`).

## Unproven / not-exercised

- `stealth-check/t_abx.py` was not run (lane A owns its ports), so no focus check ran on this code. No browser
  behaviour changed: `Pacer.before` raises in `act()` before `chrome.frontmost()` is read and before anything is sent
  to the page, and `test_paced_refusal.py` checks that through `cli.main` with a fake Chrome. The diff does not touch
  `chrome.py` or the `restore_front` calls.
- Seen on main and left alone: a non-numeric `ABX_PORT` ends in an uncaught `ValueError` traceback, not an `error:`
  line (`r1-coder/bad-env-value.txt`, open #172). SKILL.md:82-84 says usage errors print only on stderr, but a bad
  profile setting prints `error:` on stdout (`r1-review/verdict.json` summary).
- Open should-fix, deferred to #256:
  - RR1: the 540 s default (`pace.MAX_WAIT_S`) is pinned by no test; 0, 3 and 3000 all leave the suite green
    (`r2-review/mutations.txt`). A working test with added lines only is `r2-review/default_limit_probe_test.py`.
- Open nits, deferred to #256:
  - V2: an act run without the 10-minute timeout can still be killed mid-wait under a short cap (`r1-verifier`).
  - V4: the refusal rounds to whole seconds, so 540.4 s reads `allowed in 540s` (`r1-verifier`).
  - R2-1: an empty `ABX_MAX_WAIT` is a usage error rather than the default (`r2-verifier/max-wait-values-branch.txt`).
  - RV2: SKILL.md's 429/503 sentence says the next act sleeps up to 30 min before saying a wait over 9 min is refused.
  - RV3: `ABX_MAX_WAIT=inf` turns the limit off, and README does not say so.
  - RV4: `pace.before` builds the reason suffix with nested conditional f-strings; `cli.max_wait` stringifies the
    default only to parse it back.
  - RR2: after a 429/503 the act line says "the next act there waits Ns", but from the 4th 429 in a row that wait is
    refused, not slept (`r2-review/verdict.json`).

## Deferred

Follow-up issue: #256 (https://github.com/danielphang/agent-browser/issues/256). It lists every open finding with its
id, claim, evidence path and suggested fix: RR1 (should-fix, the 540 s default is not pinned by any test), the nits RR2,
RV2, RV3, RV4, R2-1, V2 and V4, RR3 (closed by this report), and the unexercised `t_abx.py` run. These are deferred
because the review loop used both of its reviewer rounds, so under the merge rule open should-fix and nit findings do
not block the merge (DECISIONS.md, "#189 merged at the review cap").

## Decisions made without you

- Merged at the review cap with RR1 (should-fix) and the nits deferred to #256, at the user's request. The earlier
  gatekeeper pass had been given "loop cap reached: false" by mistake and left the PR open for a fix wave
  (DECISIONS.md, "#189 merged at the review cap").

- The 540 s default for `ABX_MAX_WAIT` (a minute under Claude Code's 600 s foreground cap), the limit in the CLI
  rather than in `Pacer`, and exit 1 rather than 3 for a refusal (DECISIONS.md, "A pacing wait over `ABX_MAX_WAIT`
  is refused, not slept").
- The tests commit's two `CONTRACT.md` row changes, ruled accepted by the r1 verifier (DECISIONS.md, "Ruling: the two
  `CONTRACT.md` rows changed by the #189 tests commit").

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

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-189-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at f3ecfe1, re-run by the verifier: 511 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| tests-untouched: no merge commits in 9cc503a..HEAD; git log -p --first-parent --no-merges 9cc503a..HEAD -- abx/tests stealth-check/t_abx.py has 0 removed or changed lines (only the rf1 parametrized bad-value test, added), so no new ruling is needed; the tests commit's CONTRACT.md rows were ruled in r1 | pass | `r2-verifier/test-diff.txt` |
| issue proof (Done when), end to end at f3ecfe1: three real `abx open https://paced.test/` processes against a fake Chrome (cap 1 per 1h, last act 10 s ago) each print `error: paced: next act on paced.test allowed in 3590s (cap 1 per 1h); not waiting`, exit 1 in 0.1 s, only Target.getTargets/attachToTarget sent, pacing.json unchanged, hist stays [-10]; the fake-clock killed-wait repro keeps hist [0] through 6 refusals and acts at +3600 s (killed-wait-fakeclock-branch.txt); a valid ABX_MAX_WAIT=4000 still reaches the Pacer, so the 3590 s wait under it is slept as on main (killed-cli-branch-under-limit.txt) | pass | `r2-verifier/killed-cli-branch.txt` |
| main-vs-branch regression run, same reproductions: main (8d4086f) sleeps each attempt until SIGKILL and hist grows [-10, 3590, 7190, 10790] with asked waits 3590/7185/10780 s (killed-cli-main.txt); fake clock: main never acts in 8 attempts, hist grows to 9 slots (killed-wait-fakeclock-main.txt). ABX_MAX_WAIT values unset/0/30/inf behave on the branch as on main (reach Chrome, 4 CDP methods, same error lines from the fake Chrome) (max-wait-values-branch.txt vs max-wait-values-main.txt) | pass | `r2-verifier/killed-cli-main.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run: the brief reserves t_abx.py for lane A (fixed ports), unit tests only. Screen was locked (screen-state.txt: com.apple.loginwindow), so focus checks would be not-exercised anyway. The rf1 change only parses an environment variable before Chrome is touched; max-wait-values-branch.txt drives the real CLI in its own process against a fake Chrome. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-189-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 1, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 52c1e85 (PR head; branch base 8d4086f is origin/main, no merge needed), re-run by the reviewer: 511 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched: no merge commits in 9cc503a..HEAD; git log -p --first-parent --no-merges 9cc503a..HEAD -- abx/tests stealth-check/t_abx.py has 0 removed or changed lines (only 12 added lines in test_paced_refusal.py); the tests commit's two CONTRACT.md rows are ruled accepted in DECISIONS.md:1340 | pass | `r1-review/test-diff.txt` |
| issue proof (Done when), re-run by the reviewer: the issue's fake-clock killed-wait reproduction (cap 1 per 1h, retry every 600 s) on the branch refuses at once with the time left, hist stays [0], and acts at +3600 s; the FakeTime unit tests for over-limit refusal (pacing.json byte-identical, no sleep) and at-limit sleep are in the passing suite | pass | `r1-review/killed-wait-branch.txt` |
| main-vs-branch regression run, same reproduction on main 8d4086f: waits 3600, 6600 ... 24600 s, hist grows by one slot per killed attempt, never acts in 8 attempts (branch does better) | pass | `r1-review/killed-wait-main.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run: the brief reserves t_abx.py for lane A (fixed ports), unit tests only. The diff sends no new CDP method and the refusal happens before anything page-level is sent (r2-verifier/killed-cli-branch.txt: only Target.getTargets/attachToTarget). |

Findings:
- **RV1** (should-fix) REPORT.md is stale at the PR head. Its status line still says the work is at verifier round 1 gate `fail`, `awaiting the round 2 re-verify`, and it has no r2-verifier gate section, although the r2 verifier evidence was committed in 52c1e85 with gate pass. The PR body links this file as the full evidence, so a cold reader is told the PR is failing. — REPORT.md:3 `Status: verifier round 1 gate \`fail\` on one blocking finding (V1, ...` and `awaiting the round 2 re-verify`; ../r2-verifier/gate.txt `"gate": "pass"`; `grep -c r2-verifier REPORT.md` finds no gate section for it

### rvf1-coder — coder round 3

gate: `{"gate": "pass", "stage": "issue-189-coder", "round": 3, "role": "coder", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 2cd6073 (code unchanged by this wave, which edits only evidence): 511 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| tests-untouched: no merge commits in 9cc503a..HEAD; git log -p --first-parent --no-merges 9cc503a..HEAD -- abx/tests stealth-check/t_abx.py has 0 removed or changed lines (only the rf1 parametrized bad-value test, added), so no ruling is needed; the tests commit's CONTRACT.md rows were ruled in r1 | pass | `rvf1-coder/test-diff.txt` |
| issue proof (Done when), fake-clock killed-wait reproduction on the branch (cap 1 per 1h, retry every 600 s, kill at 600 s): refused at once with the time left in 6 attempts, hist stays [0], acts at +3600 s with hist [0, 3600] | pass | `rvf1-coder/killed-wait-branch.txt` |
| main-vs-branch regression run, same reproduction on main 8d4086f (= origin/main): asks 3600, 6600 ... 24600 s, hist grows one slot per killed attempt, never acts in 8 attempts (branch does better) | pass | `rvf1-coder/killed-wait-main.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run: the brief reserves t_abx.py for lane A (fixed ports), unit tests only. This wave changes only REPORT.md and adds this evidence folder; no code, test or doc outside evidence/ changed. |

### rvf1-verifier — verifier round 3

gate: `{"gate": "pass", "stage": "issue-189-verify", "round": 3, "role": "verifier", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| RV1 fixed: REPORT.md's status prose (lines 3-7) no longer says verifier round 1 failed or 'awaiting the round 2 re-verify'; it states the current state (V1/V3 closed by r2, review r1 pass-with-fixes, RV1 fixed in rvf1). A gate section exists for every round folder with a verdict.json, r2-verifier, r1-review and rvf1-coder included | pass | `rvf1-verifier/report-status.txt` |
| RV1 fixed: REPORT.md's Gates section is byte-identical to a fresh `report.py` run at HEAD fd298f9 (diff exit 0), so the tables were regenerated, not hand-edited | pass | `rvf1-verifier/report-tables-diff.txt` |
| RV1 fixed: every evidence path REPORT.md cites exists on disk (globs expanded in the trailing block); the PR body links REPORT.md on the issue branch, whose head is fd298f9 = this checkout | pass | `rvf1-verifier/report-paths.txt` |
| full unit suite at fd298f9 (the PR head), re-run by the verifier: 511 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| tests-untouched: no merge commits in 9cc503a..HEAD; git log -p --first-parent --no-merges 9cc503a..HEAD -- abx/tests stealth-check/t_abx.py has 0 removed lines (only rf1's added parametrized test). The fix wave 2cd6073..fd298f9 touches 0 files outside evidence/ | pass | `rvf1-verifier/test-diff.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run: the brief reserves t_abx.py for lane A (fixed ports), unit tests only. This fix wave changes only evidence files (test-diff.txt), so no browser behaviour could change. |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-189-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at the PR head 5787421 (branch base 8d4086f = origin/main, no merge needed), re-run by the reviewer: 511 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests-untouched: no merge commits in 9cc503a..HEAD; git log -p --first-parent --no-merges 9cc503a..HEAD -- abx/tests stealth-check/t_abx.py has 0 removed or changed lines (only rf1's added parametrized test); the tests commit's two CONTRACT.md rows are ruled accepted in DECISIONS.md | pass | `r2-review/test-diff.txt` |
| issue proof (Done when), re-run at HEAD: the issue's fake-clock killed-wait reproduction (cap 1 per 1h, retry every 600 s, kill at 600 s) is refused at once with the time left, hist stays [0], and acts at +3600 s with hist [0, 3600]; the FakeTime over-limit/at-limit tests are in the passing suite (unit.txt) | pass | `r2-review/killed-wait-branch.txt` |
| main-vs-branch regression run, same reproduction on origin/main 8d4086f: asks 3600, 6600 ... 24600 s, hist grows one slot per killed attempt, never acts in 8 attempts (branch does better) | pass | `r2-review/killed-wait-main.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run: the brief reserves t_abx.py for lane A (fixed ports), unit tests only. No code changed since f3ecfe1 (git diff --stat f3ecfe1 HEAD outside evidence/ is empty); the refusal sends only the attach calls (../r2-verifier/killed-cli-branch.txt) and the diff adds no CDP method. |

Findings:
- **RR1** (should-fix) The shipped default limit, the one number SKILL.md tells every agent to rely on ('An act sleeps at most 9 min ... run act commands with a 10-minute timeout'), is not pinned by any test. Setting MAX_WAIT_S to 0 (every paced act after the first refused, even the 2.5 s gap), 3 or 3000 (back over the 600 s tool timeout, so the issue returns for waits of 600-3000 s) leaves all 511 tests green. The FakeTime tests pass max_wait=540 explicitly, test_abx_max_wait_sets_the_limit sets ABX_MAX_WAIT=60, and the 3600 s CLI test only proves the default is under 3600. The docstring of test_abx_max_wait_sets_the_limit says 'A 2-minute hold is under the default limit' but nothing asserts it. A later edit to the default ships silently. — mutations.txt (MAX_WAIT_S 0, 3, 3000: '511 passed' each; control mutation of cli.max_wait: 115 failed); default-limit-probe.txt (the probe test passes at HEAD, fails for MAX_WAIT_S=0 and =3000)
