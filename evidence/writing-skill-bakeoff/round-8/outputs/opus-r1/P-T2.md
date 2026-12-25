## Review of the first proposal

Keep most of the first proposal. Revise six parts: the runner, the event record, where owed decisions live, the definition of done, budget and intake, and one factual correction about AGENTS.md.

### Keep

- **The verdict:** inside right, outside wrong. All three independent sources reached it.
- **Its measurements:** lanes 45 vs 6, the 103 h call, the false "completed", and the capped bug at `burn-down.js:127`. I re-checked them. The run record shows 39 merged, 12 left-open, 1 merge-refused and 1 blocked.
- **These design pieces:** writing `outcome.json` before merge, the planner table, the idempotency rules, deleting the wrap-up agent, and bounding batches by count.
- **The rejected alternatives:** agent teams, cloud routines, `/loop` and a daemon. The docs check supports rejecting each one.

### Revise

- **The runner.** The proposal made the headless runner the goal and interactive shifts the starting point. For limits, the docs point the other way: an interactive session pauses at a limit, and a headless run fails. The proposal also missed the 10-minute wait cap on `-p`.
- **The event record.** Cut the five event kinds to two. Phase and shift-start can be derived from artifacts that already exist.
- **Owed decisions.** Move them from `handoff.open_decisions` to inbox issues, so they have one home that you can read.
- **Done means merged.** The ledger PR closes the loop issue.
- **Budget and intake.** Make them charter fields instead of optional extras.
- **Correction on AGENTS.md.** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md as re-read, so the hook has to carry that job.
