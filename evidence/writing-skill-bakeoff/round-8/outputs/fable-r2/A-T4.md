Loop 5 ended with 38 of 46 issues merged, 7 left open and 1 abandoned. I need one decision from you, on a proposed merge rule.

After the loop, main is at `8118f244` and the unit suite passes 1192 tests. No commands were refused.

## Your decision

The proposed rule lets a PR merge over a blocking finding when the difference from main is fail-safe (L6-P2). It is advisory only, and the reviewer said yes, narrowly. It has not been applied, because the decision is yours.

Three draft PRs stopped on side cases (#234, #255, #406). The suggested test for "fail-safe" is: same exit code, same element or none pressed, same value and URL, so only time or refusal wording differs.

- #234 passes the test.
- #406 fails it.
- #255 depends on accepting 6-8 wheel events before a refusal.

## Focus checks

Focus checks were not exercised in the 38 merged PRs. That gap needs one unlocked `t_abx.py` run on main (#453).

## Left open (7)

One PR is ready (issue #279, PR #302). Main moved and the merge renumbers a check index, so it needs a verifier ruling (GK5-1).

Six are draft PRs, each stopped by a blocking finding:

- Issue #180, PR #255, finding RVV1-1
- Issue #171, PR #234, finding RV4-1
- Issue #165, PR #208, finding R4-B1
- Issue #311, PR #406, finding R311-r2-1
- Issue #355, PR #433, finding R355-r2-1
- Issue #72, PR #91, finding G5-1

## Abandoned (1)

One draft PR hit the verify cap with a blocking finding still open (issue #327, PR #427, finding V327R3-1). `POSTMORTEM.md` is in the evidence folder.

## Lane A2 trial

Three of the five measures failed in the lane A2 trial (L6-P1):

- Time per attempt was 2.36 h. Loop 4 was 2.02-2.10.
- There were 32 flake comments.
- One Chrome was left on 9335.

None of the three traces to A2. The independent Fable reviewer says to keep A2 for loop 6.

## Merged (38)

Five merged with a follow-up issue: #350 #336 #309 #362 #357.

The full list: #345 #346 #350 #235 #175 #273 #146 #17 #181 #312 #336 #334 #228 #309 #301 #348 #351 #353 #354 #349 #347 #270 #271 #307 #209 #140 #364 #363 #360 #358 #362 #359 #356 #357 #361 #201 #197 #313

## Sources

The counts come from the 46-row table under "Burn-down loop 5" in `evidence/INDEX.md` and from `git log` on main. The A2 and merge-rule rows (L6-P1, L6-P2) are in the "Automated decisions" table in `INDEX.md`. `DECISIONS.md` has no hits for L6-P1.
