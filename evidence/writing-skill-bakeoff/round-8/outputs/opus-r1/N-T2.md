## Review of the first proposal

Most of the first proposal stands. The core verdict and the measurements behind it hold, and so do most of its mechanisms. Six points need revising, and one of those is a factual correction.

### Keep as written

- **The verdict: inside right, outside wrong.** All three independent sources reached the same conclusion.
- **The measurements.** These are lanes 45 vs 6, the 103 h call, the false "completed", and the capped bug at `burn-down.js:127`. I re-checked them. The run record shows 39 merged, 12 left-open, 1 merge-refused and 1 blocked.
- **The mechanisms:**
  - `outcome.json` written before merge
  - the planner table
  - the idempotency rules
  - deleting the wrap-up agent
  - batches bounded by count
- **The rejected alternatives:** agent teams, cloud routines, `/loop` and a daemon. The docs check supports rejecting each one.

### Revise

- **The runner.** The proposal treated the headless runner as the goal and interactive shifts as the starting point. On limits, the docs point the other way: an interactive session pauses, while a headless one fails. The proposal also missed the 10-minute wait cap on `-p`.
- **Record less.** Cut the five event kinds to two. Phase and shift-start can be derived from artifacts that already exist.
- **Owed decisions.** Move these from `handoff.open_decisions` to inbox issues. That gives them one home, and it is one you can read.
- **Done means merged.** The ledger PR closes the loop issue.
- **Budget and intake.** Make these charter fields instead of optional extras.
- **Correction: compaction.** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook has to carry that job.
