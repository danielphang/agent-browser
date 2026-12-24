## Review of the first proposal

Keep the first proposal's verdict, measurements, core mechanisms and rejections. Revise six parts.

### Holds up (keep)

- The verdict holds: inside right, outside wrong. All three independent sources reached it.
- The measurements hold: lanes 45 vs 6, the 103 h call, the false "completed", and the capped bug at `burn-down.js:127`. I re-checked them. The run record shows 39 merged, 12 left open, 1 merge refused and 1 blocked.
- These mechanisms hold: `outcome.json` before merge, the planner table, the idempotency rules, deleting the wrap-up agent, and batches bounded by count.
- The proposal rejected agent teams, cloud routines, `/loop` and a daemon. The docs check supports each rejection.

### Change (revise)

- Revise the runner. The proposal treated interactive shifts as the start and the headless runner as the goal. For limits, the docs reverse that order: interactive pauses, and headless fails. The proposal also missed the 10-minute `-p` wait cap.
- Record less. Cut the five event kinds to two. Phase and shift-start can be derived from artifacts that exist.
- Move owed decisions from `handoff.open_decisions` to inbox issues. That gives them one home, which you can read.
- Define done as merged. The ledger PR closes the loop issue.
- Make budget and intake charter fields. The proposal listed them as optional extras.
- Correct one claim. The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.
