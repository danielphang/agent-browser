Closes #17

# Issue #17: pacing floor, and acceptance check 11 can now be graded

## What changed
- `abx/abx/pace.py`: added `FLOOR_S = 1.0`. `sample_gap` now returns `max(FLOOR_S, lognormal) * multiplier`, so no two
  acts on one domain start less than 1 s apart (2 s or 4 s after a challenge). Before this, about 1 % of act gaps were
  under 1 s. This is the only change to abx code. No new CDP method was added.
- `ACCEPTANCE.md`: check 11 used to require `waited_s` > 0. It now passes when no two consecutive acts on one domain
  are closer than `FLOOR_S`, measured start to start as `ts + waited_s`. `waited_s` = 0 everywhere is a pass.
  Part A now lets the acceptance agent read and append `skills/browser/sites/`, which SKILL.md tells it to use.
- `stealth-check/t_abx.py` (tests commit 8ad7668): a new paced section on `http://pace.localhost:<port>/`, run with
  ABX_PACE unset. It runs `open` and then `press Tab` twice, back to back. It checks that both presses have `waited_s`
  > 0, and that act starts are at least FLOOR_S apart both in actions.jsonl and in the page's own keydown times. The
  `abx()` helper also gained an optional `env=` argument. That is an addition only. Since the merge with main, the
  section runs as 11a, right after the challenge section, and its checks are `ALL_CHECKS[233]` and `[234]`.
- `abx/tests/test_pace.py` (tests commit): unit tests that check the floor is applied and scaled by the multiplier.
- `abx/tests/test_it_check_ids.py` (loop 5): the unit suite fails when two call sites in `t_abx.py` report the same
  constant `ALL_CHECKS` index, which a merge of main can cause.
- `DESIGN-abx.md` and `DECISIONS.md` record the floor, why it was added, and the timing tell it could create (D1).
  `abx/tests/CONTRACT.md` names the floor in the `sample_gap` row.

## Proof
Paths are relative to `evidence/issues/17-pacing-check/`.

| check | result | evidence file |
|---|---|---|
| The new floor tests fail before the change, for the expected reason (AttributeError `FLOOR_S`) | pass | r1-coder/red.txt |
| Unit suite, coder run (115 passed) | pass | r1-coder/pytest.txt |
| Unit suite, verifier re-run (115 passed) | pass | r1-verifier/pytest.txt |
| Unit suite, reviewer re-run (115 passed) | pass | r1-review/pytest.txt |
| No test changed after tests commit 8ad7668 | pass | r1-verifier/tests-diff.txt |
| Integration: back-to-back presses on pace.localhost wait (`waited_s` 7.515 s and 2.807 s) | pass | r1-verifier/integration.txt (line 38) |
| Integration: act starts ≥ FLOOR_S apart (log gaps 8.664 s and 4.753 s; page keydown gap 4.755 s) | pass | r1-verifier/integration.txt (line 39), r1-verifier/integration-actions.jsonl |
| Integration: the other non-focus checks still pass (stealth probes, honeypots, new tab, challenge, action log) | pass | r1-verifier/integration.txt |
| Floor at every kind × multiplier (200k draws each): min = FLOOR_S × mult, CV ≈ 0.415, ~1.1 % of draws clamped | pass | r1-verifier/floor-distribution.txt |
| The reworded check 11 can be graded: acceptance r1's real log passes, and a synthetic 0.5 s pair fails | pass | r1-verifier/check11-regrade.txt |
| No abx code changed apart from the pace.py clamp | pass | r1-verifier/code-diff.txt |
| Gates: coder pass, verifier pass (2 nits), reviewer pass (3 nits) | pass | gates.txt |
| Full unit suite on the branch rebased onto origin/main (loop 1, an older main) | pass | rebased-tests.txt |
| Full unit suite after `git merge origin/main` (main at 7d09915; 916 passed) | pass | c2-coder/pytest.txt |
| New test `test_it_check_ids` fails with the pacing checks left at loop-4 indices 43 and 44 | pass | c2-coder/red.txt |
| Integration at the merged head (51c3d8c): 232 PASS, 0 FAIL, 11 not exercised, exit 0 | pass | c2-coder/integration.txt |
| Integration at the merged head: back-to-back presses on pace.localhost wait (`waited_s` 10.758 s and 2.391 s, stderr `paced: waiting 10.8s` and `2.4s`) | pass | c2-coder/integration.txt (line 136), c2-coder/pace-transcript.txt |
| Integration at the merged head: act starts ≥ FLOOR_S apart (log gaps 11.9 s and 4.383 s; page keydown gap 4.398 s) | pass | c2-coder/integration.txt (line 137), c2-coder/pace-actions.jsonl |
| Gate: loop-5 coder pass | pass | c2-coder/gate.txt |
| Unit suite at the merged head, verifier re-run (916 passed) | pass | r4-verifier/pytest.txt |
| Test lines changed since tests commit 8ad7668 are the ones the loop-5 verifier ruled accepted in DECISIONS.md ("Ruling: the #17 merge with main changes four test lines"); the floor tests in `test_pace.py` only moved | pass | r4-verifier/tests-diff.txt |
| Integration, verifier re-run at the merged head (3455b326): 232 PASS, 0 FAIL, 11 not exercised, exit 0 | pass | r4-verifier/integration.txt |
| Integration, verifier re-run: back-to-back presses on pace.localhost wait (`waited_s` 7.77 s and 7.87 s, stderr `paced: waiting 7.8s` and `7.9s`) | pass | r4-verifier/integration.txt (line 136), r4-verifier/pace-transcript.txt |
| Integration, verifier re-run: act starts ≥ FLOOR_S apart (log gaps 8.948 s and 9.806 s; page keydown gap 9.806 s) | pass | r4-verifier/integration.txt (line 137), r4-verifier/pace-actions.jsonl |
| Same reproduction on main 7d09915 and the branch: of 200k act gaps, main has 2206 under 1 s (1.10 %, min 0.331 s) and the branch none (min 1.000 s) | pass | r4-verifier/floor-repro-main.txt, r4-verifier/floor-repro-branch.txt |
| Main vs branch, `t_abx.py` on main 7d09915 and on the branch: 0 shared checks pass on main and fail on the branch | pass | r4-verifier/main-vs-branch.txt |
| Gate: loop-5 verifier (r4) pass, no findings | pass | r4-verifier/gate.txt |
| Gate: re-review (r2) pass-with-fixes, with one should-fix (R2-1, the stale report and PR body, fixed in the review fix wave rvf1) and one nit (R2-2) | pass-with-fixes | r1-review2/gate.txt |
| Unit suite after the review fix wave (rvf1): 916 passed | pass | rvf1-coder/pytest.txt |
| Gate: review after the fix wave (r2-review, at 24d6d2ed) pass, three nits (R3-1, R3-2, R3-3) | pass | r2-review/gate.txt |
| Unit suite, reviewer re-run at 24d6d2ed (916 passed); trial merge with origin/main 68cbe694 (919 passed) | pass | r2-review/pytest.txt, r2-review/trial-merge-pytest.txt |
| Gates re-run on every verdict in the folder by the loop-5 gatekeeper: no blocking finding, no failed check | pass | gates.txt |
| The raw files the last verifier and reviewer cite say what their verdicts claim | pass | loop5-gatekeeper/spot-check.txt |
| The gatekeeper's merge of origin/main 68cbe694 (963b5445) changes no test line | pass | loop5-gatekeeper/tests-diff-merge.txt |
| Full unit suite after `git merge origin/main` (main at 68cbe694; 919 passed) | pass | loop5-gatekeeper/rebased-tests.txt |

## Unproven / not-exercised
- **The three integration focus checks** (frontmost app restored after launch, no focus steal, restore after a
  new-tab click) were not exercised because the screen was locked (frontmost = loginwindow). `t_abx.py` prints these
  as `FAIL … NOT EXERCISED`, which is why the integration run exited 1. This change does not touch focus code. See
  r1-verifier/frontmost-before.txt and r1-verifier/integration.txt lines 4, 49 and 51.
- **Focus checks at the merged head.** The loop-5 integration runs by the coder and the verifier also ran on a locked
  screen (c2-coder/screen-state.txt, r4-verifier/screen-state.txt), so their 11 focus, frontmost and prerender checks
  are not exercised. No run on this branch has exercised them. The diff changes no launch or focus code: in `abx/abx`
  it changes only `pace.py`.
- **Integration after the last merge of main.** The gatekeeper merged `origin/main` 68cbe694 (#140's caps-check fix
  and the #364 PDF spike) and ran the unit suite only, as the merge rule asks. The last `t_abx.py` run is the
  verifier's at 3455b326 (r4-verifier/integration.txt).
- **The new check 11 has not been used in a real acceptance run.** It was only checked by re-grading acceptance r1's
  existing log (r1-verifier/check11-regrade.txt).
- **check11-regrade.txt shows one FAIL row on 127.0.0.1 in the integration log** (click to back, 0.174 s). That is
  expected: abx never paces `127.0.0.1`, and the rest of the integration run sets `ABX_PACE=0` (`pace.pace_skipped`,
  t_abx.py line 58). It is not a violation of the floor.

## Deferred to #398 (nits only)
No verdict has an open blocking or should-fix finding. These nits are filed in #398 and recorded in DECISIONS.md
("#17 gatekeeper: merged below the loop cap with six review nits deferred to #398"):
- V2: check 11 says "acts", but `wait` and commands refused before pacing are logged without being paced, so a
  grader reading the letter of the check could fail on them.
- R1 (not reproduced): `ts` is recorded before the agent lock and the CDP connect, so `ts + waited_s` can read an
  act's start as earlier than it was.
- R2-2: the D1 row in `TELLS.md` does not mention the floor or its possible point-mass tell.
- R3: the challenge section's comment in `t_abx.py` still calls it the last section (main has the same comment).
- R3-2: the `test_it_check_ids.py` docstring tells the loop-4 history where it should state the rule.
- R3-3: the "Pacing floor" entry in DECISIONS.md is out of date order.

Fixed in the gatekeeper round: the PR body's Blast Radius line now says the floor bounds the gap after the previous
act ended (R3-1), and this report no longer has a footer in its middle (V5-1).

## Decisions made without the user
- **Floor value.** The floor is 1 s (× the challenge multiplier), applied before the multiplier, and the rest of the
  distribution is unchanged. The possible tell (a point mass at 1 s in D1 timing, affecting about 1 % of gaps) is
  recorded in DECISIONS.md.
- **Where waits are proven.** That abx waits between back-to-back acts is proven by `t_abx.py` on `pace.localhost`,
  not by acceptance. `pace.localhost` is paced because the skip list covers only exactly `localhost` and `127.0.0.1`.
- **Part A access.** The acceptance agent may now read and append `skills/browser/sites/`.
- **Nits deferred.** Six nits went to #398 instead of a fix wave (see Deferred). No verdict has a blocking
  finding or a failed check.
- **Merge resolution (loop 5).** Both sides of every conflict were kept. The "Loop 5 coder" section at the end
  lists each file.

## Loop 4 gatekeeper: not merged (merge with main is non-trivial)
The r1 verdicts still gate pass (`gates.txt`, `loop4-gatekeeper/gates-loop4.txt`). `git merge origin/main` (b2feab3,
35 commits ahead) conflicts in five files (`loop4-gatekeeper/merge-conflicts.txt`). The `t_abx.py` conflict is not
mechanical. Main now prints `paced: waiting` where this branch's check asserts `paced: waited`, check indices 43/44
belong to main now, and section 11b must come before main's last page check. The merge was aborted. The
`rebased-tests.txt` row above is from loop 1, against an older main. Next is one fresh-coder merge round, then a
verifier ruling on the changed assertion and a `t_abx.py` run (finding G4-1, `loop4-gatekeeper/verdict.json`).

## Loop 5 coder: origin/main merged (finding G4-1)
A fresh coder merged `origin/main` (7d09915, 93 commits ahead) into the branch with `git merge` (merge commit
f8b91d6) and kept both sides of each conflict:
- `abx/abx/pace.py`: `FLOOR_S` sits beside main's backoff, cap and max-wait constants. The floor stays in `sample_gap`.
- `abx/tests/test_pace.py`: main's tests come first, then this branch's floor tests, unchanged.
- `ACCEPTANCE.md` Part A: main dropped `PLAN.md` and this branch added `skills/browser/sites/`. The paragraph has both,
  rewrapped at 120 characters.
- `DESIGN-abx.md` pacing: main's text, with the floor added to the gap sentence. The stale "No per-window caps" line
  is gone.
- `stealth-check/t_abx.py`: the two pacing checks moved to the end of `ALL_CHECKS` (indices 233 and 234; 43 and 44
  now belong to main's checks). The pacing section runs as 11a, right after the challenge section (multiplier 2) and
  before main's 11b to 11d, so `check_wait_popup` stays the last page check. Its stderr assertion now looks for
  `paced: waiting`, which main prints before the sleep; the branch's text `paced: waited` no longer exists.

A second commit (51c3d8c) adds `abx/tests/test_it_check_ids.py`. It fails the unit suite when two call sites in
`t_abx.py` report the same constant `ALL_CHECKS` index. With the pacing checks left at 43 and 44 it fails
(`c2-coder/red.txt`), so the merge rule's unit-suite gate now catches the collision that stopped the loop-4 merge.
The same commit names the floor in the `sample_gap` row of `abx/tests/CONTRACT.md` and gives check 11 the real path
`abx/abx/pace.py` (nits V1 and R2).

Test lines changed in this round (`c2-coder/tests-diff.txt`), ruled accepted by the loop-5 verifier in `DECISIONS.md`
under "Ruling: the #17 merge with main changes four test lines":
- In the merge's conflict resolution in `t_abx.py`: `"paced: waited"` became `"paced: waiting"`, `ALL_CHECKS[43]` and
  `[44]` became `[233]` and `[234]`, and the section label `11b` became `11a`.
- In `abx/tests/CONTRACT.md`: the `sample_gap` row gained "at least `FLOOR_S` (1.0)".

## Loop 5 gatekeeper: merged origin/main 68cbe694
`git merge origin/main` (merge commit 963b5445) conflicted only in DECISIONS.md, where both sides appended entries.
Both were kept: main's #140 and #364 entries first, then the #17 loop-5 ruling. `stealth-check/t_abx.py` merged
without a conflict, and the merge changes no test line (loop5-gatekeeper/tests-diff-merge.txt). The full unit suite
passes 919 at 963b5445 (loop5-gatekeeper/rebased-tests.txt), and `test_it_check_ids.py` finds no two call sites
sharing an `ALL_CHECKS` index after main's #140 change.

---

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-17-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration: new 'pacing:' checks on pace.localhost (waits > 0, >= FLOOR_S apart in log and page keydowns)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red: new floor unit tests fail before the change (AttributeError FLOOR_S), 112 existing pass | pass | `r1-coder/red.txt` |
| unit suite green after the change (115 passed) | pass | `r1-coder/pytest.txt` |
| no test changed since the tests commit 8ad7668 | pass | `r1-coder/tests-diff.txt` |
| floor keeps the distribution: act median 2.5, CV 0.417, 1.2 % of act draws clamped, min 1.0 | pass | `r1-coder/floor-distribution.txt` |
| t_abx.py compiles and imports pace.FLOOR_S | pass | `r1-coder/t_abx-compile.txt` |
| integration: new 'pacing:' checks on pace.localhost (waits > 0, >= FLOOR_S apart in log and page keydowns) | not-exercised | coder is not lane A; integration (throwaway Chrome on 9335) is run by lane A / the verifier |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-17-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore): screen locked, frontmost=com.apple.loginwindow; t_abx.py marks them FAIL 'NOT EXERCISED' - unrelated to this change"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite re-run by verifier: 115 passed | pass | `r1-verifier/pytest.txt` |
| tests untouched since tests commit 8ad7668 (abx/tests, stealth-check/t_abx.py) | pass | `r1-verifier/tests-diff.txt` |
| integration (throwaway Chrome 9335): pacing: back-to-back acts on pace.localhost wait (press waited 7.515 s, 2.807 s; 'paced: waited' on stderr) | pass | `r1-verifier/integration.txt` |
| integration: pacing: act starts >= FLOOR_S apart in action log (8.664, 4.753 s) and in page keydown wall times (4.755 s) | pass | `r1-verifier/integration-actions.jsonl` |
| integration: all other non-focus checks (stealth probes, honeypots, new tab, challenge, action log) pass - no regression | pass | `r1-verifier/integration.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore): screen locked, frontmost=com.apple.loginwindow; t_abx.py marks them FAIL 'NOT EXERCISED' - unrelated to this change | not-exercised | frontmost-before.txt (screen locked; see integration.txt lines 4, 49, 51) |
| floor holds for every kind x multiplier (200k draws each): min == FLOOR_S*mult, CV 0.415-0.416, ~1.1 % of act draws clamped (matches analytic P(LN<1)) | pass | `r1-verifier/floor-distribution.txt` |
| reworded check 11 is gradable: acceptance r1's real log now PASSes (min start gap 7.155 s, waited_s>0 on only 2/15), a synthetic 0.5 s pair FAILs | pass | `r1-verifier/check11-regrade.txt` |
| no new CDP method / no abx code change beyond the pace.py clamp | pass | `r1-verifier/code-diff.txt` |

### r1-review — correctness-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-17-review", "round": 1, "role": "correctness-reviewer", "failed_checks": [], "not_exercised": ["integration re-run by reviewer"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite re-run by reviewer: 115 passed | pass | `r1-review/pytest.txt` |
| diff reviewed: only pace.py clamp in abx code, no new CDP method, tests unchanged since tests commit (verifier tests-diff re-read) | pass | `r1-review/pr-diff.txt` |
| coder red run is red for the right reason (AttributeError FLOOR_S on the 3 new tests) | pass | `r1-review/../r1-coder/red.txt` |
| integration evidence shows the new pacing checks pass on pace.localhost (press waited 7.515 s / 2.807 s; start gaps 8.664 / 4.753 s; keydown gap 4.755 s) | pass | `r1-review/../r1-verifier/integration.txt` |
| integration re-run by reviewer | not-exercised | reviewer is not lane A; only lane A runs integration, one at a time |

### loop4-gatekeeper — gatekeeper round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-17-gatekeeper-loop4", "round": 1, "role": "gatekeeper", "failed_checks": [], "not_exercised": ["full unit suite after git merge origin/main (rebased-tests.txt)"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| gate.py re-run on r1 coder/verifier/review verdicts (all pass, nits only) | pass | `loop4-gatekeeper/gates-loop4.txt` |
| full unit suite after git merge origin/main (rebased-tests.txt) | not-exercised | merge-conflicts.txt: git merge origin/main conflicts in 5 files, t_abx.py non-trivially; merge aborted, nothing to test |

Findings:
- **G4-1** (should-fix) The branch is 35 commits behind origin/main and the merge is non-trivial, so the merge rule (3) cannot be met by a gatekeeper. (1) Main now prints `paced: waiting Ns` before the sleep; the branch's check ALL_CHECKS[43] asserts `paced: waited` in stderr, so a keep-both resolution makes the issue's own integration proof fail. Changing that assertion is a test-line change in a conflict resolution that needs a verifier ruling in DECISIONS.md. (2) ALL_CHECKS[43]/[44] now belong to main's checks (main's list has 104 entries); the pacing checks must be appended and re-indexed. (3) Section 11b must stay after the challenge section (multiplier 2) and before check_wait_popup, which main requires to be the last page check. (4) DESIGN-abx.md says 'No per-window caps in this build', which main's #12 caps make false; ACCEPTANCE.md Part A was edited on both sides (main dropped PLAN.md, the branch added skills/browser/sites/). — merge-conflicts.txt

### c2-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-17-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks (launch restore, focus steal, new-tab restore, tabs frontmost, prerender)", "tests-untouched diff since tests commit 8ad7668 (first-parent log plus merge remerge-diff)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch after git merge origin/main 7d09915 (916 passed) | pass | `c2-coder/pytest.txt` |
| red: new test_it_check_ids fails with the pacing checks left at loop-4 indices ALL_CHECKS[43]/[44] ({43: 2, 44: 2}) | pass | `c2-coder/red.txt` |
| integration at merged head 51c3d8c: 232 PASS, 0 FAIL, 11 not exercised, exit 0 | pass | `c2-coder/integration.txt` |
| issue proof: pacing checks [233]/[234] pass (waited_s 10.758 and 2.391 s, `paced: waiting` on stderr, log start gaps 11.9 and 4.383 s, page keydown gap 4.398 s >= FLOOR_S 1.0); raw rows in pace-actions.jsonl, stderr in pace-transcript.txt | pass | `c2-coder/integration.txt` |
| integration focus/frontmost checks (launch restore, focus steal, new-tab restore, tabs frontmost, prerender) | not-exercised | screen locked: screen-state.txt frontmost=com.apple.loginwindow; integration.txt lines 4, 191, 195, 246, 255-261 |
| tests-untouched diff since tests commit 8ad7668 (first-parent log plus merge remerge-diff) | not-exercised | tests-diff.txt shows changed test lines that a verifier must rule in DECISIONS.md (the coder never rules): t_abx.py conflict resolution `paced: waited` -> `paced: waiting`, ALL_CHECKS[43]/[44] -> [233]/[234], section label 11b -> 11a; abx/tests/CONTRACT.md sample_gap row gains the floor. Everything else is added lines. |
| main-vs-branch regression run | not-exercised | not run by the coder; the branch run at the merged head has 0 FAIL (integration.txt), so no harness check shows main doing better |

### r4-verifier — verifier round 4

gate: `{"gate": "pass", "stage": "issue-17-verify", "round": 4, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks (launch restore, focus steal, new-tab restore, tabs frontmost, prerender)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at branch head 3455b326: 916 passed | pass | `r4-verifier/pytest.txt` |
| integration at branch head 3455b326 (lane ports 9335/8771): 232 PASS, 0 FAIL, 11 not exercised, exit 0 | pass | `r4-verifier/integration.txt` |
| integration focus/frontmost checks (launch restore, focus steal, new-tab restore, tabs frontmost, prerender) | not-exercised | screen locked: screen-state.txt frontmost=com.apple.loginwindow; integration.txt lines 4, 191, 195, 246, 255-261 |
| tests-untouched diff since tests commit 8ad7668c (first-parent log plus remerge-diff of f8b91d6c): changed lines in t_abx.py (indices 43/44 -> 233/234, comment 11b -> 11a, `paced: waited` -> `paced: waiting`) and the CONTRACT.md sample_gap row, ruled accepted in DECISIONS.md by this verifier; test_pace.py floor tests only moved (19 identical lines) (ruling sources: paced-string.txt, check-ids-mutation.txt) | pass | `r4-verifier/tests-diff.txt` |
| issue proof end to end: back-to-back acts on pace.localhost wait (press waited_s 7.77 and 7.87 s, `paced: waiting 7.8s`/`7.9s` on stderr) and start no closer than FLOOR_S 1.0 (log start gaps 8.948 and 9.806 s, page keydown gap 9.806 s); checks ALL_CHECKS[233]/[234] PASS (integration.txt lines 136-137; raw rows pace-actions.jsonl, stderr pace-transcript.txt) | pass | `r4-verifier/integration.txt` |
| issue proof, same reproduction on main 7d09915b and the branch: one low draw (0.4 s) gives a 0.400 s back-to-back wait on main and 1.000 s on the branch; 200k seeded act gaps: main 2206 under 1 s (1.10 %, min 0.331 s), branch 0 (min 1.000 s) (main side: floor-repro-main.txt; script floor_repro.py) | pass | `r4-verifier/floor-repro-branch.txt` |
| main-vs-branch regression run: t_abx.py on main 7d09915b (the main merged into the branch) vs the branch, same lane ports: 0 shared checks main passes and the branch fails; main 229 PASS 1 FAIL, branch 232 PASS 0 FAIL (raw runs integration-main.txt and integration.txt, script compare_runs.py, main-run state loadavg-main.txt and screen-state-main.txt) | pass | `r4-verifier/main-vs-branch.txt` |

### r1-review2 — correctness-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-17-review", "round": 2, "role": "correctness-reviewer", "failed_checks": [], "not_exercised": ["integration re-run by reviewer"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at branch head a9178688: 916 passed | pass | `r1-review2/pytest.txt` |
| unit suite on a trial merge of origin/main 3e1bed13 (git merge-tree; only DECISIONS.md conflicts, both sides append): 919 passed | pass | `r1-review2/trial-merge-pytest.txt` |
| tests-untouched diff since tests commit 8ad7668c (first-parent log plus remerge-diff of f8b91d6c): the changed lines are exactly the four the r4 verifier ruled accepted in DECISIONS.md:3920-3936; everything else is added or moved unchanged | pass | `r1-review2/tests-diff.txt` |
| issue proof re-read from the r4 verifier's raw run at 3455b326 (head a9178688 differs only in evidence and the DECISIONS.md ruling): presses on pace.localhost waited 7.77 s and 7.87 s, start gaps 8.948 s and 9.806 s >= FLOOR_S, ALL_CHECKS[233]/[234] are the two pacing names (integration.txt lines 136-137; index check in code-refs.txt) | pass | `r1-review2/../r4-verifier/integration.txt` |
| main-vs-branch regression run re-read: 0 shared checks main passes and the branch fails | pass | `r1-review2/../r4-verifier/main-vs-branch.txt` |
| integration re-run by reviewer | not-exercised | reviewer role reads the diff; the r4 verifier ran t_abx.py at 3455b326 and the head adds no code since (git diff 3455b326 HEAD touches only evidence/ and DECISIONS.md) |

Findings:
- **R2-1** (should-fix) REPORT.md's Unproven section says the loop-5 test-line changes 'have no ruling yet' and that there is 'No main-vs-branch regression run in loop 5'. Both are false at this head: the r4 verifier ruled the four lines accepted in DECISIONS.md:3920-3936 and ran main 7d09915b vs the branch (r4-verifier/main-vs-branch.txt: 0 shared checks main passes and the branch fails). The proof table has no r4-verifier rows (gate pass, tests-diff ruling, main-vs-branch, floor_repro main 1.10 % under 1 s vs branch 0). The PR body still says 'Needs a verifier ruling in DECISIONS.md'. A cold reader of the report or the PR would hold the merge for work that is done. — code-refs.txt (REPORT.md:53-61, DECISIONS.md:3920-3936, r4-verifier/main-vs-branch.txt, PR body bullet)

### rvf1-coder — coder round 3

gate: `{"gate": "pass", "stage": "issue-17-code", "round": 3, "role": "coder", "failed_checks": [], "not_exercised": ["integration run (t_abx.py)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 9baa9003 (this wave changes only files under evidence/): 916 passed | pass | `rvf1-coder/pytest.txt` |
| tests-untouched diff for this wave: no line under abx/, stealth-check/ or skills/ changes; the wave touches only REPORT.md and rvf1-coder/ | pass | `rvf1-coder/wave-diff.txt` |
| integration run (t_abx.py) | not-exercised | not re-run: no code or test file changed since the r4 verifier's t_abx.py run at 3455b326 (wave-diff.txt: outside evidence/, only DECISIONS.md changed, with the r4 ruling); that run is ../r4-verifier/integration.txt |
| main-vs-branch regression run | not-exercised | not re-run, for the same reason as the integration run; the loop-5 run is ../r4-verifier/main-vs-branch.txt (0 shared checks main passes and the branch fails) |

### rvf1-verifier — verifier round 5

gate: `{"gate": "pass", "stage": "issue-17-verify", "round": 5, "role": "verifier", "failed_checks": [], "not_exercised": ["integration run (t_abx.py)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R2-1 (a): REPORT.md prose no longer says the loop-5 test lines have no ruling or that loop 5 had no main-vs-branch run; the only grep hits are the quoted findings G4-1 and R2-1 inside the report.py tables (lines 187, 231). DECISIONS.md holds the r4 ruling and r4-verifier/main-vs-branch.txt shows 0 shared checks main passes and the branch fails | pass | `rvf1-verifier/stale-claims.txt` |
| R2-1 (b): the proof table has r4-verifier rows (REPORT.md lines 47-54); their numbers match the raw r4 files (waited_s 7.77/7.87, gaps 8.948/9.806, 232 PASS 0 FAIL exit 0, main 2206 under 1 s at 1.10 % min 0.331 vs branch 0 at min 1.000, r4 gate pass) | pass | `rvf1-verifier/r4-rows-spotcheck.txt` |
| R2-1 (c): the per-role tables appended to REPORT.md are byte-identical to a fresh report.py run (diff exit 0) | pass | `rvf1-verifier/report-tables-diff.txt` |
| R2-1 (d): PR 44 body no longer says 'Needs a verifier ruling'; it cites r4-verifier/tests-diff.txt and r4-verifier/main-vs-branch.txt, links REPORT.md, has 40 lines and the six headings in order; title is type(scope): subject; PR is open and ready (not draft) at head 09e6a898 | pass | `rvf1-verifier/pr-body-check.txt` |
| unit suite at 09e6a898: 916 passed | pass | `rvf1-verifier/pytest.txt` |
| tests-untouched for this fix wave: 9baa9003..HEAD touches only evidence/; since the r4 integration run at 3455b326 only DECISIONS.md changed outside evidence/ | pass | `rvf1-verifier/wave-diff.txt` |
| integration run (t_abx.py) | not-exercised | not re-run: browser behaviour did not change; no file under abx/, stealth-check/ or skills/ changed since the r4 verifier's run at 3455b326 (wave-diff.txt); that run is ../r4-verifier/integration.txt |
| main-vs-branch regression run | not-exercised | not re-run for the same reason; the loop-5 run is ../r4-verifier/main-vs-branch.txt (0 shared checks main passes and the branch fails) |

### r2-review — correctness-reviewer round 2

gate: `{"gate": "pass", "stage": "issue-17-review", "round": 2, "role": "correctness-reviewer", "failed_checks": [], "not_exercised": ["integration re-run by reviewer"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at branch head 24d6d2ed: 916 passed | pass | `r2-review/pytest.txt` |
| unit suite on a trial merge of the current origin/main 68cbe694 (git merge-tree 18eefac, whole tree except evidence/ archived to scratch; only DECISIONS.md conflicts, both sides append): 919 passed | pass | `r2-review/trial-merge-pytest.txt` |
| tests-untouched diff since tests commit 8ad7668c (first-parent log plus remerge-diff of f8b91d6c): changed lines are the CONTRACT.md sample_gap row and, in the merge resolution, ALL_CHECKS[43]/[44] -> [233]/[234], 11b -> 11a, 'paced: waited' -> 'paced: waiting', all ruled accepted in DECISIONS.md:3920-3936; test_pace.py floor tests moved unchanged; test_it_check_ids.py and 'from abx import chrome, pace' are additions | pass | `r2-review/tests-diff.txt` |
| issue proof re-read from the r4 verifier's raw run at 3455b326 (head adds no code since: git diff 3455b326 HEAD outside evidence/ is 18 added DECISIONS.md lines): presses on pace.localhost waited_s 7.77 and 7.87, start gaps 8.948 and 9.806 s >= FLOOR_S, page keydown gap 9.806 s; ALL_CHECKS[233]/[234] are the two pacing names (code-refs.txt) | pass | `r2-review/../r4-verifier/integration.txt` |
| main-vs-branch regression run re-read: 0 shared checks main 7d09915b passes and the branch fails | pass | `r2-review/../r4-verifier/main-vs-branch.txt` |
| integration re-run by reviewer | not-exercised | reviewer reads the diff; no code or test file changed since the r4 verifier's t_abx.py run at 3455b326 (git diff 3455b326 HEAD outside evidence/ touches only DECISIONS.md) |

### loop5-gatekeeper — gatekeeper round 1

gate: `{"gate": "pass", "stage": "issue-17-gatekeeper-loop5", "round": 1, "role": "gatekeeper", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks on the final code"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| gate.py on every verdict.json in the evidence folder: no blocking finding and no failed check; last verifier rvf1 pass, last integration verifier r4 pass, last reviewer r2-review pass (3 nits) | pass | `loop5-gatekeeper/../gates.txt` |
| spot-check: the raw files the last verifier and reviewer cite say what their verdicts claim (916 passed, pacing checks 136-137, 232 PASS 0 FAIL, 0 shared checks worse than main, trial merge 919 passed) | pass | `loop5-gatekeeper/spot-check.txt` |
| test-change rule: the four changed test lines since tests commit 8ad7668c are ruled accepted in DECISIONS.md; the gatekeeper's merge of origin/main 68cbe694 (963b5445) changes no test line in its conflict resolution and adds no branch commit touching tests | pass | `loop5-gatekeeper/tests-diff-merge.txt` |
| full unit suite after git merge origin/main 68cbe694 (head 963b5445): 919 passed | pass | `loop5-gatekeeper/rebased-tests.txt` |
| integration focus/frontmost checks on the final code | not-exercised | every integration run on this branch ran on a locked screen (r4-verifier/screen-state.txt, c2-coder/screen-state.txt, r1-verifier/frontmost-before.txt); the diff touches no launch or focus code (only abx/abx/pace.py in abx/abx) |
