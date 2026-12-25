# Short shifts over a durable record

Keep the per-issue pipeline. Replace the ten-day orchestrator conversation and the 103-hour workflow call with short orchestrator sessions. Each session boots from GitHub, does one batch or one loop step, writes what it did, and stops.

## Verdict: keep the pipeline, change the shape around it

### Keep

These parts are load-bearing:

- One issue, one branch, one PR. Each issue goes coder → verifier rounds → reviewer rounds → gatekeeper, and each stage is a fresh agent.
- `verdict.json` per round, `gate.py`, the severity rules and the merge rule.

The pipeline did its job. In loop 4, 12 PRs stayed open, and 5 of them were correct refusals on blocking findings.

### Change

The shape of the run caused these problems:

- Pending decisions lived in one conversation and a temp folder. Compaction reduced them to a summary.
- All bookkeeping ran in one agent at the end of a 103 h call, so the usage limit erased it.
- Workflow resume works only in the session that launched it. A crash loses the plan.
- Nothing checkpoints inside a loop. Loop 2 burned 5.2 h before anyone looked.

The rule: GitHub and git are the record, and conversations and local folders are caches. A boot never needs a conversation to be correct.

### Recovery re-plans from the record

A crash mid-batch costs at most the in-flight issues, and those pick up at the stage they reached. A script (`factory.py plan`) turns what GitHub and the branches show into the kinds the burn-down already understands. The script works from any session.

Nothing depends on the hand-off. Every earlier step posts its own event. When a session dies without a hand-off, the next boot runs a reconcile pass and loses no information.
