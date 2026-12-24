# Short shifts over a durable record

Keep the per-issue pipeline. Replace the ten-day orchestrator conversation and the 103-hour workflow call with short orchestrator sessions. Each session boots from GitHub, does one batch or one loop step, writes what it did, and stops.

## Verdict: the inside is right, the outside is wrong

### Keep (load-bearing)

- One issue, one branch, one PR. The stages run coder → verifier rounds → reviewer rounds → gatekeeper, and each is a fresh agent.
- `verdict.json` per round, `gate.py`, the severity rules and the merge rule.

The pipeline did its job. Of the 12 PRs left open in loop 4, 5 were correct refusals on blocking findings.

### Change (caused by the shape)

- Pending decisions lived in one conversation and a temp folder. Compaction reduced them to a summary.
- All bookkeeping ran in one agent at the end of a 103 h call, so the usage limit erased it.
- Workflow resume works only in the session that launched it, so a crash loses the plan.
- A loop has no checkpoint inside it. Loop 2 burned 5.2 h before anyone looked.

The rule: GitHub and git are the record. Conversations and local folders are caches. A boot never needs a conversation to be correct.

### Recovery is re-planning

Recovery means re-planning. Nothing is resumed.

A script (`factory.py plan`) turns what GitHub and the branches show into the kinds the burn-down already understands. The script works from any session, so a crash mid-batch costs at most the in-flight issues. Those issues pick up at the stage they reached.

The hand-off is a convenience, and nothing depends on it. Every earlier step posts its own event, so a session that dies without a hand-off costs the next boot a reconcile pass and loses no information.
