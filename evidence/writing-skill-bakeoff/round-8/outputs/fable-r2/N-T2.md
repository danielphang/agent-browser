## Review of the first proposal

Most of the first proposal holds up. Its verdict, its measurements, its core mechanisms, and its rejections stay. Six things change, and one of them corrects a factual error.

### Keep

- **The verdict: inside right, outside wrong.** All three independent sources reached it.
- **The measurements.** These are lanes 45 vs 6, the 103 h call, the false "completed", and the capped bug at `burn-down.js:127`. I re-checked them. The run record shows 39 merged, 12 left-open, 1 merge-refused and 1 blocked.
- **The mechanisms.** These are `outcome.json` before merge, the planner table, the idempotency rules, deleting the wrap-up agent, and batches bounded by count.
- **The rejections.** It turned down agent teams, cloud routines, `/loop` and a daemon. The docs check supports each rejection.

### Revise

- **The runner.** The proposal treated the headless runner as the goal and interactive shifts as the start. The docs reverse that for limits: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.
- **Less record.** Five event kinds become two. Phase and shift-start can be derived from artifacts that already exist.
- **Owed decisions.** These move from `handoff.open_decisions` to inbox issues. That gives them one home, which you can read.
- **Done means merged.** The ledger PR closes the loop issue.
- **Budget and intake.** These move from optional extras to charter fields.
- **Correction.** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.
