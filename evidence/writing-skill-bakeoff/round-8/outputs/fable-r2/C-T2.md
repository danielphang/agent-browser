## Review of the first proposal

The first proposal's verdict, measurements, core mechanisms and rejections hold up. Six parts need revising.

### Holds up (keep)

- The verdict holds: inside right, outside wrong. All three independent sources reached it.
- The measurements hold: lanes 45 vs 6, the 103 h call, the false "completed", and the capped bug at `burn-down.js:127`. I re-checked them. The run record shows 39 merged, 12 left-open, 1 merge-refused and 1 blocked.
- Keep these mechanisms: `outcome.json` before merge, the planner table, the idempotency rules, deleting the wrap-up agent, and batches bounded by count.
- Keep the rejections of agent teams, cloud routines, `/loop` and a daemon. The docs check supports each one.

### Change (revise)

- The proposal treated the headless runner as the goal and interactive shifts as the start. The docs reverse that for limits: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.
- Record less. Five event kinds become two. Phase and shift-start can be derived from artifacts that exist.
- Owed decisions move from `handoff.open_decisions` to inbox issues. That gives them one home, which you can read.
- Done means merged. The ledger PR closes the loop issue.
- Budget and intake move from optional extras to charter fields.
- Correct one claim. The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.
