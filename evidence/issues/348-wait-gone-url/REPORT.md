# Report: `abx wait --gone` and `--url` (#348)

## What changed

`abx wait` takes exactly one of three options. `--text TEXT` waits until the page or a listed frame shows TEXT, as before. `--gone TEXT` waits until neither the page nor any listed frame shows TEXT, with the same text read, whitespace matching and frame listing as `--text`. `--url TEXT` waits until the tab's url, as `url=` prints it, contains TEXT; a `history.pushState` change counts. Zero options or two exit 2. A timeout exits 1 and names what is still there, for example `timeout: "Searching…" still on the page after 15 s` or `timeout: "sort=price" not in the url <url> after 15 s`. An unreadable page or listed frame ends no wait. `Tab.location` takes its retry window as an argument, so `--url` polls with no retry. Only the option given lands in the parsed args, so a wait's action-log row has no null `url`.

The change sits in `abx/abx/cli.py`, one argument on `Tab.location` in `abx/abx/page.py`, the new fixture `stealth-check/www/spinner.html`, `t_abx.py` checks 287 to 290, unit tests (`abx/tests/test_wait_gone_url.py`, `abx/tests/test_frames.py`), `skills/browser/SKILL.md`, `DESIGN-abx.md` and `README.md`. No CDP method was added; `abx/tests/test_allowlist.py` and `TELLS.md` are unchanged (`r2-review/cdp-grep.txt`).

## Proof

The last verifier ran `t_abx.py` at 354e7a6f, which has the same abx code and fixture as the final head (`rvf1-verifier/integration.txt`, `rvf1-verifier/url-start.txt`):

- After a click on Search, `wait --gone "Searching…"` began 4.1 to 6.2 s before the page's logged overlay removal and exited 0 35 to 45 ms after it, 3 of 3 fresh loads (check 287).
- After a click on Sort by price, `wait --url "sort=price"` started 2473 to 2562 ms before the page's logged pushState and exited 0 with `url=…&sort=price` 38 to 107 ms after it, 3 of 3 fresh loads (check 288).
- `wait --gone` on text that stays and `wait --url` on a url that never comes exit 1 with the issue's message form; `wait` with no option or two exits 2 (check 289).
- The probe counts no click, key, mouse move or wheel during either wait, 3 of 3 loads (check 290).
- The full unit suite passed (1091) after `git merge origin/main` at e43ee161 (`rebased-tests.txt`; main had not moved past the branch's base, 17418195).
- Run against origin/main's abx, the same script exits 2 on every new option and matches the branch on `wait --text`, so main does better on nothing (`r2-verifier/main-vs-branch.txt`).
- Every removed or changed test line is ruled in `DECISIONS.md`: commit c69d5554 by the r1 verifier and commit 465c6062 by the rvf1 verifier. The other test commits add lines only, and the branch has no merge commit (`r2-review/tests-diff.txt`).

## Unproven or not exercised

- The focus and frontmost checks did not run: the screen was locked (`com.apple.loginwindow`) in every integration run, 23 NOT-EXERCISED lines each (`rvf1-verifier/screen-state.txt`). The diff touches no launch or focus code.
- The check that the next command adopts a tab the page opened during `wait --text` (#34) failed in the last full run and in 1 of 3 solo repeats; the failing repeat ran at load 8.40 (`rvf1-verifier/repeat-34/tally.txt`). The open flake tracker for that check (#149) records the same failure on main and on branches that add no abx code, and `wait --text` sends main's exact CDP calls (`r1-coder/repeat-34/tally.txt`).
- The issue's literal "`wait --url` returns ok within 2.5 s of the click" no longer describes the run: with the 4 s timer the wait ends about 4.3 to 4.4 s after the click. The bound abx is held to, 0 to 0.5 s after the logged push, holds in every run.
- The settings journey's `wait --gone "Saved"` proof (#363) was left for after this merge; it has its own issue (#437).

## Deferred

- Four review nits in `abx/abx/cli.py` go to a follow-up issue (#436): the unreadable-frame timeout message (R2-N1), quoting of raw values in the timeout lines (RV-2), `has` built under `--url` (RV-3) and the SUPPRESS note's placement (RV-4). The loop had not reached its cap, and nits do not need a fix wave.
- The settings journey's `wait --gone "Saved"` proof goes to its own issue (#437).
- The headroom concern for check 288 that the r2 verifier proposed as an issue (a 2 s timer left about 170 ms between the wait's start and the push) was fixed by the 4 s timer in commit 465c6062 and was not filed.

## Decisions made without the user

- Check 288 times `wait --url` from the page's logged pushState (0 to 0.5 s after it) where the tests commit timed it from the click (2.5 s). On the locked screen the page's 2 s timer fired up to 667 ms late, so the old gate also measured the page's timer. Ruled accepted by the r1 verifier in `DECISIONS.md`.
- `spinner.html` pushes `?sort=price` 4 s after the Sort by price click, where the issue asked for 2 s. `click` settles for at least 1.5 s, so the harness starts `wait --url` about 1.83 s after the click, and a 2 s timer left about 170 ms before the push (review finding RV-1). Recorded in `DECISIONS.md`; two test text lines changed with it, ruled accepted by the rvf1 verifier.
- The gatekeeper merged with four nits open and filed them as one follow-up issue (#436).

## Gates

`gates.txt` holds `gate.py` for every verdict. The last verifier (rvf1-verifier) and last reviewer (r2-review) both pass with no blocking finding and no failed check. The two coder verdicts that gate `fail` (r1-coder, rvf1-coder) each name an unruled test change, which the next verifier ruled.

### r1-coder — coder round 1

gate: `{"gate": "fail", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": ["tests-untouched: `git diff 7b87118a -- abx/tests stealth-check/t_abx.py` adds tests and changes 2 lines of check 288 (commit c69d5554), not yet ruled in DECISIONS.md; see finding C1-F1"], "not_exercised": [], "blocking": 1, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite: 1091 passed, on a tree identical to 4a15322e (run before the last two commits, no edits after) | pass | `r1-coder/unit.txt` |
| integration t_abx.py at 4a15322e, lane A ports 9343/8781, screen locked: 286 PASS, 1 FAIL, 23 not exercised (focus and prerender checks, lock-forced). The FAIL is check 63, the #34 popup-during-wait check, a known flake on main (#149): the page never requested ?popup=1; see finding C1-F2 | pass | `r1-coder/integration.txt` |
| issue proof, check 287: after click Search, wait --gone "Searching…" started 2.8 to 6.2 s before the page's logged overlay removal and exited 0 30 to 107 ms after it, 3 of 3 fresh loads | pass | `r1-coder/integration.txt` |
| issue proof, check 288: after click Sort by price, wait --url "sort=price" exited 0 with url=…?tag=spinN&sort=price 29 to 132 ms after the page's logged pushState (2255, 2286 and 2582 ms after its logged click; the page's 2 s timer fired up to 489 ms late on the locked screen), 3 of 3 fresh loads | pass | `r1-coder/integration.txt` |
| issue proof, check 289: wait --gone on text that stays and wait --url on a url that never comes exit 1 with `timeout: "Flights from SFO" still on the page after 2 s` and `timeout: "sort=nothing" not in the url <url> after 2 s`; wait with no option or two exits 2 | pass | `r1-coder/integration.txt` |
| issue proof, check 290: the probe's [inputs, mousemoves, wheels, keys] are unchanged across each wait --gone and each wait --url, 3 of 3 loads | pass | `r1-coder/integration.txt` |
| issue proof, unit tests: parsing (exactly one option, exit 2), the --gone and --url timeout messages, --gone across frames, the action-log row; red before the implementation | pass | `r1-coder/red.txt` |
| issue proof, docs: skills/browser/SKILL.md, DESIGN-abx.md and README.md describe --gone and --url | pass | `r1-coder/code-and-docs-diff.txt` |
| tests-untouched: `git diff 7b87118a -- abx/tests stealth-check/t_abx.py` adds tests and changes 2 lines of check 288 (commit c69d5554), not yet ruled in DECISIONS.md; see finding C1-F1 | fail | `r1-coder/tests-diff.txt` |
| main-vs-branch: main exits 2 on wait --gone and wait --url; wait --text sends main's exact CDP calls (fake Chrome, 3 cases, empty diff) | pass | `r1-coder/main-vs-branch-usage.txt` |

Findings:
- **C1-F1** (blocking) Two lines of check 288 changed after the tests commit: the gate measures wait --url from the page's logged pushState (at most 0.5 s) where it measured 2.5 s from the click. On the locked screen the page's 2 s timer fired 351 to 389 ms late in the ad hoc run and 489 ms late in the full run, where the old gate would have failed spin2 at 2582 ms from the click with abx 93 ms after the push. Blocking until this round's verifier rules in DECISIONS.md (Severity e). — tests-diff.txt; adhoc/run.txt; integration.txt (check 288 detail)

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks during the integration and ad hoc runs"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at d60f8d3e: 1091 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at d60f8d3e, ports 9346/8785, screen locked (load 3.89): 287 PASS, 0 FAIL, 23 not exercised (lock-forced focus/frontmost), exit 0; checks 287-290 (#348) pass | pass | `r1-verifier/integration.txt` |
| focus and frontmost checks during the integration and ad hoc runs | not-exercised | screen locked: screen-state.txt (com.apple.loginwindow) |
| tests-untouched: since tests commit 7b87118a, 2615488a and b0a44bbc only add lines; c69d5554 changes 2 lines of check 288, ruled accepted in DECISIONS.md by this verifier; no merge commit | pass | `r1-verifier/tests-diff.txt` |
| issue proof, wait --gone (verifier's own script, 3 fresh loads of spinner.html): exit 0, began 5.6 to 6.6 s before the page's logged overlay removal, ended 44 to 51 ms after it | pass | `r1-verifier/adhoc-branch/results.json` |
| issue proof, wait --url (3 fresh loads): exit 0 with url=...?tag=vN&sort=price, began 0.93 to 1.03 s before the logged pushState, ended 25 to 122 ms after it. From the click: 2692 to 2721 ms, because the page's 2 s timer fired 2599 to 2667 ms after the click on the locked screen; the INTENT.md proof (at most 0.5 s after the push) holds, see the DECISIONS.md ruling | pass | `r1-verifier/adhoc-branch/results.json` |
| issue proof, timeouts and usage: wait --gone 'Flights from SFO' and --url sort=nothing exit 1 with the issue's message form; no option and two options exit 2 | pass | `r1-verifier/adhoc-branch/results.json` |
| issue proof, no input during either wait: probe [inputs, mousemoves, wheels, keys] unchanged across each wait --gone and wait --url, 3 of 3 loads | pass | `r1-verifier/adhoc-branch/results.json` |
| issue proof, unit tests for parsing, timeout messages and frames: 20 passed; SKILL.md, DESIGN-abx.md and README.md describe --gone and --url | pass | `r1-verifier/unit-348.txt` |
| main-vs-branch: the same script with origin/main 17418195's abx; main exits 2 on every --gone/--url; wait --text on spinner.html (main 47-138 ms, branch 49-92 ms after removal) and on a cross-site frame pass on both; main does better on nothing | pass | `r1-verifier/main-vs-branch.txt` |

Findings:
- **V1-F1** (should-fix) Check 288 records whether wait --url began before the pushState (r["url"][4]) but does not gate on it, while check 287 does gate --gone's start (r["gone"][1] < 0). The wait begins about 1.63 to 1.67 s after the page's click, because click waits 1.5 s for the URL to change; with the page's timer on time the push comes at 2.0 s, a margin of about 0.35 s. A click slowed by that much makes wait --url start after the push and return at once, and check 288 still passes without showing that the wait waited. — adhoc-branch/results.json (wait_url start_ms_after_push -986/-930/-1027, push_ms_after_click 2619/2599/2667); integration.txt check 288 detail

### rf1-coder — coder (fix wave after r1 verify) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (fix wave after r1 verify)", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the tree committed as 95c7038a: 1091 passed | pass | `rf1-coder/unit.txt` |
| integration t_abx.py on the tree committed as 95c7038a, lane ports 9341/8781, screen locked (load 3.31): 287 PASS, 0 FAIL, 23 not exercised (lock-forced), exit 0 | pass | `rf1-coder/integration.txt` |
| focus and frontmost checks in the integration run | not-exercised | screen locked: screen-state.txt (com.apple.loginwindow) |
| tests-untouched: since tests commit 7b87118a this wave adds one line to check 288's gate (95c7038a, 1 insertion, 0 deletions); c69d5554's two changed lines are ruled in DECISIONS.md by the r1 verifier; no merge commit | pass | `rf1-coder/tests-diff.txt` |
| issue proof, check 288 with the new gate: wait --url was spawned 305 to 426 ms before the page's logged pushState (abx's main() 251 to 366 ms before it) and exited 0 with url=...&sort=price 24 to 125 ms after it, 3 of 3 fresh loads | pass | `rf1-coder/url-start.txt` |
| issue proof, checks 287, 289 and 290: wait --gone began 4.3 to 6.5 s before the overlay's logged removal and exited 21 to 122 ms after it; the timeouts exit 1 and the usage errors exit 2; the probe counts no input during either wait, 3 of 3 loads | pass | `rf1-coder/integration.txt` |
| main-vs-branch regression run | not-exercised | this wave changes no abx code, docs or fixture (code-diff.txt shows only the one t_abx.py line); r1-verifier/main-vs-branch.txt covers the abx code at this head |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus, frontmost and prerender checks in the integration run (23 NOT-EXERCISED lines, each 'screen locked') and focus in the ad hoc runs"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 7235e31f: 1091 passed | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at 7235e31f, ports 9344/8775, screen locked (load 3.62 at start): 287 PASS, 0 FAIL, 23 not exercised, exit 0; checks 287-290 (#348) pass, check 288 with the new gate shows 'wait began before the push' True in 3 of 3 loads | pass | `r2-verifier/integration.txt` |
| focus, frontmost and prerender checks in the integration run (23 NOT-EXERCISED lines, each 'screen locked') and focus in the ad hoc runs | not-exercised | screen locked: screen-state.txt, adhoc-branch/screen-state.txt, adhoc-main/screen-state.txt (com.apple.loginwindow) |
| tests-untouched: since tests commit 7b87118a, 2615488a, b0a44bbc and the fix wave 95c7038a add lines only; c69d5554's two changed lines of check 288 are ruled accepted in DECISIONS.md (#348 r1 verifier); no merge commit | pass | `r2-verifier/tests-diff.txt` |
| V1-F1 fixed: the fix wave's whole non-evidence diff is one added gate line in check 288 (fix-wave-diff.txt); t_abx.py's real check_spinner with abx stubbed fails check 288 at HEAD when wait --url starts 300 ms after the push and passes when it starts 1000 ms before | pass | `r2-verifier/v1-f1-repro-at-head.txt` |
| issue proof, wait --gone, 3 fresh loads: exit 0, began 2.6 to 4.7 s before the page's logged overlay removal, ended 48 to 57 ms after it (ad hoc); integration check 287 ended 42 to 324 ms after it | pass | `r2-verifier/main-vs-branch.txt` |
| issue proof, wait --url, 3 fresh loads: exit 0 with url=...&sort=price, began 994 to 1044 ms before the logged pushState, ended 49 to 71 ms after it (ad hoc; push came 2615 to 2691 ms after the click on the locked screen); in the integration run the harness spawned it 395 to 420 ms before the push and it ended 30 to 35 ms after | pass | `r2-verifier/url-start.txt` |
| issue proof, timeouts and usage, and no input during either wait: --gone 'Flights from SFO' and --url sort=nothing exit 1 naming what is still there; no option and two options exit 2; probe [inputs, mousemoves, wheels, keys] unchanged across each wait, 3 of 3 loads | pass | `r2-verifier/main-vs-branch.txt` |
| main-vs-branch: verify_348.py with abx from origin/main 17418195 vs the branch, same ports 9347/8789 and www; main exits 2 on every --gone/--url; wait --text on spinner.html ends inside 500 ms of the removal on both (branch 50-217 ms, main 39-55 ms) and on a cross-site frame passes on both; main does better on nothing | pass | `r2-verifier/main-vs-branch.txt` |
| no CDP method added: test_allowlist.py unchanged against origin/main | pass | `r2-verifier/fix-wave-diff.txt` |

### r1-review — code reviewer (fresh, burn-down loop 5; whole PR #435 diff at HEAD fc25963c vs merge-base origin/main 17418195) round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-348-review", "round": 1, "role": "code reviewer (fresh, burn-down loop 5; whole PR #435 diff at HEAD fc25963c vs merge-base origin/main 17418195)", "failed_checks": [], "not_exercised": ["focus and frontmost checks", "integration run by the reviewer itself"], "blocking": 0, "should_fix": 1, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD fc25963c: 1091 passed | pass | `r1-review/unit.txt` |
| tests-untouched since tests commit 7b87118a: the only removed test lines are check 288's two lines changed by c69d5554, ruled accepted in DECISIONS.md (#348 r1 verifier); every other test commit adds lines; no merge commit | pass | `r1-review/review-greps.txt` |
| no CDP method added: no method token in the abx/abx diff; test_allowlist.py and TELLS.md unchanged against origin/main (wait --url reuses Tab.location's Runtime.evaluate and Page.getNavigationHistory) | pass | `r1-review/review-greps.txt` |
| integration t_abx.py at 7235e31f (code identical to HEAD), raw opened by reviewer: SUMMARY 287 PASS, 0 FAIL, 23 not exercised; checks 287-290 (#348) PASS | pass | `r1-review/../r2-verifier/integration.txt` |
| issue proof and main-vs-branch, raw opened by reviewer: --gone ends 48-57 ms after the logged removal, --url 49-71 ms after the logged pushState, timeouts exit 1 naming what is there, zero/two options exit 2, probe unchanged; main exits 2 on every new option and matches the branch on wait --text | pass | `r1-review/../r2-verifier/main-vs-branch.txt` |
| focus and frontmost checks | not-exercised | screen locked during the verifier's runs: ../r2-verifier/screen-state.txt (com.apple.loginwindow) |
| integration run by the reviewer itself | not-exercised | reviewer role reads the diff; the r2 verifier ran t_abx.py on the same code (7235e31f vs HEAD differ in evidence only) |

Findings:
- **RV-1** (should-fix) Check 288 now also requires `wait --url` to start before the page's pushState (r["url"][4]). The page pushes 2000 ms after its logged click, and the harness spawns the wait 1825-1836 ms after that click (the click's settle(nav_s=1.5) plus process exit). With the page's timer on time that leaves about 170 ms; a slower click or a loaded machine starts the wait after the push and check 288 fails while abx is correct. On the locked screen the timer fired 2224-2252 ms after the click, which hid this. No failing run seen yet. — ../r2-verifier/url-start.txt (spawn_after_click 1825-1836, push_after_click 2224-2252); review-greps.txt (spinner.html:40 `}, 2000);`, cli.py settle(nav_s=1.5), t_abx.py:2476)

### rvf1-coder — coder (review fix wave 1, finding RV-1) round 3

gate: `{"gate": "fail", "stage": "06-code", "round": 3, "role": "coder (review fix wave 1, finding RV-1)", "failed_checks": ["tests-untouched: this wave changes stealth-check/t_abx.py (3 lines in, 4 out: check 288's ALL_CHECKS text and check_spinner's docstring), not yet ruled in DECISIONS.md; no merge commit on the branch; see finding RVF1-F1"], "not_exercised": ["focus and frontmost checks in the integration run", "main-vs-branch regression run"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the tree committed as 465c6062: 1091 passed | pass | `rvf1-coder/unit.txt` |
| integration t_abx.py on the tree committed as 465c6062 (DECISIONS.md aside), lane ports 9341/8781, screen locked, load 3.95: 286 PASS, 1 FAIL, 23 not exercised (lock-forced), exit 1. The one FAIL is the #34 popup-during-wait check (line 225), which this wave's diff does not reach; it passed 3 of 3 repeats (next check), so under the flake rule it is a flake and not a finding | pass | `rvf1-coder/integration.txt` |
| #34 popup-during-wait check (check_wait_popup) alone, 3 repeats with the same ports via r1-coder/repeat-34/one_check.py, screen locked, load 2.92 / 3.08 / 5.13: 3 PASS, 0 FAIL | pass | `rvf1-coder/repeat-34/tally.txt` |
| focus and frontmost checks in the integration run | not-exercised | screen locked: screen-state.txt (com.apple.loginwindow) |
| issue proof, check 288 with the 4 s timer: wait --url was spawned 1824 to 1837 ms after the page's logged click and 2545 to 2573 ms before its logged pushState, and exited 0 with url=...&sort=price 35 to 42 ms after the push, 3 of 3 fresh loads | pass | `rvf1-coder/url-start.txt` |
| issue proof, checks 287, 289 and 290: wait --gone began 4.4 to 5.6 s before the overlay's logged removal and exited 30 to 48 ms after it; the timeouts exit 1 and the usage errors exit 2; the probe counts no input during either wait, 3 of 3 loads | pass | `rvf1-coder/integration.txt` |
| tests-untouched: this wave changes stealth-check/t_abx.py (3 lines in, 4 out: check 288's ALL_CHECKS text and check_spinner's docstring), not yet ruled in DECISIONS.md; no merge commit on the branch; see finding RVF1-F1 | fail | `rvf1-coder/tests-diff.txt` |
| main-vs-branch regression run | not-exercised | this wave changes no abx code (code-diff.txt: spinner.html's timer and DECISIONS.md only); ../r2-verifier/main-vs-branch.txt covers the abx code at this head |

Findings:
- **RVF1-F1** (blocking) Two test lines change after the tests commit. Check 288's text drops '(2.5 s after its logged click when the page's 2 s timer fires on time)' and says the wait starts before the page's logged pushState, which its gate has required since 95c7038a; check_spinner's docstring says the push comes 4 s after the click. The check's code is unchanged. Blocking until this round's verifier rules in DECISIONS.md (Severity e). — tests-diff.txt

### rvf1-verifier — verifier (re-check after review fix wave 1, finding RV-1) round 3

gate: `{"gate": "pass", "stage": "06-verify", "round": 3, "role": "verifier (re-check after review fix wave 1, finding RV-1)", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run (23 NOT-EXERCISED lines)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| RV-1 fixed: spinner.html's Sort by price timer is 4000 ms (fix-wave-diff.txt). In the integration run at 354e7a6f the harness spawned wait --url 1816 to 1839 ms after the page's logged click and 2473 to 2562 ms before its logged pushState (the timer fired 312 to 378 ms late on the locked screen); with the timer on time the margin is about 2161 ms (4000 - 1839), against about 170 ms with the 2 s timer. The spawn time is bounded by click's settle(nav_s=1.5) floor (cli.py, page.py:780), not by the timer | pass | `rvf1-verifier/url-start.txt` |
| full unit suite at 354e7a6f: 1091 passed | pass | `rvf1-verifier/unit.txt` |
| integration t_abx.py at 354e7a6f, ports 9346/8792, screen locked, load 2.23 at start: 286 PASS, 1 FAIL, 23 not exercised, exit 1. The one FAIL is the #34 popup-during-wait check (line 225, open tracker #149), which neither this wave's diff nor the branch's --text path reaches; see nit RVF1V-N1 | pass | `rvf1-verifier/integration.txt` |
| focus and frontmost checks in the integration run (23 NOT-EXERCISED lines) | not-exercised | screen locked: screen-state.txt (com.apple.loginwindow) |
| issue proof, check 288: wait --url started before the logged pushState and exited 0 with url=...&sort=price 38 to 107 ms after it, 3 of 3 fresh loads | pass | `rvf1-verifier/url-start.txt` |
| issue proof, checks 287, 289, 290: wait --gone began 4.1 to 6.2 s before the overlay's logged removal and exited 35 to 45 ms after it; timeouts exit 1 naming what is there, zero or two options exit 2; the probe counts no input during either wait, 3 of 3 loads | pass | `rvf1-verifier/integration.txt` |
| tests-untouched: since the tests commits, c69d5554 (ruled by r1 verifier) and 465c6062 change test lines, 95c7038a adds one; 465c6062's two changed lines (check 288 text, check_spinner docstring) are ruled accepted in DECISIONS.md by this verifier; no merge commit on the branch | pass | `rvf1-verifier/tests-diff.txt` |
| main-vs-branch regression run | not-exercised | no abx code, skill or design doc changed since the r2 verifier's main-vs-branch run at 7235e31f (abx-code-since-r2.txt); this wave changes only the fixture timer, two test text lines and DECISIONS.md |

### r2-review — code reviewer (fresh, burn-down loop 5; whole PR #435 diff at HEAD fcc2d98f vs merge-base origin/main 17418195) round 2

gate: `{"gate": "pass", "stage": "issue-348-review", "round": 2, "role": "code reviewer (fresh, burn-down loop 5; whole PR #435 diff at HEAD fcc2d98f vs merge-base origin/main 17418195)", "failed_checks": [], "not_exercised": ["focus and frontmost checks", "integration run by this reviewer"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD fcc2d98f: 1091 passed | pass | `r2-review/unit.txt` |
| tests-untouched since tests commit 7b87118a: removed/changed test lines only in c69d5554 and 465c6062 (check 288's ALL_CHECKS text and gate, check_spinner's docstring), each ruled accepted in DECISIONS.md (r1 verifier, rvf1 verifier); 95c7038a, b0a44bbc, 2615488a add lines only; no merge commit | pass | `r2-review/tests-diff.txt` |
| no CDP method added: no method token in added abx/abx lines; test_allowlist.py and TELLS.md unchanged against origin/main | pass | `r2-review/cdp-grep.txt` |
| integration t_abx.py at 354e7a6f (same code and fixture as HEAD), raw opened: 286 PASS, 1 FAIL, 23 not exercised; checks 287-290 (#348) PASS. The FAIL is the #34 popup-during-wait check, flaky on main and other branches (#149 open, #340 reports from #355), wait --text CDP traffic identical to main (r1-coder/repeat-34/tally.txt) | pass | `r2-review/../rvf1-verifier/integration.txt` |
| issue proof, raw opened: wait --gone ends 35-45 ms after the logged removal and began 4.1-6.2 s before it; wait --url began 2473-2562 ms before the logged pushState and ended 38-107 ms after it with url=...&sort=price; timeouts exit 1 naming what is there; zero/two options exit 2; probe counts unchanged across both waits; 3 of 3 loads | pass | `r2-review/../rvf1-verifier/url-start.txt` |
| main-vs-branch regression run (r2 verifier at 7235e31f; since then only spinner.html's timer and two t_abx.py text lines changed, no abx code): main exits 2 on every new option and matches the branch on wait --text | pass | `r2-review/../r2-verifier/main-vs-branch.txt` |
| focus and frontmost checks | not-exercised | screen locked in every integration run: ../rvf1-verifier/screen-state.txt (com.apple.loginwindow) |
| integration run by this reviewer | not-exercised | reviewer reads the diff; abx code and fixture at HEAD equal 354e7a6f, where the rvf1 verifier ran t_abx.py (since-r2-verifier.txt, git diff --stat 354e7a6f HEAD is DECISIONS.md only) |
