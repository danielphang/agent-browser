Loop 5 merged 38 of its 46 issues, left 7 open and abandoned 1. Main is at `8118f244`, and the unit suite passes with 1192 tests.

## What I need from you

You decide one proposal, L6-P2. It lets a PR merge over a blocking finding when its difference from main is fail-safe. It is advisory only, and the reviewer said yes, narrowly. I have not applied it.

Three draft PRs stopped on side cases this rule would cover. The suggested test asks whether the PR matches main on these points:

- same exit code
- same element pressed, or none
- same value and URL

If all three match, only the time or the refusal wording differs. Against that test:

- PR #234 passes.
- PR #406 fails.
- PR #255 passes only if you accept 6–8 wheel events before a refusal.

## One gap in the merged work

None of the 38 merged PRs exercised the focus checks. The follow-up issue needs one unlocked `t_abx.py` run on main (#453).

## Lane A2 trial (L6-P1)

Three of the five measures failed:

- 2.36 h per attempt (loop 4: 2.02–2.10 h)
- 32 flake comments
- one Chrome left on 9335

None of these traces to A2. An independent Fable reviewer recommends keeping A2 for loop 6.

## Left open (7)

- Ready, waiting on a verifier ruling: #279 (PR #302). Main moved, and the merge renumbers a check index (GK5-1).
- Drafts, each held by a blocking finding:
  - #180 (PR #255, RVV1-1)
  - #171 (PR #234, RV4-1)
  - #165 (PR #208, R4-B1)
  - #311 (PR #406, R311-r2-1)
  - #355 (PR #433, R355-r2-1)
  - #72 (PR #91, G5-1)

## Abandoned (1)

The draft for #327 (PR #427) hit the verify cap with a blocking finding (V327R3-1). `POSTMORTEM.md` in the evidence folder covers it.

## Merged (38)

#345 #346 #350 #235 #175 #273 #146 #17 #181 #312 #336 #334 #228 #309 #301 #348 #351 #353 #354 #349 #347 #270 #271 #307 #209 #140 #364 #363 #360 #358 #362 #359 #356 #357 #361 #201 #197 #313

Five of these merged with a follow-up issue: #350 #336 #309 #362 #357.

No commands were refused.
