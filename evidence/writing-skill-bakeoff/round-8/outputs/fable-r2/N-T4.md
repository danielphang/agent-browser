Loop 5 closed 46 issues' worth of work: 38 merged, 7 left open, 1 abandoned. Main is at `8118f244` with 1192 unit tests passing. I need one decision from you, on L6-P2.

**Your decision: L6-P2**

The proposal is to let a PR merge over a blocking finding when its difference from main is fail-safe. It has not been applied. The reviewer's advice is yes, narrowly.

The suggested test is: same exit code, same element or none pressed, same value and URL, so that only time or refusal wording differs. Three draft PRs stopped on side cases, and the test sorts them like this:

- PR #234 passes.
- PR #406 does not pass.
- PR #255 depends on whether you accept 6-8 wheel events before a refusal.

**Not exercised**

None of the 38 merged PRs had its focus checks exercised. #453 tracks this and needs one unlocked `t_abx.py` run on main.

**Left open (7)**

- #279 (PR #302, ready): main moved and the merge renumbers a check index, so it needs a verifier ruling (GK5-1).
- Six are drafts, each with a blocking finding:
  - #180 (PR #255): RVV1-1
  - #171 (PR #234): RV4-1
  - #165 (PR #208): R4-B1
  - #311 (PR #406): R311-r2-1
  - #355 (PR #433): R355-r2-1
  - #72 (PR #91): G5-1

**Abandoned (1)**

#327 (PR #427) hit the verify cap with V327R3-1 still blocking. `POSTMORTEM.md` is in the evidence folder.

**Merged with a follow-up issue (5 of the 38)**

#350, #336, #309, #362, #357.

**Lane A2 trial (L6-P1)**

Three of the five measures failed, and none of the three traces to A2:

- 2.36 h per attempt (loop 4: 2.02-2.10)
- 32 flake comments
- one Chrome left on 9335

The independent Fable reviewer says to keep A2 for loop 6.

No commands were refused.
