**Loop 5 finished: 38 merged, 7 left open, 1 abandoned (46 issues).** Main is at `8118f244` with 1192 unit tests passing.

**What I need from you:** a decision on **L6-P2** (details below).

**Also outstanding:**
- **#453:** none of the 38 merged PRs exercised the focus checks, so #453 needs one unlocked `t_abx.py` run on main.
- **#279:** PR #302 is ready, but main has moved and the merge renumbers a check index. It needs a verifier ruling (GK5-1).

### L6-P2: your call

The proposal is to let a PR merge over a blocking finding when its difference from main is fail-safe. The reviewer's advice was "yes, narrowly." It's advisory only and I haven't applied it.

The suggested test is that both versions give:
- the same exit code
- the same element pressed, or none
- the same value and URL

That leaves only timing or refusal wording different.

Against the three PRs that stopped on side cases:
- **#234:** passes
- **#406:** fails
- **#255:** passes only if we accept 6–8 wheel events before a refusal

### Left open (7)
- #279: PR #302 ready, waiting on GK5-1 (above)
- #180: PR #255 draft, blocked by RVV1-1
- #171: PR #234 draft, blocked by RV4-1
- #165: PR #208 draft, blocked by R4-B1
- #311: PR #406 draft, blocked by R311-r2-1
- #355: PR #433 draft, blocked by R355-r2-1
- #72: PR #91 draft, blocked by G5-1

### Abandoned (1)
- #327: PR #427 draft, blocked by V327R3-1 at the verify cap. `POSTMORTEM.md` is in the evidence folder.

### Merged with a follow-up issue
Five of the 38 merges have follow-ups: #350, #336, #309, #362, #357.

### Lane A2 trial (L6-P1)
Three of the five measures failed:
- 2.36 h per attempt (loop 4: 2.02–2.10)
- 32 flake comments
- one Chrome left running on 9335

None of these traces to A2. The independent Fable reviewer recommends keeping A2 for loop 6.

No commands were refused.
