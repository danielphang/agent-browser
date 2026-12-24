# Short orchestrator sessions over a record in GitHub and git

Keep the per-issue pipeline. Replace the ten-day orchestrator conversation and the 103-hour workflow call with short orchestrator sessions. Each session boots from GitHub, does one batch or one loop step, writes what it did, and stops.

## Verdict: the pipeline is right, the shape around it is wrong

### Keep: the load-bearing parts

- One issue, one branch, one PR. The stages run coder → verifier rounds → reviewer rounds → gatekeeper, each a fresh agent.
- The per-round `verdict.json`, `gate.py`, the severity rules and the merge rule.

Of the 12 PRs left open in loop 4, 5 were correct refusals on blocking findings. The pipeline did its job.

### Change: what the shape caused

- Pending decisions lived in one conversation and a temp folder. Compaction reduced them to a summary.
- All bookkeeping ran in one agent at the end of a 103 h call, so the usage limit erased it.
- Workflow resume works only in the session that launched it. A crash loses the plan.
- A loop has no checkpoint inside it. 5.2 h were spent in loop 2 before anyone looked.

The rule: GitHub and git are the record. Conversations and local folders are caches. A boot never needs a conversation to be correct.

### To recover, a session re-plans

A session recovers by re-planning. It resumes nothing.

A script (`factory.py plan`) turns what GitHub and the branches show into the kinds the burn-down already understands. This works from any session, so a crash mid-batch costs at most the in-flight issues. Those issues pick up at the stage they reached.

The hand-off is a convenience. Nothing depends on it. Every earlier step posts its own event. When a session dies without a hand-off, the next boot needs a reconcile pass and loses no information.
