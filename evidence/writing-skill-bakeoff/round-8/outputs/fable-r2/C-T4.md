Loop 5 ended with 38 of 46 issues merged, 7 left open and 1 abandoned. I need one decision from you: whether a PR may merge over a blocking finding when its difference from main is fail-safe (L6-P2).

## Your decision

The rule is advisory only and is not applied. The reviewer said yes, narrowly. Three draft PRs stopped on side cases (#234, #255, #406).

The suggested test allows a merge when the exit code is the same, the same element or none is pressed, and the value and URL are the same. Only time or refusal wording then differs. Under that test:

- One PR passes (#234).
- One PR fails (#406).
- One PR depends on accepting 6-8 wheel events before a refusal (#255).

## Results

- Main is at `8118f244` after the loop, and the unit suite shows 1192 passed.
- Five of the 38 merged issues carry a follow-up issue (#350, #336, #309, #362, #357).
- Focus checks were not exercised in any of the 38 merged PRs. Covering that takes one unlocked `t_abx.py` run on main (#453). The notes do not say who runs it.
- No commands were refused.

The full per-issue table is in `evidence/INDEX.md`, section "Burn-down loop 5".

## Left open (7)

One PR is ready (issue #279, PR #302). Main moved, and the merge renumbers a check index. It needs a verifier ruling (GK5-1).

Six PRs are drafts, each with a blocking finding:

- Issue #180, PR #255 (RVV1-1)
- Issue #171, PR #234 (RV4-1)
- Issue #165, PR #208 (R4-B1)
- Issue #311, PR #406 (R311-r2-1)
- Issue #355, PR #433 (R355-r2-1)
- Issue #72, PR #91 (G5-1)

## Abandoned (1)

One draft PR hit the verify cap with a blocking finding still open (issue #327, PR #427, finding V327R3-1). `POSTMORTEM.md` is in the evidence folder.

## Lane A2 trial

Three of the five measures failed in the trial (L6-P1):

- Time per attempt was 2.36 h. Loop 4 was 2.02-2.10.
- There were 32 flake comments.
- One Chrome was left on 9335.

None of the three traces to A2. The independent Fable reviewer recommends keeping A2 for loop 6.
