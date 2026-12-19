# #345 `type --settle`: the next snapshot shows the suggestions

Final state at the gatekeeper: merged under the merge rule (`gates.txt`, `rebased-tests.txt`). Two verifier nits
are deferred to #372.

## What changed

`abx type <ref> "<text>" --settle` waits for the page to settle after the last key, as `press` does
(`settle(nav_s=1.5)`). A `snapshot` taken at once then lists what the page shows a moment after typing, such as the
suggestions an autocomplete box lists after a debounce and a fetch. Plain `type` returns at its last key, as on main.
The code change is four lines in `abx/abx/cli.py`: the flag and the settle under it. `skills/browser/SKILL.md` (a
"Suggestion boxes" pattern and the `type` entry), `README.md` and `DESIGN-abx.md` name the flag, and `DECISIONS.md`
records why it is a flag. No CDP method is added: settle reads the page in abx's isolated world, as after `press`.

## Why a flag

The issue set the rule: settle by default, unless the settle adds more than 1 s to the median `type` on its fixture.
It adds about 1.5 s, so the settle went behind `--settle`. The fixture is `stealth-check/www/typesettle.html`: a
combobox that lists three suggestions 900 ms after the last key, and a plain field with no listener. Each run is 10
`type`s per field with main's abx and 10 with the branch's, on one throwaway Chrome (`r1-coder/measure/measure.py`).

| run | combobox, median `type` | plain field, median `type` | last key to end (combobox / plain) |
|---|---|---|---|
| prototype that always settled (`r1-coder/measure/prototype-default.txt`) | +1.72 s | +1.65 s | +1.57 s / +1.55 s |
| shipped `type --settle` (`r1-coder/measure/settle-flag.txt`) | +1.31 s | +1.32 s | +1.52 s / +1.52 s |

A whole `type` also holds the pointer's path and the human key timing, both random, so main's own median `type` on
the combobox moved from 2.09 s to 2.43 s between the two runs. The time from the last key the page logged to the end
of the command leaves both out (`tails.txt` in each run folder). The floor is in settle: with `nav_s=1.5` it returns
no sooner than 1.5 s while the URL stays the same.

## Proof

- **Unit, red on main.** The tests commit `39bb134d` adds two tests to `abx/tests/test_type.py` (a fake Chrome on a
  fake clock): `type --settle` reads the page after its last key until the page shows its suggestions, and without
  `--settle` nothing reaches Chrome after the last key. On main the first fails with `unrecognized arguments:
  --settle` and the second, which pins main's behaviour, passes (`r1-coder/red.txt`, `r1-verifier/red-on-main.txt`).
- **Unit, the 1.5 s floor.** The r1 review found that the first test's 900 ms list lands on settle's third poll, so
  it passed with `nav_s` dropped to 0 or 0.6 (R345-1, `r1-review/navs-probe.txt`). Commit `24ff1bdf` adds, as added
  lines only, a test with the list shown 1250 and 1500 ms after the last key. It passes on the shipped code 600 of
  600 times and fails a mutated `settle()` or `settle(nav_s=0.6)` in 271 to 294 of 300 runs per case
  (`rvf1-verifier/mutation-rates.txt`). The spread comes from the random pause after the last key.
- **Integration.** `t_abx.py` checks 217 and 218: `abx type <ref> "San F" --settle`, then `abx snapshot` at once,
  lists the three suggestions in 3 of 3 fresh loads, and the page saw only the keydowns of `San F` and one mousedown.
  The verifier's lane A run gave 217 PASS, 0 FAIL, exit 0 (`r1-verifier/integration.txt` lines 167-168). The coder's
  four runs passed both checks in 12 of 12 loads; three of them failed one tracked flake each, outside the diff
  (`r1-coder/flakes.txt`: checks 113 and 114 in #209, check 63 in #149).
- **Main against the branch.** On one throwaway Chrome, 5 runs per scenario: main's snapshot right after `type`
  listed 0 of 3 suggestions every time and all 3 when taken 1.5 s later. The branch's `type --settle` listed all 3 at
  once 5 of 5, and `type "San Fr" --clear --settle` listed only San Francisco 5 of 5. Plain `type` on the branch
  matched main. No input, mousemove, wheel or scroll reached the page after the last keyup in any of the 15 runs
  (`r1-verifier/repro/summary.txt`).
- **Tests untouched.** No test line was removed or changed after the tests commit, and the merge with main touched
  none (`tests-untouched.txt`, with `--remerge-diff`). No ruling was needed.
- **Merged with main.** After `git merge origin/main` (`2c4ac472`, which includes #368's change to `cmd_type`), the
  full unit suite passes: 775 passed, exit 0 (`rebased-tests.txt`). The only conflict was two appends to
  `DECISIONS.md`; both were kept.

## Not proven or not exercised

- Focus checks and the #233 prerender check: not exercised. The screen was locked (`com.apple.loginwindow`) in every
  integration run (`r1-verifier/screen-state.txt`). The diff touches no launch, focus or prerender code.
- No integration run on the merged code. Main's #368 moved `cmd_type`'s part lookup after the pacer's wait; the
  settle still runs after `type_text`, and the unit suite covers both (`rebased-tests.txt`).
- Real sites: none used. The fixture models one debounce-and-fetch box that lists its suggestions 900 ms after the
  last key.
- A slower list is missed. Settle returns once the page has stayed the same for two polls and 1.5 s have passed, so a
  list that first shows more than 1.5 s after the settle starts is not in the page when `type --settle` returns
  (`r1-coder/slow-list.txt`). `press` has the same limit. SKILL.md tells the agent to snapshot again a moment later.

## Deferred

#372 holds the two verifier nits:

- V345-1: settle reads only the top document, so a list inside an iframe or a shadow root turns `type --settle` into a
  fixed 1.5 s wait (read from the code, `r1-verifier/verdict.json`).
- V345-2: check 218's name says "no other input during the settle", but it counts only keydowns and mousedowns
  (`r1-verifier/verdict.json`).

Closed here without an issue: R2-345-1 and R345-2 (this report replaces the round-1 text), R345-3 (`INTENT.md` now
cites `r1-coder/measure/prototype-default.txt`). C345-1's flakes are tracked in #209 and #149. C345-2 notes that the
no-comments review was done by hand because the coder's session had no subagent tool.

## Decisions made without the user

- `type` settles only with `--settle`, by the issue's own 1 s rule (DECISIONS.md, #345 entry).
- The gatekeeper merged with V345-1 and V345-2 deferred to #372 (DECISIONS.md, #345 gatekeeper entry).

## Checks by round

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit 39bb134d on main's abx code (41c5f953): the --settle test fails because main has no way to settle after typing (`unrecognized arguments: --settle`, exit 2); the no-flag test passes, as on main; 770 others pass | pass | `r1-coder/red.txt` |
| full unit suite at 42908faf: 771 passed | pass | `r1-coder/unit.txt` |
| issue proof, unit: with a fake Chrome on a fake clock, `type e7 "San F" --settle` reads the page only after its last key event and returns only after the page shows its suggestions; without --settle nothing reaches Chrome after the last key. Mutations: no settle (fails), settle giving up at 0.6 s (fails), settle without the flag (the no-flag test fails, with 16 older tests whose fakes do not answer the poll) | pass | `r1-coder/mutation.txt` |
| issue proof, integration: checks 217 and 218, `abx type <ref> "San F" --settle` then `abx snapshot` at once lists the three options, and the page saw one mousedown and the keydowns of `San F`: 3 of 3 fresh loads in each of 4 runs (12 of 12) | pass | `r1-coder/flakes.txt` |
| issue proof, measured: 10 runs per field, main `type` vs branch `type --settle`: median whole `type` +1.31 s (combobox) and +1.32 s (plain); last key to end +1.52 s and +1.52 s; the always-settle prototype gave +1.72/+1.65 s and +1.57/+1.55 s. Over 1 s, so the flag form ships | pass | `r1-coder/measure/settle-flag.txt` |
| issue proof, no input during the settle: the probe on typesettle.html logged the keydowns `San F`, five trusted input events and one mousedown per load, no hidden or unfocused input, no programmatic focus; probe-wide checks A1, B1, C1, B2, B5, C7/C11, C2, C10, A4, A11, B3 pass in run 1 | pass | `r1-coder/settle-probe.txt` |
| issue proof, docs: SKILL.md's `type` entry and a new suggestion-box pattern say `--settle` waits for the page to settle, and that a list slower than about 1.5 s can still be missing; README and DESIGN-abx.md name the flag; DECISIONS.md records the measurement and the outcome | pass | `r1-coder/code-and-docs-diff.txt` |
| main-vs-branch regression run (measure/settle-flag): main and branch both exit 0 in 20 of 20 `type`s, keydowns `San F` and one press in every run; main's snapshot right after `type` lists 0 of 10 suggestions, the branch's after `type --settle` 10 of 10; main does better on nothing | pass | `r1-coder/measure/settle-flag.txt` |
| integration t_abx.py, lane A, screen locked, repeat 1 at 42908faf: 217 PASS, 0 FAIL, 6 not exercised, exit 0 | pass | `r1-coder/integration-2.txt` |
| integration flakes: runs 1, 3 and 4 each failed one check outside this diff: 113 (0 of 3 repeats fail; #209), 63 (#149), 114 (#209). Each is a tracked flake that also fails on main | pass | `r1-coder/flakes.txt` |
| tests-untouched: `git diff 39bb134d -- abx/tests stealth-check/t_abx.py` is empty; the tests commit removes 0 lines; no merge commits | pass | `r1-coder/tests-untouched.txt` |
| allowlist: no CDP method added (settle's reads use the allowlisted Runtime.evaluate and Page.createIsolatedWorld); test_allowlist.py passes in the full suite | pass | `r1-coder/code-and-docs-diff.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) and the #233 prerender check | not-exercised | screen locked: screen-state.txt and screen-state-2/3/4.txt show com.apple.loginwindow; integration*.txt list 6 NOT-EXERCISED. The diff touches no launch, focus or prerender code |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 4810fecc: 771 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| issue proof, unit: the branch's test_type.py on main's abx (41c5f953) fails the --settle test (`unrecognized arguments: --settle`), 33 others pass; a verifier mutation that settles before the keys fails it too | pass | `r1-verifier/red-on-main.txt` |
| integration t_abx.py at 4810fecc, lane A (CDP 9335, web 8771), screen locked: 217 PASS, 0 FAIL, 6 not exercised, exit 0; checks 217 and 218 list the three suggestions with keydowns `San F` and one mousedown in 3 of 3 fresh loads; probe-wide A1/B1/C1/B2/B3/B5 pass | pass | `r1-verifier/integration.txt` |
| issue proof, main vs branch on typesettle.html (own script, one throwaway Chrome on 9341, web 8781, 5 runs each): main's `type` then `snapshot` at once lists 0 of 3 suggestions in 5/5 and all 3 in a snapshot 1.5 s later 5/5; the branch's `type --settle` then `snapshot` at once lists all 3 in 5/5; `type "San Fr" --clear --settle` then lists only San Francisco 5/5 | pass | `r1-verifier/repro/summary.txt` |
| main-vs-branch regression run: the branch's plain `type` behaves as main's (exit 0 5/5, character keydowns `San F` 5/5, one mousedown 5/5, nothing listed at once 5/5, stdout `ok`/url/title only, last keyup to end median 327 ms vs main 293 ms); main does better on nothing | pass | `r1-verifier/repro/summary.txt` |
| issue proof, no input during the settle: in all 15 `type`s (main, branch plain, branch --settle) the probe logged no key, click, input or pointer-leave event and no mousemove, wheel or scroll after the last keyup; B3 foreign callers 0; untrustedInput false. The one focus-log entry after the last keyup is `vis:hidden` about 11 ms before the abx process ended, on main and branch alike | pass | `r1-verifier/repro/rows.jsonl` |
| issue proof, added time measured independently: last keyup to end of command, median 1798 ms for `type --settle` vs 293 ms (main) and 327 ms (branch plain), about +1.5 s, bounded by settle's nav_s=1.5 floor plus its 0.3 s poll; whole `type` median 3.83 s vs 2.63 s. Over 1 s, so the flag form the issue prescribes is the right outcome | pass | `r1-verifier/repro/summary.txt` |
| tests-untouched: no merges after the tests commit 39bb134d; `git log -p --first-parent --no-merges 39bb134d..HEAD -- abx/tests stealth-check/t_abx.py` is empty; 0 removed or changed test lines vs the merge base, so no DECISIONS.md ruling is needed | pass | `r1-verifier/tests-untouched.txt` |
| branch merged with current origin/main 2c4ac472 in a scratch clone (DECISIONS.md append conflict resolved keeping both; cmd_type auto-merges with #368): unit suite 773 passed | pass | `r1-verifier/merged-main-unit.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) and the #233 prerender check | not-exercised | screen locked: screen-state.txt and screen-state-repro.txt show com.apple.loginwindow; integration.txt lists 6 NOT-EXERCISED lines. The diff touches no launch, focus or prerender code |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch merged with current origin/main 2c4ac472 (which includes #368, touching cmd_type, and #367, checking SKILL.md's act list against the parser): 773 passed; cmd_type keeps the settle after type_text | pass | `r1-review/merged-unit.txt` |
| tests-untouched: no branch commit after the tests commit 39bb134d touches abx/tests or stealth-check/t_abx.py; the tests commit only adds lines; no merges | pass | `r1-review/tests-untouched.txt` |
| issue proof, Done-when as built: unit test red on main (r1-coder/red.txt), checks 217/218 PASS with exit 0 in r1-coder/integration-2.txt and r1-verifier/integration.txt, main's snapshot after type 0/10 vs branch 10/10 and medians +1.31/+1.32 s (r1-coder/measure/settle-flag.txt), keydowns 'San F' and one press in every run; raw files opened and they say what REPORT.md claims | pass | `r1-review/../r1-coder/measure/settle-flag.txt` |

Findings:
- **R345-1** (should-fix) The unit test cannot tell `settle(nav_s=1.5)` from a settle that returns too early. Its list shows 900 ms after the last key, which lands on settle's third 300 ms poll, so the change resets the calm count and settle runs on regardless of nav_s. Mutating cli.py:668 to `await self.settle()` (nav_s 0) or `settle(nav_s=0.6)` keeps all 34 test_type.py tests green. The 1.5 s floor is the behaviour SKILL.md promises ('1.5 s or more') and what makes the 900 ms fixture pass in Chrome. Without the floor, settle returns at about 0.9 s, racing the list. Only the timing-sensitive integration check 217 would notice, and as a flake. A probe with the list at 1250 ms after the last key passes on the shipped code and fails on both mutations. — navs-probe.txt (probe test test_zz_probe345.py, run in a scratch clone at fb8d2ed6 with bytecode caching off)

### rvf1-coder — coder (review fix wave 1) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (review fix wave 1)", "failed_checks": [], "not_exercised": ["integration run and main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite with this round's test (test_type.py as committed in 24ff1bdf): 773 passed (771 + the two new cases) | pass | `rvf1-coder/unit.txt` |
| issue proof, unit, R345-1 fix: the new test passes on the shipped settle(nav_s=1.5) in 1000 of 1000 runs. With cli.py:668 mutated, the 1250 ms case fails in 452/500 (settle()), 466/500 (nav_s=0.6), 2/500 (nav_s=1.0) runs and the 1500 ms case in 485/500, 483/500, 439/500, 295/500 (nav_s=1.2). The existing 900 ms test fails 0 of 500 runs under every mutation | pass | `rvf1-coder/mutation-rates.txt` |
| the new test and the three other settle tests by name: 4 passed | pass | `rvf1-coder/new-test.txt` |
| tests-untouched: the branch's commits after the tests commit 39bb134d change abx/tests and stealth-check/t_abx.py only in 24ff1bdf, 10 added and 0 removed lines; no merge commits | pass | `rvf1-coder/tests-untouched.txt` |
| integration run and main-vs-branch regression run | not-exercised | Not rerun: this round adds test lines only. code-unchanged.txt shows `git diff fb8d2ed6 HEAD` outside evidence/ and abx/tests is empty, so r1-verifier/integration.txt and r1-coder/measure/settle-flag.txt ran the same code, docs and t_abx.py |

### rvf1-verifier — verifier (re-check after review fix wave 1) round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier (re-check after review fix wave 1)", "failed_checks": [], "not_exercised": ["integration run (t_abx.py)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD ba479142: 773 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| R345-1 fixed: the committed 1250/1500 ms test passes on the shipped settle(nav_s=1.5) in 600 of 600 runs and fails (AssertionError, no other error) with cli.py:668 mutated to settle() in 271/300 (1250) and 293/300 (1500) runs, to settle(nav_s=0.6) in 285/300 and 294/300; the old 900 ms test fails 0/300 under every mutation, as the review found. The miss rate is explained: with nav_s 0 settle returns on its 3rd poll at pause+900 ms, so a 1250 ms list is missed only when the random pause after the last key is under 350 ms (predicted 275/300 from the sampled pauses, observed 271/300) | pass | `rvf1-verifier/mutation-rates.txt` |
| tests-untouched: after tests commit 39bb134d, abx/tests and t_abx.py change only in 24ff1bdf, 10 added and 0 removed or changed lines; no merge commits, so no ruling is needed | pass | `rvf1-verifier/tests-untouched.txt` |
| integration run (t_abx.py) | not-exercised | Not rerun: browser behaviour did not change in this wave. code-unchanged.txt shows git diff fb8d2ed6..HEAD outside evidence/ is test_type.py only, so r1-verifier/integration.txt ran the same cli.py, page.py, fixture and t_abx.py |
| main-vs-branch regression run | not-exercised | Not rerun for the same reason (code-unchanged.txt): production code is byte-identical to fb8d2ed6, whose main-vs-branch run is r1-verifier/repro.txt |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["focus checks and the #233 prerender check in t_abx.py"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at branch HEAD 2c0f8e72: 773 passed, exit 0 | pass | `r2-review/unit.txt` |
| unit suite on HEAD merged with current origin/main 2c4ac472 in a scratch clone (DECISIONS.md append conflict resolved keeping both; cli.py, test_type.py and SKILL.md auto-merge; #367's SKILL.md act-list test included): 775 passed, exit 0 | pass | `r2-review/merged-unit.txt` |
| tests-untouched: the tests commit 39bb134d removes 0 lines; after it, abx/tests and t_abx.py change only by 10 added lines (24ff1bdf); 0 removed or changed lines; no merge commits, so no ruling is needed | pass | `r2-review/tests-untouched.txt` |
| issue proof, opened raw: red on main (`unrecognized arguments: --settle`), main's snapshot after `type` lists 0 of 10 vs branch `type --settle` 10 of 10 with keys 'San F' and one press each, medians +1.31/+1.32 s over 1 s so the flag ships; checks 217 and 218 PASS in r1-verifier/integration.txt (exit 0, screen locked); production code unchanged since that run (only test_type.py +10 lines) | pass | `r2-review/code-since-r1-verifier.txt` |
| focus checks and the #233 prerender check in t_abx.py | not-exercised | Not rerun by this reviewer; r1-verifier/screen-state.txt shows com.apple.loginwindow (screen locked). The diff touches no launch, focus or prerender code. |

Findings:
- **R2-345-1** (should-fix) REPORT.md and the PR body describe round 1 only. REPORT.md's checks table has the r1-coder section alone (report.py now yields r1-verifier, r1-review, rvf1-coder and rvf1-verifier too), its only unit row says 771 passed, and 'Nothing deferred' at :52 lists three r1-coder nits while V345-1, V345-2, R345-2 and R345-3 are open and unlisted. The PR body says 'two tests in abx/tests/test_type.py' and 'Unit: 771 passed'; the branch has three #345 tests (four cases, one parametrized at 1250/1500 ms from the review fix wave) and 773 passed (775 merged with main). A reader of the merged PR gets stale counts and no sign of the review round. — report-stale.txt, pr-body-stale.txt, unit.txt, merged-unit.txt
