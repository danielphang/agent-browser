Closes #18

# #18: skill guidance for scheduled and looped runs (TELLS D8)

## What changed (docs only, no abx code, no test, no CDP method)
- `skills/browser/SKILL.md`: a new **Recurring checks** section. It covers five rules:
  - Jitter each start by minutes: never `:00`/`:30` or an exact interval. Prefer `/loop` with no interval.
  - Run no more often than every 15-30 min per site.
  - Back off (x1.5, up to about 2 h) when nothing changes. If the user named an interval, keep it (jittered) and don't back off.
  - Pause 23:00-07:00 unless the user asked for overnight checks.
  - Stop once the goal is met.
- `README.md`: the schedule example no longer uses a fixed `/loop 30m`. It points at the skill's rules and lists only the rules that also apply to a named interval.
- `TELLS.md` D8 status: covered by skill guidance only.
- `DECISIONS.md`: a new entry, "Scheduled runs (D8) are handled by skill guidance". abx-side periodic detection is deferred to #28.

## Proof
All paths are relative to `evidence/issues/18-loop-jitter-guidance/`.

| check | result | evidence file |
|---|---|---|
| Before: with origin/main SKILL.md, a naive agent asked to check every 30 min plans 49 checks at fixed :10/:40, through the night | pass (tell reproduced) | r1-verifier/naive-main.txt |
| After: with the branch SKILL.md, the first wording gave 11 jittered checks, none 22:17-07:09, citing "Recurring checks" | pass | r1-verifier/naive-branch.txt |
| After the R1 fix, "every 30 minutes": 2 independent runs keep ~30 min jittered gaps (max 37-39 min), 0 checks 23-07, 0 on :00/:30 | pass | rf1-verifier/gaps.txt, rf1-verifier/naive-branch-run1.txt |
| After the R1 fix, the user asks for overnight checks: the agent checks overnight (16 checks 23-07) and still jitters | pass | rf1-verifier/gaps.txt, rf1-verifier/naive-branch-overnight-run1.txt |
| The coder's first R1 wording made agents drop the overnight pause, so it was rejected | pass | rf1-coder/attempt1/naive-branch-run1.txt |
| README no longer lists back-off among the rules that "apply either way" (R2-1) | pass | rf2-verifier/doc-consistency.txt |
| `/loop` with no interval is paced by the model (grounds the advice) | pass | r1-verifier/claude-code-skill-descriptions.txt |
| No test changed, and nothing under abx/ or stealth-check/ changed | pass | r1-verifier/diff-scope.txt, r3-review/pr-diff.txt |
| Unit suite on the last reviewed head (109 passed) | pass | r3-review/unit.txt |
| Unit suite on the branch rebased onto origin/main | pass | rebased-tests.txt |
| Gates for every verdict (the last verifier and the last reviewer both pass; r2-review failed and was fixed in rf2) | pass | gates.txt |

## Unproven / not-exercised
- Integration test `stealth-check/t_abx.py`: not run, because another lane uses its ports. abx code is unchanged.
- A real recurring run on a site with the agent Chrome: no real sites in this loop. The naive-agent runs plan schedules and execute none.
- abx warning or refusing on periodic runs (the issue's "consider"): not implemented, filed as #28.

## Deferred should-fix / nits
- No should-fix is left open. R1 was fixed in rf1 and R2-1 in rf2.
- Nit R3-2: "No more often than every 15-30 minutes" reads as a range where a floor is meant. No harm was seen: the minimum gaps were 21-25 min.
- Nit R3-3: README's "apply either way" could read as if jitter applies even when the user passes a fixed `/loop 30m`.
- A problem older than this PR: README says "use `/loop` or `/schedule`" across conversations, but `/schedule` runs a cloud agent that cannot reach the local Chrome. Filed as #29.

## Decisions made without you
- The issue's abx-side periodic detection is out of scope. It needs history kept across runs and a warn-vs-refuse decision, so it is filed as #28 and DECISIONS.md cites it.
- An interval the user names is kept (jittered) instead of being backed off. The overnight pause still applies unless the user asked for overnight checks.
- Docs-only tier, with no tests-first commit: there is no failing test for prose. The proof is the naive-agent before/after runs.
- The proposed follow-up issues were deduplicated: five proposals became two (#28 and #29).
