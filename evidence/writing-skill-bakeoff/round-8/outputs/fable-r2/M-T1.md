# Short orchestrator sessions over a record in GitHub and git

Keep the per-issue pipeline. Replace the ten-day orchestrator conversation and the 103-hour workflow call with short orchestrator sessions. Each session boots from GitHub, does one batch or one loop step, writes what it did, and stops.

## Verdict: the per-issue pipeline is right, and the shape around it is wrong

### Keep (load-bearing)

- One issue, one branch, one PR. The stages run in order: coder, verifier rounds, reviewer rounds, gatekeeper. Each stage is a fresh agent.
- `verdict.json` per round, `gate.py`, the severity rules and the merge rule.

Loop 4 left 12 PRs open. 5 of them were correct refusals on blocking findings. The pipeline did its job.

### Change (caused by the shape)

- Pending decisions lived in one conversation and a temp folder. Compaction reduced them to a summary.
- All bookkeeping ran in one agent at the end of a 103 h call, so the usage limit erased it.
- Workflow resume works only in the session that launched it. A crash loses the plan.
- A loop has no checkpoint inside it. Loop 2 burned 5.2 h before anyone looked.

The rule: GitHub and git are the record, and conversations and local folders are caches. A boot never needs a conversation to be correct.

### Recovery re-plans

To recover, a session re-plans from GitHub and the branches. The proposal does not use resume for recovery.

A script (`factory.py plan`) turns what GitHub and the branches show into the kinds the burn-down already understands. The script works from any session, so a crash mid-batch costs at most the in-flight issues. Those issues pick up at the stage they reached.

The hand-off is a convenience. Nothing depends on it. Every earlier step posts its own event, so a session that dies without a hand-off costs the next boot a reconcile pass. No information is lost.
