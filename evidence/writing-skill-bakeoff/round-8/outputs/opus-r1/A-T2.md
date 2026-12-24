## Review of the first proposal

Keep the first proposal's verdict, measurements, core design parts and rejections. Revise its runner plan, record, decision handling, definition of done and charter, and correct one claim about compaction.

### Keep

- The verdict holds: the inside is right and the outside is wrong. All three independent sources reached it.
- The measurements hold, and I re-checked them: lanes 45 vs 6, the 103 h call, the false "completed", and the capped bug at `burn-down.js:127`. The run record shows 39 merged, 12 left-open, 1 merge-refused and 1 blocked.
- These design parts hold: `outcome.json` before merge, the planner table, the idempotency rules, deleting the wrap-up agent, and batches bounded by count.
- The rejections hold. The proposal rejected agent teams, cloud routines, `/loop` and a daemon, and the docs check supports each one.

### Revise

- Reverse the runner plan for limits. The proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs show the reverse: interactive pauses and headless fails. The proposal also missed the 10-minute `-p` wait cap.
- Record less. Five event kinds become two. Phase and shift-start can be derived from artifacts that exist.
- Move owed decisions from `handoff.open_decisions` to inbox issues. That gives them one home, which you can read.
- Count work as done when it merges. The ledger PR closes the loop issue.
- Make budget and intake charter fields. The proposal treated them as optional extras.
- Correct the claim about compaction. The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.
