## Review of the first proposal

Keep the first proposal's verdict, its measurements, most of its design and its rejections. Revise six parts.

### Holds up (keep)

- The verdict holds: inside right, outside wrong. All three independent sources reached it.
- The measurements hold: lanes 45 vs 6, the 103 h call, the false "completed" and the capped bug at `burn-down.js:127`. I re-checked them. The run record shows 39 merged, 12 left-open, 1 merge-refused and 1 blocked.
- Five design parts hold: `outcome.json` before merge, the planner table, the idempotency rules, deleting the wrap-up agent, and batches bounded by count.
- The rejections hold: agent teams, cloud routines, `/loop` and a daemon. The docs check supports each one.

### Change (revise)

- Revise the runner. The proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs reverse that order: interactive pauses and headless fails. The proposal also missed the 10-minute `-p` wait cap.
- Record less. Five event kinds become two. Phase and shift-start can be derived from artifacts that exist.
- Move owed decisions from `handoff.open_decisions` to inbox issues. They then have one home, and you can read it.
- Define done as merged. The ledger PR closes the loop issue.
- Make budget and intake charter fields. The proposal had them as optional extras.
- Correct one claim. The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.
