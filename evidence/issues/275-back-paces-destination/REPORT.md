# #275 `abx back` paces on the page it loads

Status: coder fix wave rf1, after verifier round 1. The reviewer and gatekeeper rounds add their sections below.

## What changed
- `abx/abx/cli.py` `cmd_back`: it already read the history entry it loads; it now passes that entry's domain to
  `act()` (`pace.domain_of(prev["url"])`), as `cmd_open` passes its URL's. Before, `act()` read the current page, so
  `back` paced, capped and backed off on the page it leaves.
- Effect after a 429/503 hold: `back` out of the held site loads the other page at once and leaves the hold as it
  was; `back` into the held site waits out the hold or, past `ABX_MAX_WAIT`, is refused with nothing sent; a 429 met
  on the way back holds only the site loaded, no longer the one left.
- `DESIGN-abx.md` Pacing names the rule. `skills/browser/SKILL.md` gets one sentence: `back` counts on the site it
  goes back to.
- Tests first (commit 9b1e7a94, added lines only): two `cli.main` tests on a fake Chrome in
  `abx/tests/test_paced_refusal.py`, and `stealth-check/t_abx.py` check 177 inside the [::1] 429 check.
- No new CDP method, no new tell; the gap kind (`act`, median 2.5 s) is unchanged.
- Fix wave rf1 (verifier finding V1-check177-cache): the t_abx.py 429 test server sends `Cache-Control: no-store`,
  as rate limiters do (one added line). Before, main's `back` went into the hold and showed the 429 page again
  without a request (inferred: from cache), so the server saw no second `/first` and check 177's "no second
  request" clause could not fail (`rf1-coder/repro-main-cacheable.txt` vs `repro-main-no-store.txt`).

## Proof it works
- Unit (a), `r1-coder/proof-unit.txt`: `back` from example.com (held 1 h) to example.org prints `ok` and the
  example.org url line, sends `Page.navigateToHistoryEntry`, never sleeps, and keeps example.com's hold and streak.
  On main it printed `error: paced: next act on example.com allowed in 3600s …` (`r1-coder/red.txt`).
- Unit (b): `back` into held example.com exits 1 with `error: paced: next act on example.com allowed in 3600s
  (backoff after HTTP 429/503); not waiting`, sends no history navigation, leaves pacing.json byte-identical. On main
  it exited 0 after navigating into the hold (`r1-coder/red.txt`).
- Integration check 177 (`r1-coder/it/transcript.txt`): during the 429 hold, `abx open` a 127.0.0.1 page then
  `abx back` prints `error: paced: next act on ::1 allowed in 136s (backoff after HTTP 429/503); not waiting`, and
  the 429 server's hits stay `['/first']`. Full run: 177 PASS, 0 FAIL, 5 not exercised (`r1-coder/integration.txt`).
- Check 177 against main, with the 429 page no-store (`rf1-coder/integration-main.txt`): main's `back` exits 0 into
  the hold and the server sees `['/first', '/first']`, so the check now fails on main through both clauses. On the
  branch it passes in both rf1 runs (`rf1-coder/integration-fails.txt`).

## Unproven or not exercised
- Focus checks: the screen was locked (`r1-coder/screen-state.txt`). The diff touches no launch or focus code.
- rf1 integration runs: the only FAILs outside the 429 checks are tracked main flakes (#209, #149) on checks that
  run before the 429 server starts (`rf1-coder/integration-fails.txt`).

## Out of scope (proposed follow-up)
- A link `click` that lands on another site has the same root: `act()` paces on the page the click starts on, so a
  cross-site link into a held site is not paced there. Its destination is not known before the click.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore)", "main-vs-branch regression run (integration check 177 on main)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit 9b1e7a94 with main's cli.py; both new tests fail for the bug itself: (a) back out of example.com prints `error: paced: next act on example.com allowed in 3600s` (paced on the page it leaves), (b) back into held example.com exits 0 (navigated into the hold); 691 others pass | pass | `r1-coder/red.txt` |
| unit suite at HEAD f16916b8: 693 passed | pass | `r1-coder/unit.txt` |
| issue proof (unit a): `back` from example.com, held 1 h, to example.org exits 0 with `ok` and `url=https://example.org/ title=Page`, sends Page.navigateToHistoryEntry, never sleeps (Pacer.sleep raises), keeps example.com's next slot and backoff streak 5 | pass | `r1-coder/proof-unit.txt` |
| issue proof (unit b): `back` into example.com, held 1 h (over the default ABX_MAX_WAIT 540 s), exits 1 with `error: paced: next act on example.com allowed in 3600s (backoff after HTTP 429/503); not waiting`, sends no Page.navigateToHistoryEntry, pacing.json byte-identical | pass | `r1-coder/proof-unit.txt` |
| integration t_abx.py at f16916b8: 177 PASS, 0 FAIL, 5 not exercised (screen lock only), exit 0 | pass | `r1-coder/integration.txt` |
| issue proof (integration, check 177): during the [::1] 429 hold, `abx open` 127.0.0.1/index.html then `abx back` (pacing on, ABX_MAX_WAIT=5) exits 1 with `error: paced: next act on ::1 allowed in 136s (backoff after HTTP 429/503); not waiting`; the 429 server's hits stay ['/first'] | pass | `r1-coder/it/transcript.txt` |
| tests-untouched: git diff 9b1e7a94 -- abx/tests stealth-check/t_abx.py is empty; the tests commit itself adds 82 lines and removes none | pass | `r1-coder/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |
| main-vs-branch regression run (integration check 177 on main) | not-exercised | left to the verifier; the coder ran the branch only. Main's unit behaviour is in red.txt. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore x3)"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 2f0ac6fc, re-run by the verifier: 693 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| tests-untouched: git log -p --first-parent --no-merges 9b1e7a94..HEAD -- abx/tests stealth-check/t_abx.py is empty, no merge commits; the tests commit vs origin/main is 68+0 and 14+0 lines (added only, no DECISIONS.md ruling needed) | pass | `r1-verifier/tests-untouched.txt` |
| issue proof, unit (a) and (b): both new cli.main tests pass at HEAD | pass | `r1-verifier/proof-unit.txt` |
| issue proof, unit red on main: HEAD's test_paced_refusal.py against origin/main's cli.py fails exactly the two new tests for the bug itself ((a) `error: paced: next act on example.com allowed in 3600s`, (b) exit 0 instead of 1); 6 others pass | pass | `r1-verifier/red-on-main-cli.txt` |
| integration t_abx.py on the branch (HEAD 2f0ac6fc): 177 PASS, 0 FAIL, 5 not exercised (screen lock only), exit 0 | pass | `r1-verifier/integration-branch.txt` |
| issue proof, integration check 177 on the branch: `abx back` into the [::1] hold with ABX_MAX_WAIT=5 exits 1 with `error: paced: next act on ::1 allowed in 133s (backoff after HTTP 429/503); not waiting`, server hits ['/first'] | pass | `r1-verifier/integration-branch.txt` |
| main-vs-branch regression run, integration: same t_abx.py (the branch's) on a git archive of origin/main ca5653ea: 175 PASS, 2 FAIL (check 177: back exit 0, navigated into the hold and re-held ::1 for 262s; and the known #209 flake '#164 V1 focusable icon', which passes on the branch). Branch is not worse than main on any check | pass | `r1-verifier/integration-main.txt` |
| main-vs-branch regression run, end to end on local pages (real abx CLI, throwaway headless Chrome on 9343, pacing on, 429 with no-store): A leaving held [::1] -> branch exit 0 in 3.7s, ::1 hold and streak kept, no request to ::1; main refused 'next act on ::1 allowed in 131s' (e2e-main.txt). B back into held y.localhost, ABX_MAX_WAIT=5 -> branch exit 1 naming y.localhost, no server hit, pacing unchanged; main exit 0, server hit /busy 8.6s into the hold, x.localhost held too (e2e-main.txt). C back into held z.localhost, default limit -> branch waits 117.1s 'on z.localhost' with no hit | pass | `r1-verifier/e2e-branch.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore x3) | not-exercised | screen locked: screen-state.txt and screen-state-main-run.txt show com.apple.loginwindow; integration-branch.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |

Findings:
- **V1-check177-cache** (should-fix) Check 177's 'the server sees no second /first' clause cannot fail: the [::1] Busy server's 429 page is cacheable, so on main `abx back` navigated into the hold (exit 0, `url=http://[::1]:8772/first`, `backoff ... waits 262s`) yet the server still saw only ['/first'] — Chrome served it from cache. The check is red on main only through its exit-code clause; the Done-when's 'no second /busy request inside the hold' part is not shown by this check. With `Cache-Control: no-store` (as rate limiters send it) main does re-request the held page (e2e-main.txt B: server hit at 24.2s, 8.6s into the hold). — integration-main.txt: `FAIL 429: back ... — open exit=0 back exit=0 line1='ok' server hits=['/first']`; it-main/transcript.txt:2586-2591; e2e-main.txt section B

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore x3)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on 5ffa5052 plus the one t_abx.py line, the same tree as commit 0412da5c: 693 passed, exit 0 | pass | `rf1-coder/unit.txt` |
| tests changed since the tests commit 9b1e7a94 by added lines only: git log -p --first-parent --no-merges 9b1e7a94..HEAD shows the one added `Cache-Control: no-store` line (numstat 1 0), no merge commits, so no ruling is needed | pass | `rf1-coder/tests-diff.txt` |
| issue proof, integration check 177 at 0412da5c with the 429 page no-store: `abx back` into the [::1] hold with ABX_MAX_WAIT=5 exits 1 with `error: paced: next act on ::1 allowed in 139s (backoff after HTTP 429/503); not waiting`, server hits ['/first'] (run 1); the same in run 2 at 115s | pass | `rf1-coder/integration.txt` |
| fix proof, main-vs-branch: the same t_abx.py (0412da5c) on a git archive of origin/main ca5653ea fails only check 177, now on both clauses: back exit=0 line1='ok' and server hits=['/first', '/first'] (main re-requested /first inside the hold); checks 44 and 45 still pass on main with no-store | pass | `rf1-coder/integration-main.txt` |
| integration t_abx.py at 0412da5c, two runs: every check that requests the Busy server (44, 45, 177) passes in both; the other FAILs are tracked main flakes on checks that run before the Busy server starts and never request it: run 1 #164 RV1 (176 PASS, 1 FAIL; previous command's last keyup inside the 300 ms lead pad, #209's mechanism), run 2 #164 V1 (#209) and #34 wait-popup (#149) (175 PASS, 2 FAIL); 5 focus checks not exercised in each | pass | `rf1-coder/integration-fails.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore x3) | not-exercised | screen locked: rf1-coder/screen-state.txt, screen-state-rerun.txt, screen-state-main-run.txt show com.apple.loginwindow; each integration file lists the 5 focus checks as NOT-EXERCISED. The fix wave touches only the 429 test server. |
