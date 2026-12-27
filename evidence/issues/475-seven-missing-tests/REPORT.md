# Seven missing tests from the follow-up pass (#475)

The follow-up pass of 2026-12-25 found seven behaviours that a change could break with every test still green. This
PR adds one test or integration check for each. It adds lines only and changes no abx code
(`r1-coder/code-diff.txt`, `r1-coder/tests-diff.txt`).

## What changed

| Behaviour | Test or check | From |
|---|---|---|
| A CDP call that fails while abx names a cover keeps main's `covered by div` | `test_cover.py::test_tab_cover_keeps_mains_message_when_the_cover_cannot_be_read` | #151 |
| An `abx open` from a loaded page sends the typed-URL headers | `t_abx.py` `nav_headers_checks`: the `open` of `index.html?tag=stale` from `page2.html` | #153 |
| A frame captcha that clears and returns in the same frame document counts again | `test_challenge_count.py::test_a_frame_challenge_that_clears_and_returns_in_the_same_frame_document_counts_again` | #214 |
| With `ABX_MAX_WAIT` unset, an act sleeps at most 9 min for pacing | `test_paced_refusal.py::test_with_abx_max_wait_unset_an_act_sleeps_at_most_9_minutes` | #256 |
| `click` and `press` hand off a "Leave site?" as `back` and `open` do | `test_leave_site.py::test_a_click_or_a_key_that_leaves_hands_off_as_back_and_open_do` | #316 |
| `type --settle` sends no mousemove, wheel or scroll after the last key | `t_abx.py` `check_type_settle`: the probe's counts in the load's last line before the last key and its last line by the end of `type` (+300 ms) | #372 |
| An act from a site's 503 page keeps that site's backoff streak | `test_status.py::test_an_act_from_its_503_page_keeps_the_streak` | #382 |

## Proof

Each new unit test passes on main's code and fails under the mutant its issue section names. Under each mutant the
file's other tests still pass, which was the gap (`r1-coder/red.txt`, from `r1-coder/mutants.py`):

```
## #151 name_cover fallback  (abx/abx/page.py)
      E           abx.cdp.CDPError: Accessibility.getFullAXTree failed
## #214 M3 looked[:1]  (abx/abx/cli.py)
      E       AssertionError: assert 2.0 == 4.0
## #256 MAX_WAIT_S=3000.0  (abx/abx/pace.py)
      E       AssertionError: ["error: KeyError: 'executionContextId'"]
## #316 hand-off only for back and open  (abx/abx/cli.py)
      E       AssertionError: ['ok', 'dialog: beforeunload "" -> dismissed', 'url=http://shop.test/booking title=Booking']
## #382 start_status (0, 429)  (abx/abx/pace.py)
      E       AssertionError: assert {} == {'twitter.test': 1}
abx/abx after the run: clean
RESULT: all mutants caught
```

`MAX_WAIT_S` 0 and 3 fail the same test with `AssertionError: []`: the 535 s hold is refused, so nothing sleeps.

The two `t_abx.py` checks ran offline. `r1-coder/replay.py` loads the branch's `t_abx.py` and replays
`nav_headers_checks` and `check_type_settle` on the logs and transcript of main's last full integration run
(`evidence/issues/456-only-sigterm-ports/rvf1-verifier/integration/`, commit d7b763b7). That commit has main's abx
code, harness, probe pages and probe server (`r1-coder/code-diff.txt`). Each new check passes on the recorded logs. On
a copy with the broken behaviour written in, it alone fails (`r1-coder/replay.txt`):

```
FAIL nav headers: an `open` from a loaded page (index.html?tag=stale, opened on page2.html) sends the typed-URL pro
     detail: open={'Sec-Fetch-Site': 'same-origin', ..., 'Referer': 'http://127.0.0.1:8771/page2.html?tag=p2'} want={'Sec-Fetch-Site': 'none', ..., 'Referer': None}
FAIL type --settle: in those runs the probe's mousemove, wheel and scroll counts on the page match in its first lin
     ... 'moved': [[19, 0, 0], [24, 1, 0]] ...
RESULT: each new check passes on the recorded run and alone fails on its broken copy
```

On the recorded logs the three settle runs read `[[25, 0, 0], [25, 0, 0]]`, `[[19, 0, 0], [19, 0, 0]]` and
`[[23, 0, 0], [23, 0, 0]]`. The full unit suite gives `1227 passed` (`r1-coder/unit.txt`).
The quoted `type --settle` FAIL line carries the check's name before the fix wave ("first lin…"). The fixed check's
name is quoted under "Verifier round 2".

## Tradeoffs

- The 503 streak row and the click and press cases are new test functions that call the existing parametrized
  tests with the new inputs. Adding them to the existing parametrize lists would change each list's `ids=` line, and a
  changed test line needs a verifier ruling.
- The two new `t_abx.py` checks pass their names as text, the form the open check-name PR (#480) gives every call.
  An `ALL_CHECKS[312]` index would need renumbering or rewriting after whichever of the two merges second.

## Unproven or not exercised

- The live integration run with the two new checks did not run in any round: lane A owns the `t_abx.py` ports, and
  every round ran unit tests only. `r1-coder/replay.txt`, `r1-verifier/replay-v.txt` and
  `r2-verifier/replay-r2-summary.txt` run the checks' code on recorded logs. The follow-up issue (#485) asks for one
  live run on main.

## Verifier round 1

The verifier re-ran the suites and both proofs on its own. The unit suite gives `1227 passed` on the branch and
`1221 passed` on main; main's abx code with the branch's test files gives `1227 passed`
(`r1-verifier/unit-branch.txt`, `r1-verifier/unit-main.txt`, `r1-verifier/new-tests-on-main.txt`). Each new unit test
fails under the coder's mutants and under eight more (`r1-verifier/mutants-v.txt`):

```
## verifier: MAX_WAIT_S = 530.0  (abx/abx/pace.py)
  OK: caught (expected caught)
## verifier: no Leave-site hand-off for press  (abx/abx/cli.py)
  OK: caught (expected caught)
RESULT: every mutant behaved as expected
```

The two `t_abx.py` checks pass with `t_abx.py`'s own `check` on six recorded integration runs, and each fails alone on
broken copies of one of them (`r1-verifier/replay-v.txt`; full file in the raw evidence folder).

Should-fix V475-1: the settle check's baseline is the probe's first line after the last key, which came 202-219 ms after
it in 10 of the 18 recorded settle runs. Moves in that span reach the baseline, and the check passes:

```
settle1: lines in window 1; first 219 ms after the last key; type ended 1778 ms after it; counts last line before the last key [19, 0, 0], first after [19, 0, 0], last [19, 0, 0]
settle2: lines in window 1; first 5 ms after the last key; type ended 1848 ms after it; counts last line before the last key [23, 0, 0], first after [26, 0, 0], last [26, 0, 0]
=> three-mousemoves-before-the-first-line-after-the-last-key: new check PASS (want PASS); other nav/settle checks ['INFO', 'PASS']: OK
```

In all 18 runs the last line before the last key holds the same counts as the first line after it, so a baseline
taken from it passes on every recorded run and catches the three moves above (`[23, 0, 0]` against `[26, 0, 0]`).

## Coder fix round 1

The settle check now takes its starting counts from the probe's last line before the last key (commit efa4b8fe,
finding V475-1). With the harness before the fix (8ade3407), three mousemoves written into the first line after the
last key pass the check, both where that line came 219 ms after the key and where it came 5 ms after it
(`rf1-coder/repro-head.txt`):

```
  moved per run: ['[[25, 0, 0], [25, 0, 0]]', '[[22, 0, 0], [22, 0, 0]]', '[[23, 0, 0], [23, 0, 0]]']
  => settle1-three-mousemoves-before-the-first-line-after-the-last-key-219ms: new check PASS (want FAIL); other nav/settle checks ['INFO', 'PASS']: UNEXPECTED
  moved per run: ['[[25, 0, 0], [25, 0, 0]]', '[[19, 0, 0], [19, 0, 0]]', '[[26, 0, 0], [26, 0, 0]]']
  => settle2-three-mousemoves-before-the-first-line-after-the-last-key-5ms: new check PASS (want FAIL); other nav/settle checks ['INFO', 'PASS']: UNEXPECTED
```

With the fix, both fail. The 18 settle runs of the six recorded integration runs still pass with equal pairs, and the
other broken copies still fail (`rf1-coder/repro-fixed.txt`):

```
  moved per run: ['[[25, 0, 0], [25, 0, 0]]', '[[19, 0, 0], [22, 0, 0]]', '[[23, 0, 0], [23, 0, 0]]']
  => settle1-three-mousemoves-before-the-first-line-after-the-last-key-219ms: new check FAIL (want FAIL); other nav/settle checks ['INFO', 'PASS']: OK
  moved per run: ['[[25, 0, 0], [25, 0, 0]]', '[[19, 0, 0], [19, 0, 0]]', '[[23, 0, 0], [26, 0, 0]]']
  => settle2-three-mousemoves-before-the-first-line-after-the-last-key-5ms: new check FAIL (want FAIL); other nav/settle checks ['INFO', 'PASS']: OK
RESULT: as expected
```

The check's name now says "last line before the last key" and "by the end of `type` (+300 ms)", which also
covers nit V475-2. The full unit suite gives `1227 passed` (`rf1-coder/unit.txt`). The fix changes 8 lines of `t_abx.py`
that the tests commit added and adds 1 (`rf1-coder/tests-diff.txt`). `DECISIONS.md` records them for the next
verifier's ruling.

## Verifier round 2

The verifier re-checked the two findings and ran the regression. The fixed settle check fails on three mousemoves
added from the first line after the last key in all 39 settle runs of 13 recorded integration runs, and the check
before the fix (8ade3407) passes all 39. Main's 8 nav and settle checks get the same status from the branch's harness
in all 13 runs (`r2-verifier/replay-r2-summary.txt`):

```
  regression main vs head: 8 shared checks, differing none; head-only ['PASS']: OK
  blind settle1 (+3 mousemoves from the first line after the last key, 221 ms after it): {'prefix': 'PASS', 'head': 'FAIL'} want head FAIL: OK
replayed 13 of 13 runs
RESULT: as expected
```

The check's name at its `check()` call matches the only `ALL_CHECKS` entry for the settle check
(`r2-verifier/check-name.txt`):

```
call name: type --settle: in those runs the probe's mousemove, wheel and scroll counts on the page match in its last line before the last key and its last line by the end of `type` (+300 ms) (#372)
in ALL_CHECKS: True index 313 of 314
```

The coder's and verifier's mutants, rerun at the fix wave's head, end with `RESULT: every mutant behaved as expected`
(`r2-verifier/mutants-head.txt`). The unit suite gives `1227 passed` on the branch and `1221 passed` on main
(`r2-verifier/unit-branch.txt`, `r2-verifier/unit-main.txt`). The verifier ruled the fix wave's 9 added and 8 removed
`t_abx.py` lines accepted in `DECISIONS.md` ("Ruling: the #475 fix wave's changed lines in stealth-check/t_abx.py").

## Code review

The reviewer read the final diff, at commit 8abb213f; later commits add evidence files only. Against main the branch adds 113
test lines and removes none, and it changes no file under `abx/abx`, `skills`, `stealth-check/www` or `TELLS.md`
(`r1-review/tests-diff.txt`):

```
$ git diff origin/main...HEAD -- abx/tests stealth-check/t_abx.py | grep -c "^-[^-]"   (removed test lines vs main)
0
```

The review found no blocking or should-fix item and two nits (listed under "Nits").

## Gatekeeper

- Every verdict passes `gate.py`: the coder rounds, the second verifier round and the review give `pass`, and the
  first verifier round gives `pass-with-fixes` for the should-fix finding the fix wave closed (`gates.txt`).
- Main (8cd9cdc3) had not moved since the branch was cut, so `git merge origin/main` printed `Already up to date`.
  The full unit suite on the branch gives `1227 passed in 56.83s` (`rebased-tests.txt`).
- The only test lines changed after the tests commit are the fix wave's `t_abx.py` lines (efa4b8fe), and
  `DECISIONS.md` rules them accepted. The branch has no merge commit.
- Spot checks: `r2-verifier/replay-r2-summary.txt` (full file in the raw evidence folder) shows `differing none` for
  all 13 runs and ends `RESULT: as expected`, as the second verifier round's verdict says. `r1-review/live-window.txt`
  shows the read times of 154-184 ms after `type` returned that the review's nit cites.

## Deferred

- The live `t_abx.py` run with the two new checks is not exercised. The follow-up issue (#485) asks for one live run
  on main, and `DECISIONS.md` records the deferral.

## Decisions made without you

- The settle check takes its starting counts from the probe's last line before the last key (commit efa4b8fe). The
  second verifier round ruled the changed test lines accepted in `DECISIONS.md`.
- The PR merges with the live integration run not exercised. `DECISIONS.md` records the deferral to the follow-up
  issue (#485).

## Nits

- The settle check reads probe lines up to 300 ms after `type` returned, and its name says so. A live run reads the
  probe log 154-184 ms after `type` returned, so lines posted later never reach the live check (finding RV475-1,
  `r1-review/live-window.txt`).
- REPORT.md stopped at the fix wave and lacked the second verifier round (finding RV475-2). This report adds that
  round and notes that the quoted settle FAIL line under "Proof" carries the pre-fix name.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-475-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py with the two new checks live"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red run: each new unit test passes on main's abx code and fails under the mutant its issue section names, while the file's other tests pass under it: except ZeroDivisionError in name_cover (CDPError escapes cover), looked[:1] in check_challenge (multiplier 2.0, want 4.0), MAX_WAIT_S 0, 3 and 3000 (no sleep; a 545 s hold slept), a beforeunload hand-off only for back and open (click and press exit 0 `ok`), start_status (0, 429) (streak {}, want {'twitter.test': 1}); abx/abx clean after the run | pass | `r1-coder/red.txt` |
| unit suite green with the new tests at the tests commit c2cbe625 (1227 passed) | pass | `r1-coder/unit.txt` |
| tests-untouched: empty diff under abx/tests and stealth-check/t_abx.py after the tests commit c2cbe625; the tests commit itself adds 112 lines and removes 0 against main 8cd9cdc3 | pass | `r1-coder/tests-diff.txt` |
| issue proof for the two t_abx.py checks: replayed offline on main's last recorded integration run (456 rvf1-verifier, commit d7b763b7, same abx code, harness, pages and server as main), each new check passes, and on a copy with the broken behaviour written in (the stale open sending Sec-Fetch-Site same-origin and a Referer; 5 mousemoves and 1 wheel during settle1's settle) it alone fails while checks 99, 100, 101, 217 and 218 still pass | pass | `r1-coder/replay.txt` |
| main-vs-branch: the branch changes no file under abx/abx, skills, stealth-check/www or stealth-check/server.py, so abx behaves as on main | pass | `r1-coder/code-diff.txt` |
| integration stealth-check/t_abx.py with the two new checks live | not-exercised | Not run: the brief reserves t_abx.py for lane A's ports (unit tests only). replay.txt runs both new checks' code on the recorded logs of main's last full run instead; no browser was launched, so no screen-state.txt or loadavg.txt. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-475-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py with the two new checks live"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch HEAD 8f01ec29, uv run pytest -q -n 12: 1227 passed | pass | `r1-verifier/unit-branch.txt` |
| main-vs-branch regression run: main 8cd9cdc3's suite gives 1221 passed (unit-main.txt); main's abx code with the branch's five test files gives 1227 passed, and the six new test cases pass on main's code as on the branch (the branch changes no abx code, so abx behaves the same on both) | pass | `r1-verifier/new-tests-on-main.txt` |
| no abx code, dependency, skill, probe page, probe server, DESIGN/TELLS/DECISIONS or allowlist change, and no CDP method string in the abx diff: no new automation tell possible from this branch | pass | `r1-verifier/code-diff.txt` |
| tests-untouched: the tests commit c2cbe625 adds 112 lines and removes 0 under abx/tests and stealth-check/t_abx.py; no test change after it and no merge commit on the branch, so no DECISIONS.md ruling is needed | pass | `r1-verifier/tests-diff.txt` |
| issue proof, unit tests: on a throwaway copy of the branch with no bytecode cache, each of the five new unit tests passes unmutated and fails under the coder's mutants (ZeroDivisionError in name_cover, looked[:1], MAX_WAIT_S 0/3/3000, hand-off only for back and open, start_status (0, 429)) and under the verifier's own (name_cover re-raises, forgetting loop never forgets, MAX_WAIT_S 530/550/600, no hand-off for click alone, no hand-off for press alone, start_status (0,)); MAX_WAIT_S 541 and looked[-1:] are not caught, as expected | pass | `r1-verifier/mutants-v.txt` |
| issue proof, the two t_abx.py checks: run with t_abx.py's own check() on the recorded logs of six integration runs (149 r1/rvf1, 374 r1 main, 456 r1/r2/rvf1): both PASS in all six, the stale open follows a click that left the tab on page2.html in all six; on broken copies of 456 rvf1 the nav check alone FAILs with a Referer added (Sec-Fetch-Site still none) and the settle check alone FAILs with a scroll posted 600 ms after the last key and with a mousemove posted 250 ms after type returned; the two check names map one to one onto ALL_CHECKS[312] and [313] (check-names.txt) | pass | `r1-verifier/replay-v.txt` |
| integration stealth-check/t_abx.py with the two new checks live | not-exercised | Not run: the kickoff reserves t_abx.py for lane A's ports (unit tests only). replay-v.txt runs both checks' code on six recorded runs instead; no Chrome was launched, so no screen-state.txt or loadavg.txt. |

Findings:
- **V475-1** (should-fix) The settle check (#372) takes its baseline from the probe's first line at or after the last key. In 10 of the 18 recorded settle runs that line came 202-219 ms after the last key, so a mousemove, wheel or scroll sent in the first ~200 ms of the settle folds into the baseline and the check passes. replay-v.txt's variant `three-mousemoves-before-the-first-line-after-the-last-key` adds 3 mousemoves there and the check reads [[26,0,0],[26,0,0]] and PASSes. In all 18 recorded runs the probe's last line before the last key has the same counts as the first line after it (e.g. 456 rvf1 settle1: [19,0,0] and [19,0,0]), so that line is a baseline that passes on every recorded run and catches the variant ([23,0,0] vs [26,0,0]). — replay-v.txt (per-run `settleN: lines in window …; first … ms after the last key; … counts last line before the last key …` lines, and the `=> three-mousemoves-before-the-first-line-after-the-last-key` block)

Nits:
- **V475-2** The check name says the counts match in the probe's last line `before \`type\` returned`, but moved() reads lines up to 300 ms after type returned (`r.t1 * 1000 + 300`), as its own docstring says. In replay-v.txt the `one-mousemove-posted-250ms-after-type-returned` variant fails the check, so the name understates what it covers. — replay-v.txt (`=> one-mousemove-posted-250ms-after-type-returned: new check FAIL`)

### rf1-coder — coder (fix wave after verify r1; folder rf1-coder) round 1

gate: `{"gate": "pass", "stage": "issue-475-coder-fix", "round": 1, "role": "coder (fix wave after verify r1; folder rf1-coder)", "failed_checks": [], "not_exercised": ["tests-untouched diff: after the tests commit c2cbe625, commit efa4b8fe adds 9 lines to stealth-check/t_abx.py and removes 8, all inside the settle check the tests commit added (one ALL_CHECKS entry, moved()'s docstring first line and body, the name at its check() call); no abx/tests change and no merge commit; against main 8cd9cdc3 the branch still adds test lines only. The changed lines await the next verifier's ruling in DECISIONS.md", "integration stealth-check/t_abx.py full run with the fixed check live"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite with the fix (t_abx.py sha256 e8b9b7830b055575, the file at efa4b8fe), uv run pytest -q -n 12: 1227 passed | pass | `rf1-coder/unit.txt` |
| issue proof for the two t_abx.py checks, rerun with the fixed harness (efa4b8fe): both new checks PASS with t_abx.py's own check() on the recorded logs of six integration runs (149 r1/rvf1, 374 r1 main, 456 r1/r2/rvf1; 18 settle runs, each `moved` pair equal), and on broken copies of 456 rvf1 the new check alone FAILs: a Referer on the stale open (nav check), a scroll posted 600 ms after the last key, a mousemove posted 250 ms after type returned, and 3 mousemoves written into settle1's first line after the last key (219 ms after it, [[19, 0, 0], [22, 0, 0]]) and settle2's (5 ms after it, [[23, 0, 0], [26, 0, 0]]); RESULT: as expected, exit 0 | pass | `rf1-coder/repro-fixed.txt` |
| main-vs-branch: the branch changes no file under abx/abx, skills, stealth-check/www or stealth-check/server.py, only test files and t_abx.py, so abx behaves as on main | pass | `rf1-coder/code-diff.txt` |
| tests-untouched diff: after the tests commit c2cbe625, commit efa4b8fe adds 9 lines to stealth-check/t_abx.py and removes 8, all inside the settle check the tests commit added (one ALL_CHECKS entry, moved()'s docstring first line and body, the name at its check() call); no abx/tests change and no merge commit; against main 8cd9cdc3 the branch still adds test lines only. The changed lines await the next verifier's ruling in DECISIONS.md | not-exercised | The ruling belongs to the next verifier, never the coder (SKILL.md test-change rule); the diff is tests-diff.txt and the coder's DECISIONS.md entry describes it. |
| integration stealth-check/t_abx.py full run with the fixed check live | not-exercised | Not run: the fix-wave brief says no full t_abx.py run here (lane A owns its ports); the verifier after this wave runs it. No Chrome or server was started, so no screen-state.txt or loadavg.txt. |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-475-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py with the two new checks live"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch HEAD 0505b613, uv run pytest -q -n 12: 1227 passed, exit 0 | pass | `r2-verifier/unit-branch.txt` |
| main-vs-branch regression, unit: main 8cd9cdc3 (git archive into a scratch folder) gives 1221 passed, exit 0; the branch adds six test cases and changes no abx code | pass | `r2-verifier/unit-main.txt` |
| main-vs-branch regression, harness: nav_headers_checks() and check_type_settle() replayed with main's t_abx.py and the branch's on the recorded logs of 13 integration runs: the 8 checks main records get the same status from the branch in all 13 (`differing none`), and the branch's two new checks PASS in all 13 | pass | `r2-verifier/replay-r2-summary.txt` |
| V475-1 re-check (issue proof for #372): in all 39 settle runs of the 13 recorded runs the fixed check's starting line (last line before the last key, posted 18-1082 ms before it and 894-1883 ms after type's click) holds the same mousemove, wheel and scroll counts as the first and last lines after the last key; 3 mousemoves added from the first line after the last key (4-222 ms after it) FAIL the check at HEAD in all 39 variants and PASS it with the pre-fix harness 8ade3407 in all 39 | pass | `r2-verifier/replay-r2-summary.txt` |
| V475-2 re-check: the #372 name at its check() call is ALL_CHECKS[313], the only #372 entry, and now says `by the end of `type` (+300 ms)` | pass | `r2-verifier/check-name.txt` |
| issue proof, the two t_abx.py checks, coder's replay rerun by the verifier at HEAD on 6 recorded runs: both PASS on every run; broken copies FAIL the new check alone (Referer on the stale open; a scroll 600 ms after the last key; a mousemove 250 ms after type returned; 3 mousemoves in settle1's and settle2's first line after the last key); RESULT: as expected, exit 0 | pass | `r2-verifier/replay-rf1-rerun.txt` |
| issue proof, the five unit tests at HEAD 0505b613 on a git-archive copy with bytecode off: each passes unmutated and fails under every coder and verifier mutant; MAX_WAIT_S 541 is not caught, as expected; RESULT: every mutant behaved as expected, exit 0 | pass | `r2-verifier/mutants-head.txt` |
| tests-untouched: after the tests commit c2cbe625, efa4b8fe adds 9 and removes 8 lines in stealth-check/t_abx.py, all in the #372 check; no abx/tests change, no merge commit, 0 test lines removed against main; ruled accepted in DECISIONS.md (`Ruling: the #475 fix wave's changed lines`) | pass | `r2-verifier/tests-diff.txt` |
| integration stealth-check/t_abx.py with the two new checks live | not-exercised | Not run: the kickoff reserves t_abx.py for lane A's ports (unit tests only). replay-r2-summary.txt and replay-rf1-rerun.txt run both checks' code on recorded runs instead; no Chrome or server was started, so no screen-state.txt or loadavg.txt. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-475-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py with the two new checks live"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 8abb213f, cd abx && uv run pytest -q -n 12: 1227 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched: against origin/main 8cd9cdc3 (an ancestor of HEAD) the branch adds 113 test lines and removes 0; after the tests commit c2cbe625 only efa4b8fe changes test lines (t_abx.py, +9 -8, all in the #372 check the tests commit added), ruled accepted in DECISIONS.md by the r2 verifier; no merge commit | pass | `r1-review/tests-diff.txt` |
| issue proof, unit tests: the r2 verifier's full mutant run (raw file opened) shows each of the five new unit tests passing unmutated and failing under every mutant the issue names (ZeroDivisionError in name_cover, looked[:1], MAX_WAIT_S 0/3/3000, hand-off only for back and open, start_status (0, 429)); RESULT: every mutant behaved as expected | pass | `r1-review//Users/dphang/dev/agent-browser-evidence/issues/475-seven-missing-tests/r2-verifier/mutants-head.txt` |
| no abx code, skill, probe page or allowlist change, so no CDP method and no new automation tell: git diff origin/main...HEAD touches only abx/tests, stealth-check/t_abx.py and DECISIONS.md outside evidence/ | pass | `r1-review/tests-diff.txt` |
| integration stealth-check/t_abx.py with the two new checks live | not-exercised | Not run: the kickoff reserves t_abx.py for lane A's ports (unit tests only). live-window.txt reads the recorded logs of 13 runs instead; no Chrome or server was started. |

Nits:
- **RV475-1** moved() takes the after-line from lines posted up to 300 ms after `type` returned, and the check's name says so, but a live run reads the probe log right after the `snapshot` that follows `type`, which ends 0.12 s later: 154-184 ms after `type` returned in all 39 recorded settle runs. Lines posted between that read and t1+300 ms never reach the live check; the r1 and r2 replays read the whole log, so they credit the check with that span. Input abx sends ends by t1 and the probe posts 150 ms after an event, so this matters only at the edge: in 2 of 39 runs a line was posted 12 and 18 ms before the live read (t1+151 vs read t1+169; t1+142 vs t1+154). The Done-when (input during the settle fails the check) holds. — live-window.txt (`374-check-by-name/r1-verifier settle2: read at t1+169 ms; lines after last key in window: [-1592, 151]`; `374-check-by-name/r2-verifier settle2: read at t1+154 ms; ... [-1592, 142]`), live_window.py, check_type_settle-head.txt
- **RV475-2** REPORT.md stops at rf1-coder: the r2-verifier round (gate pass, the DECISIONS.md ruling, 39 settle runs) has no section or table, since report.py was not rerun after 8abb213f. The Proof section's quoted settle FAIL line carries the pre-fix check name (`...match in its first lin`), which reads as the current check. — REPORT.md last section is `### rf1-coder`; r2-verifier/verdict.json exists at 8abb213f
