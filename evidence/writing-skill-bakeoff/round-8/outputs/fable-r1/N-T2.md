## Review of the first proposal

The first proposal's verdict, measurements, and rejections hold up, along with five of its mechanisms. Keep those. Six things should change, the largest being which runner comes first.

### Keep

- **The verdict: inside right, outside wrong.** All three independent sources reached it.
- **The measurements:** lanes 45 vs 6, the 103 h call, the false "completed", and the capped bug at `burn-down.js:127`. I re-checked them. The run record shows 39 merged, 12 left-open, 1 merge-refused and 1 blocked.
- **Five mechanisms:**
  - `outcome.json` before merge
  - the planner table
  - the idempotency rules
  - deleting the wrap-up agent
  - batches bounded by count
- **The rejections:** agent teams, cloud routines, `/loop` and a daemon. The docs check supports each one.

### Revise

- **The runner.** The proposal treated the headless runner as the goal and interactive shifts as the start. The docs reverse that for limits: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.
- **Less record.** Five event kinds become two. Phase and shift-start can be derived from artifacts that already exist.
- **Owed decisions.** These move from `handoff.open_decisions` to inbox issues. That gives them one home, and one you can read.
- **Done means merged.** The ledger PR closes the loop issue.
- **Budget and intake.** These move from optional extras to charter fields.
- **A correction on AGENTS.md.** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.
