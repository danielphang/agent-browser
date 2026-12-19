# #270: t_abx.py fails each `ALL_CHECKS` name the run never reported

Closes #270. PR #376. Rounds: r1 coder, r1 verifier, rf1 coder (fix wave for V1), r2 verifier, r1 review, gatekeeper.

## What changed

- `stealth-check/t_abx.py` ends `run_checks` with `fail_unreported()`. For each `ALL_CHECKS` name that no row in
  `RESULTS` carries, it adds a `FAIL` row and prints `FAIL <name> — not reported: nothing in the run checked it`. A
  `check_*` call dropped from `run_checks` now exits 1 and names each check it skipped. Before, the run printed fewer
  `PASS` lines and exited 0.
- The rows go through a new `record()`, the append-and-print half of `check()`. `check()` turns a focus or `frontmost`
  row into `NOT-EXERCISED` on a locked screen; `record()` does not, so a never-run focus check stays `FAIL`.
- Names match exactly. The issue suggested a prefix match, but `back`, `screenshot` and `delayed render: wait --text`
  each start other `ALL_CHECKS` names, so a reported `back: …` row would hide an unreported `back`. The one name not
  reported verbatim, `ALL_CHECKS[70]`, now reports under its own name with `--max 12000` or `--max 4000` at the head of
  its detail.
- `abx/tests/test_it_status.py`: four tests drive the harness module. The fourth, added in fix wave rf1 for verifier
  finding V1, pins exact matching: a run that reports every name but `back` gains exactly one row, `FAIL back`.
  README, the t_abx.py docstring and DECISIONS.md (#270 entries) describe the rule. No file under `abx/abx/` changes and
  no CDP method is added.
- The gatekeeper merged `origin/main` (149e4ccf) into the branch. Only DECISIONS.md conflicted, where both sides append
  entries; the merge keeps both.

## Proof

- Tests first. At the tests commit `69d1b061` the three new tests fail, because `fail_unreported` does not exist
  (`r1-coder/red.txt`).
- Done-when, on the branch merged with main. With 34 `check_*` calls removed from `run_checks`
  (`r2-verifier/removed-calls.diff`), t_abx.py exits 1 with exactly 90 `FAIL … not reported` rows, the 90 names those
  calls report, in each of 7 runs (`r2-verifier/analysis-merged-scratch.txt`). The r1 coder's run with
  `check_upload()` and `check_focus(launch_end)` removed exits 1 with 31 such rows, the focus-steal check among them,
  on a locked screen (`r1-coder/scratch-removed-calls.txt`, `r1-coder/scratch-unreported-check.txt`).
- Main against the branch, same reproduction. Main's tree with the same 34 calls removed exits 0 with 0 `FAIL`, and
  none of the 90 names appears in its output (`r2-verifier/compare-scratch.txt`).
- No regression. The unmodified merged tree scores 227 PASS, 0 FAIL, 9 not exercised, exit 0, with all 230
  `ALL_CHECKS` names reported verbatim; main's reference run has the same counts (`r2-verifier/analysis-merged.txt`).
  That tree equals the final merge commit outside DECISIONS.md (`merged-tree-vs-r2.txt`).
- Exact matching is pinned. Three looser matches (the issue's `any(startswith)`, a prefix before a colon, a
  substring) pass the tests before rf1 and fail the rf1 test (`r2-verifier/mutations-before-rf1.txt`,
  `r2-verifier/mutations.txt`).
- Unit suite on the branch after `git merge origin/main`: 862 passed, exit 0 (`rebased-tests.txt`).

## Test changes

After the tests commit, `stealth-check/t_abx.py` changes three existing lines: `return ok` in `check()` moves below
the new `record(...)` call, and the `ALL_CHECKS[70]` call moves ` --max {cap}` from its name to the head of its
detail. The r1 verifier accepted them (DECISIONS.md, "#270: r1 verifier rules the three t_abx.py lines changed after
the tests commit"). `abx/tests` changes only by added lines. The merge with main changes no test line
(`gatekeeper-tests-untouched.txt`, empty `--remerge-diff`).

## Unproven / not exercised

- The focus checks of every run. The screen was locked (`com.apple.loginwindow` in every `screen-state*.txt`).
- #164 V1 (`type: a focusable icon that focuses its field 100 ms after the click`) failed in 3 of 7 branch runs and
  1 of 4 main runs with the same signature (`r2-verifier/flakes.txt`). The diff touches neither the check nor abx;
  #209 tracks it.

## Deferred

Follow-up #380 holds four nits: V2 (no unit test drives the `fail_unreported()` call in `run_checks`), R1 (a
127-column line), R2 (the `test_it_status.py` docstring names only #81), R3 (the test skips indices with no meaning).
R4 (this report's tables stopped at rf1) is fixed here. C1 (one gating focus name lives outside `ALL_CHECKS`; a
dropped `check_focus` still fails through `ALL_CHECKS[42]`) needs no change.

## Decisions made without you

- Exact-name matching instead of the issue's prefix match, and the `ALL_CHECKS[70]` rename it needs (DECISIONS.md,
  #270 r1 coder entry).
- A check that never ran fails on a locked screen too, unlike a focus check that ran and could not measure.
- The gatekeeper merged with four nits open and filed them as #380 (DECISIONS.md, #270 gatekeeper entry).

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["tests diff after the tests commit 69d1b061 (git diff 69d1b061 -- abx/tests stealth-check/t_abx.py): 17 added, 3 removed, all in stealth-check/t_abx.py", "focus checks of the branch run", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at branch head aad04018: 844 passed, exit 0 | pass | `r1-coder/unit.txt` |
| integration run t_abx.py on the branch (lane A2, at 6c73096d; later commits change only the docstring, README and DECISIONS): SUMMARY 220 PASS, 0 FAIL, 6 not exercised, 748 INFO, exit 0; no 'not reported' FAIL; every ALL_CHECKS name reported verbatim, including ALL_CHECKS[70] twice with --max 12000 and --max 4000 in the detail | pass | `r1-coder/integration.txt` |
| issue proof: scratch tree of 1d3c6aee (aad04018 adds only README and DECISIONS) with check_upload() and check_focus(launch_end) removed from run_checks (scratch-removed-calls.diff), on a locked screen: t_abx.py exits 1 with 31 FAIL 'not reported' lines, exactly ALL_CHECKS[146..175] (check_upload) and ALL_CHECKS[42] (check_focus, FAIL even though the lock makes it NOT-EXERCISED when it runs); no other FAIL | pass | `r1-coder/scratch-removed-calls.txt` |
| issue proof, name-by-name comparison of the scratch run's FAIL rows with the names the removed calls report (unreported.py) | pass | `r1-coder/scratch-unreported-check.txt` |
| tests diff after the tests commit 69d1b061 (git diff 69d1b061 -- abx/tests stealth-check/t_abx.py): 17 added, 3 removed, all in stealth-check/t_abx.py | not-exercised | tests-untouched.txt lists 3 changed lines that await the r1 verifier's ruling (the coder may not rule): check()'s 'return ok' moves below the new record(...) call, and the ALL_CHECKS[70] call drops its ' --max {cap}' name suffix and puts '--max {cap}' at the head of its detail. Reason for each: DECISIONS.md #270 entry |
| focus checks of the branch run | not-exercised | screen locked: screen-state.txt and screen-state-scratch.txt show com.apple.loginwindow; integration.txt lists the 6 lock NOT-EXERCISED rows, as on main |
| main-vs-branch regression run | not-exercised | left to the verifier. The coder ran the branch only. Main's last runs (evidence/issues/346-range-thumb-click/*/it/results.json) score 220 PASS, 6 not exercised, 748 INFO, the same counts as integration.txt |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks of the branch runs"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at branch head 1c0e2f22 (cd abx && uv run pytest -q): 844 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration run t_abx.py on the branch, lane A2, screen locked: repeats 1 and 2 of the same command score 220 PASS, 0 FAIL, 6 not exercised, exit 0, all 222 ALL_CHECKS names reported verbatim, no 'not reported' row. Run 1 FAILed #164 V1, #164 RV1 and #34 wait; RV1 and #34 passed 3 of 3 repeats (flakes, reported on #340); #164 V1 failed 1 of 3 repeats and on main too (finding V3, pre-existing, #209). None of the three is a check the diff touches | pass | `r1-verifier/integration-branch-repeat1.txt` |
| tests diff after the tests commit 69d1b061: abx/tests unchanged, no merge commits, 3 removed/changed t_abx.py lines (return ok moved; ALL_CHECKS[70] name suffix moved into its detail); ruled accepted by this verifier in DECISIONS.md ('#270: r1 verifier rules the three t_abx.py lines changed after the tests commit'); the tests commit removes 0 lines | pass | `r1-verifier/tests-untouched.txt` |
| issue proof (Done-when): branch scratch tree with 31 check_* calls removed from run_checks (a set disjoint from the coder's: removed-calls.diff) exits 1 with 82 'FAIL ... not reported' rows, exactly the 82 ALL_CHECKS names those 31 functions report; every removed function has each of its names FAILed; the only other FAIL is the #164 V1 flake (V3) | pass | `r1-verifier/analysis-scratch-branch.txt` |
| main-vs-branch regression run, same reproduction: origin/main dd3b3f3b scratch tree with the same 31 calls removed exits 0 (139 PASS, 0 FAIL) with all 82 names absent and no FAIL naming them; the branch scratch exits 1 naming each (analysis-scratch-branch.txt). Main does worse | pass | `r1-verifier/analysis-scratch-main.txt` |
| main-vs-branch regression run, unmodified trees: main reports 221 of 222 ALL_CHECKS names verbatim ([70] only with its ' --max N' suffix), branch reports 222; same 6 NOT-EXERCISED rows; main's only FAIL is #164 V1, the branch's FAILs are the flakes in flakes.txt | pass | `r1-verifier/analysis-main.txt` |
| focus checks of the branch runs | not-exercised | screen locked for every run: screen-state*.txt show com.apple.loginwindow; the 6 lock NOT-EXERCISED rows match main's run |

Findings:
- **V1** (should-fix) No test pins the exact-name match, the PR's one deviation from the issue. Replacing `if name not in reported` with the issue's suggested prefix match (`not any(r.startswith(name) for r in reported)`) keeps all of test_it_status.py green, although a reported `back: ...` row (ALL_CHECKS[75..78], [192]) would then hide an unreported `back` (ALL_CHECKS[26]), and likewise `screenshot` [29] / [102] and `delayed render: wait --text` [21] / [22]. A later 'simplification' back to prefix matching would ship silently. — mutations.txt (mutation `prefix`: test_it_status.py all pass; mutation `lenient` is killed, so the suite does exercise fail_unreported)

### rf1-coder — coder (fix wave rf1) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (fix wave rf1)", "failed_checks": [], "not_exercised": ["focus checks of the branch run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at b1216e54 (87276f58 + the rf1 test): 845 passed, exit 0 | pass | `rf1-coder/unit.txt` |
| integration run t_abx.py on the branch, lane A2, screen locked (t_abx.py and abx/ unchanged since 87276f58; rf1 adds only a unit test): SUMMARY 220 PASS, 0 FAIL, 6 not exercised, 748 INFO, exit 0 | pass | `rf1-coder/integration.txt` |
| integration run reports all 222 ALL_CHECKS names verbatim and no 'not reported' row (names_reported.py over it/results.json) | pass | `rf1-coder/integration-names.txt` |
| tests diff of this fix wave (87276f58..b1216e54 -- abx/tests stealth-check/t_abx.py): 9 lines added to abx/tests/test_it_status.py, 0 removed or changed, no merge commits on the branch; the 3 earlier t_abx.py changes are ruled in DECISIONS.md by the r1 verifier | pass | `rf1-coder/tests-untouched.txt` |
| V1 fixed: reproduced first (at 87276f58 the r1 verifier's prefix-match mutant of fail_unreported passed all 14 tests in test_it_status.py, repro-prefix-survives.txt); with the new test the prefix mutant fails (1 failed, 14 passed), the unmutated tree passes 15, and the lenient mutant is still killed | pass | `rf1-coder/mutations.txt` |
| focus checks of the branch run | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists the 6 lock NOT-EXERCISED rows, the same 6 as the r1 runs |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks of every run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at branch head 45b25025 (cd abx && uv run pytest -q): 845 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| full unit suite on the branch merged with origin/main 149e4ccf (git merge-tree b6d068ae, whole tree archived to a scratch dir, nothing pushed): 862 passed, exit 0. The merge conflicts only in DECISIONS.md, where both sides append entries | pass | `r2-verifier/merged-unit.txt` |
| tests diff: the fix wave (87276f58..45b25025) adds 9 lines to abx/tests/test_it_status.py and removes or changes none; no merge commits on the branch; the branch's 3 changed t_abx.py lines since the tests commit 69d1b061 are the ones the r1 verifier ruled in DECISIONS.md, so no new ruling is needed | pass | `r2-verifier/tests-untouched.txt` |
| integration run t_abx.py, lane A2, screen locked, on the branch merged with origin/main (unmodified merged tree): SUMMARY 227 PASS, 0 FAIL, 9 not exercised, 768 INFO, exit 0; all 230 ALL_CHECKS names reported verbatim, including main's 8 new #350/#235 names; no 'not reported' row; the same counts and the same 9 NOT-EXERCISED rows as main's reference run (#235 r4-verifier, whose harness and abx code equal main 149e4ccf: main-reference.txt), which reports 229 of 230 verbatim | pass | `r2-verifier/analysis-merged.txt` |
| issue proof (Done-when), merged tree with 34 check_* calls removed (r1 verifier's 31 plus main's new check_tabs, check_slow_page, check_leave_loading: removed-calls.diff): exits 1 with exactly 90 'FAIL ... not reported' rows, the 90 ALL_CHECKS names those 34 functions report, in each of 7 runs of the same command | pass | `r2-verifier/analysis-merged-scratch.txt` |
| main-vs-branch regression run, same reproduction: origin/main 149e4ccf with the same 34 calls removed exits 0 with 0 FAIL, and none of the 90 names appears in its rows (compare-scratch.txt); the only names PASS on main but not on the branch are ALL_CHECKS[70]'s two suffixed rows (renamed by design) and #164 V1 (fails on main too: flakes.txt). Over 7 branch and 4 main runs every non-'not reported' FAIL also fails on main | pass | `r2-verifier/compare-scratch.txt` |
| focus checks of every run | not-exercised | screen locked for every run: screen-state-*.txt show com.apple.loginwindow; the 9 lock NOT-EXERCISED rows of the merged run match main's reference run |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run on the branch"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at branch head da482352 (cd abx && uv run pytest -q): 845 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests diff since the tests commit 69d1b061 (git log -p --first-parent --no-merges): abx/tests adds lines only; stealth-check/t_abx.py's removed lines are the docstring lines the branch itself rewrote plus the 3 lines the r1 verifier ruled in DECISIONS.md (return ok moved, ALL_CHECKS[70] name and detail); no merge commits | pass | `r1-review/tests-untouched.txt` |
| issue proof re-read from raw files (not rerun by the reviewer): the coder's scratch run with check_upload() and check_focus(launch_end) removed ends 'SUMMARY: 190 PASS, 31 FAIL ... exit 1', all 31 FAIL lines are 'not reported', and the name comparison prints 'unreported == expected: True'; the r2 merged-tree scratch run FAILs every name of each of the 34 removed functions | pass | `r1-review/../r2-verifier/analysis-merged-scratch.txt` |
| main-vs-branch regression run re-read from raw files (not rerun): main's scratch tree with the same 34 calls removed has 0 FAIL rows and none of the 90 names | pass | `r1-review/../r2-verifier/compare-scratch.txt` |
| integration run on the branch | not-exercised | the reviewer reads the diff and does not run t_abx.py; the r1 and r2 verifiers' runs are cited in their verdicts |
