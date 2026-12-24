Loop 5 closed 38 of its 46 issues by merging them. Seven are left open and one is abandoned. I need one decision from you, on a proposed merge rule (L6-P2, below).

Main is at `8118f244` and the unit suite passes 1192 tests. No commands were refused.

## What is still outstanding

- The 38 merged PRs did not exercise their focus checks. Closing that gap takes one unlocked `t_abx.py` run on main (#453).
- Five of the merged issues have a follow-up issue: #350, #336, #309, #362 and #357.
- One open PR is ready, and it needs a verifier ruling (GK5-1) before it merges. Main moved, so the merge renumbers a check index. This is PR #302 for issue #279.
- Six open PRs are drafts, each stopped by one blocking finding:
  - PR #255 for issue #180: RVV1-1
  - PR #234 for issue #171: RV4-1
  - PR #208 for issue #165: R4-B1
  - PR #406 for issue #311: R311-r2-1
  - PR #433 for issue #355: R355-r2-1
  - PR #91 for issue #72: G5-1
- The abandoned issue reached the verify cap with a blocking finding still open (V327R3-1). It is issue #327, draft PR #427. `POSTMORTEM.md` is in the evidence folder.

## Your decision: merging over a fail-safe blocking finding (L6-P2)

The proposal lets a PR merge over a blocking finding when its difference from main is fail-safe. It is advisory only and has not been applied. The reviewer says yes, narrowly.

The suggested test is that the PR and main give the same exit code, the same element or none pressed, and the same value and URL. Only time or refusal wording may then differ.

Three draft PRs stopped on side cases, and the test sorts them this way:

- PR #234 passes.
- PR #406 fails.
- PR #255 depends on accepting 6-8 wheel events before a refusal.

## Lane A2 trial (L6-P1)

Three of the five measures failed, and none of the three traces to A2. The independent Fable reviewer says to keep A2 for loop 6.

- Time per attempt was 2.36 h. Loop 4 was 2.02-2.10.
- There were 32 flake comments.
- One Chrome was left on 9335.
