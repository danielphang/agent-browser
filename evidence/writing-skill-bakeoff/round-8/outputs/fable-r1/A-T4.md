Loop 5 ended with 38 of 46 issues merged, 7 left open and 1 abandoned. I need one thing from you: a decision on a proposed merge rule (L6-P2).

## Your decision

The proposed rule lets a PR merge over a blocking finding when the difference from main is fail-safe. It is advisory only and is not applied. The reviewer says yes, narrowly.

The suggested test is: same exit code, same element or none pressed, same value and URL, so only time or refusal wording differs.

Three draft PRs stopped on side cases (#234, #255, #406):

- One passes the test (PR #234).
- One fails it (PR #406).
- One depends on accepting 6-8 wheel events before a refusal (PR #255).

## Where main stands

- Main is at `8118f244` after the loop, and the unit suite passes 1192 tests.
- 5 of the 38 merges carry a follow-up issue (#350, #336, #309, #362, #357).
- The 38 merged PRs did not exercise the focus checks. The issue for this needs one unlocked `t_abx.py` run on main (#453).
- No commands were refused.

## Left open (7)

One PR is ready (issue #279, PR #302). Main moved and the merge renumbers a check index, so it needs a verifier ruling (GK5-1).

Six PRs are drafts, each with a blocking finding:

- Issue #180, PR #255, finding RVV1-1
- Issue #171, PR #234, finding RV4-1
- Issue #165, PR #208, finding R4-B1
- Issue #311, PR #406, finding R311-r2-1
- Issue #355, PR #433, finding R355-r2-1
- Issue #72, PR #91, finding G5-1

## Abandoned (1)

One draft PR reached the verify cap with a blocking finding (issue #327, PR #427, finding V327R3-1). `POSTMORTEM.md` is in the evidence folder.

## Lane A2 trial

Three of the five measures failed (L6-P1):

- Time per attempt was 2.36 h. Loop 4 was 2.02-2.10.
- There were 32 flake comments.
- One Chrome was left on 9335.

None of the three traces to A2. The independent Fable reviewer says to keep A2 for loop 6.

## Sources

The counts come from the 46-row table under "Burn-down loop 5" in `evidence/INDEX.md`: 33 merged, 5 merged with follow-up, 6 left open draft, 1 left open ready, 1 abandoned. The A2 numbers come from rows L6-P1 and L6-P2 of the "Automated decisions" table in the same file. `DECISIONS.md` has no hits for L6-P1. The notes are dated 2026-12-23.

## Merged issues (38)

#345 #346 #350 #235 #175 #273 #146 #17 #181 #312 #336 #334 #228 #309 #301 #348 #351 #353 #354 #349 #347 #270 #271 #307 #209 #140 #364 #363 #360 #358 #362 #359 #356 #357 #361 #201 #197 #313
