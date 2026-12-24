## Review of the first proposal

Keep the first proposal's verdict, its measurements, most of its mechanics, and its rejections. Revise six points, listed under "Change".

### Keep

- **The verdict:** inside right, outside wrong. All three independent sources reached it.
- **The measurements:** lanes 45 vs 6, the 103 h call, the false "completed", and the capped bug at `burn-down.js:127`. I re-checked them. The run record shows 39 merged, 12 left-open, 1 merge-refused and 1 blocked.
- **The mechanics:** `outcome.json` before merge, the planner table, the idempotency rules, deleting the wrap-up agent, and batches bounded by count.
- **The rejections:** agent teams, cloud routines, `/loop` and a daemon. The docs check supports each rejection.

### Change

- **The runner.** The proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs reverse that order: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.
- **Less record.** Five event kinds become two. Phase and shift-start can be derived from artifacts that exist.
- **Owed decisions.** These move from `handoff.open_decisions` to inbox issues. That gives them one home, which you can read.
- **Done means merged.** The ledger PR closes the loop issue.
- **Budget and intake.** These move from optional extras to charter fields.
- **Correction.** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.
