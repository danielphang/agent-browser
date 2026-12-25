**Loop 5 finished with 38 of 46 issues merged, 7 left open, and 1 abandoned.** Main is at `8118f244`, and 1192 unit tests pass.

**What I need from you:** a decision on L6-P2 (details below).

**Still open:**
- None of the 38 merged PRs exercised the focus checks. #453 tracks this and needs one unlocked `t_abx.py` run on main.
- #279 (PR #302) is ready. Main has moved since, and merging renumbers a check index, so it needs a verifier ruling (GK5-1).

**L6-P2: merging over a fail-safe blocking finding**

The proposal: let a PR merge over a blocking finding when its difference from main is fail-safe. It is advisory only and has not been applied. The independent reviewer said yes, narrowly.

Three PRs stopped on side cases: #234, #255 and #406. The suggested test is that the PR and main give the same exit code, press the same element or none, and leave the same value and URL, so only timing or refusal wording differs.
- #234 passes the test.
- #406 fails it.
- #255 passes only if you accept 6 to 8 wheel events before a refusal.

**Lane A2 trial (L6-P1)**

Three of the five measures failed:
- 2.36 h per attempt (loop 4: 2.02 to 2.10 h)
- 32 flake comments
- one Chrome left running on port 9335

None of these traces to A2. The independent Fable reviewer recommends keeping A2 for loop 6.

**Other outcomes**
- 5 of the 38 merges have follow-up issues: #350, #336, #309, #362, #357.
- Six issues are left open with draft PRs, each held by a blocking finding: #180, #171, #165, #311, #355, #72.
- #327 was abandoned at the verify cap with a blocking finding still open. `POSTMORTEM.md` is in the evidence folder.
- No commands were refused.
