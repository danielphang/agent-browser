## Review of the first proposal

### Keep

- The verdict holds: the inside is right and the outside is wrong. All three independent sources reached it.
- The measurements hold: lanes 45 vs 6, the 103 h call, the false "completed", and the capped bug at `burn-down.js:127`. I re-checked them. The run record shows 39 merged, 12 left-open, 1 merge-refused and 1 blocked.
- Keep writing `outcome.json` before merge, the planner table, the idempotency rules, deleting the wrap-up agent, and batches bounded by count.
- Keep the rejection of agent teams, cloud routines, `/loop` and a daemon. The docs check supports each rejection.

### Revise

- Revise the runner plan. The proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs reverse that order: interactive pauses and headless fails. The proposal also missed the 10-minute `-p` wait cap.
- Record less. Five event kinds become two. Phase and shift-start can be derived from artifacts that exist.
- Move owed decisions from `handoff.open_decisions` to inbox issues. They then have one home, which you can read.
- Count work as done only when it is merged. The ledger PR closes the loop issue.
- Move budget and intake from optional extras to charter fields.
- Correct one claim. The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.
