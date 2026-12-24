Loop 5 is done: 38 of 46 issues merged, 7 are left open and 1 was abandoned. Main is at 8118f244, and the unit suite passes with 1192 tests. No commands were refused.

From you, I need a decision on the fail-safe merge proposal (L6-P2). Details are below.

One check is also still owed. None of the 38 merged PRs exercised the focus checks. Covering them takes one unlocked `t_abx.py` run on main (#453).

## Fail-safe merge proposal (L6-P2)

The proposal lets a PR merge over a blocking finding when its difference from main is fail-safe. It is advisory only. The reviewer said yes, narrowly. I have not applied it, because you decide.

Three draft PRs stopped on side cases: #234, #255 and #406.

The suggested test requires:

- the same exit code
- the same element pressed, or none
- the same value and URL

Only time or refusal wording may differ. Against that test:

- #234 passes.
- #406 does not.
- #255 depends on whether you accept 6-8 wheel events before a refusal.

## Lane A2 trial (L6-P1)

Three of the five measures failed:

- Each attempt took 2.36 h. Loop 4 took 2.02-2.10 h.
- There were 32 flake comments.
- One Chrome was left on 9335.

None of these traces to A2. An independent Fable reviewer recommends keeping A2 for loop 6.

## Left open (7)

One PR is ready. Main moved, and the merge renumbers a check index, so it needs a verifier ruling:

- #279, PR #302 (GK5-1)

Six are drafts, each stopped by a blocking finding:

- #180, PR #255 (RVV1-1)
- #171, PR #234 (RV4-1)
- #165, PR #208 (R4-B1)
- #311, PR #406 (R311-r2-1)
- #355, PR #433 (R355-r2-1)
- #72, PR #91 (G5-1)

## Abandoned (1)

One draft stopped at the verify cap with a blocking finding: #327, PR #427 (V327R3-1). The postmortem is `POSTMORTEM.md` in the evidence folder.

## Merged (38)

#345 #346 #350 #235 #175 #273 #146 #17 #181 #312 #336 #334 #228 #309 #301 #348 #351 #353 #354 #349 #347 #270 #271 #307 #209 #140 #364 #363 #360 #358 #362 #359 #356 #357 #361 #201 #197 #313

Five of these merged with a follow-up issue: #350 #336 #309 #362 #357.

These numbers come from the "Burn-down loop 5" table in `evidence/INDEX.md`. The A2 and L6-P2 figures come from its "Automated decisions" table.
