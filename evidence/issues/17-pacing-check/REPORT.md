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

## Unproven / not-exercised
- **The three integration focus checks** (frontmost app restored after launch, no focus steal, restore after a
  new-tab click) were not exercised because the screen was locked (frontmost = loginwindow). `t_abx.py` prints these
  as `FAIL … NOT EXERCISED`, which is why the integration run exited 1. This change does not touch focus code. See
  r1-verifier/frontmost-before.txt and r1-verifier/integration.txt lines 4, 49 and 51.
- **Focus checks at the merged head.** The loop-5 integration run also ran on a locked screen
  (c2-coder/screen-state.txt), so its 11 focus, frontmost and prerender checks are not exercised.
- **Test lines changed in the loop-5 merge have no ruling yet.** A verifier rules them in DECISIONS.md
  (c2-coder/tests-diff.txt). In the `t_abx.py` conflict resolution, `"paced: waited"` became `"paced: waiting"`,
  `ALL_CHECKS[43]` and `[44]` became `[233]` and `[234]`, and the section label `11b` became `11a`. In
  `abx/tests/CONTRACT.md`, the `sample_gap` row gained "at least `FLOOR_S` (1.0)".
- **No main-vs-branch regression run in loop 5.** The branch run has 0 FAIL, so no harness check shows main doing
  better.
- **The new check 11 has not been used in a real acceptance run.** It was only checked by re-grading acceptance r1's
  existing log (r1-verifier/check11-regrade.txt).
- **check11-regrade.txt shows one FAIL row on 127.0.0.1 in the integration log** (click to back, 0.174 s). That is
  expected: abx never paces `127.0.0.1`, and the rest of the integration run sets `ABX_PACE=0` (`pace.pace_skipped`,
  t_abx.py line 58). It is not a violation of the floor.

## Deferred items (no should-fix; nits only)
- V1 / R2 (nit), fixed in loop 5: check 11 now names `abx/abx/pace.py`, and the Part A paragraph wraps at 120.
- V2 (nit): check 11 says "acts", but `wait` and commands refused before pacing (stale ref, outside the viewport) are
  logged without being paced. A grader reading the letter of the check could fail on them. Suggested wording: "paced
  acts (open/click/type/press/scroll/back) that did not exit 1/2".
- R1 (nit, not reproduced): `ts` is recorded before the agent lock and the CDP connect. If two commands run at the
  same time, `ts + waited_s` can read an act's start as earlier than it really was.
- R3 (nit): the pacing section (11a since loop 5) relies on the challenge section having set the multiplier to 2. The
  challenge section's comment still calls it the "last" section. Since the merge, 11a runs right after it.

## Decisions made without the user
- **Floor value.** The floor is 1 s (× the challenge multiplier), applied before the multiplier, and the rest of the
  distribution is unchanged. The possible tell (a point mass at 1 s in D1 timing, affecting about 1 % of gaps) is
  recorded in DECISIONS.md.
- **Where waits are proven.** That abx waits between back-to-back acts is proven by `t_abx.py` on `pace.localhost`,
  not by acceptance. `pace.localhost` is paced because the skip list covers only exactly `localhost` and `127.0.0.1`.
- **Part A access.** The acceptance agent may now read and append `skills/browser/sites/`.
- **Nits left open.** Nits V2, R1 and R3 above were not fixed. All verdicts gated pass, and burn-down mode merges on
  pass.
- **Merge resolution (loop 5).** Both sides of every conflict were kept. The "Loop 5 coder" section at the end
  lists each file.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SCTd1ZDCFZrWSTTpdRWBxU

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

Test lines changed in this round, for the verifier to rule in `DECISIONS.md` (`c2-coder/tests-diff.txt`):
- In the merge's conflict resolution in `t_abx.py`: `"paced: waited"` became `"paced: waiting"`, `ALL_CHECKS[43]` and
  `[44]` became `[233]` and `[234]`, and the section label `11b` became `11a`.
- In `abx/tests/CONTRACT.md`: the `sample_gap` row gained "at least `FLOOR_S` (1.0)".
