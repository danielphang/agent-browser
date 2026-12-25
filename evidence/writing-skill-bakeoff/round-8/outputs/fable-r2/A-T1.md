# Short shifts over a durable record

Keep the per-issue pipeline. Replace the ten-day orchestrator conversation and the 103-hour workflow call with short orchestrator sessions. Each session boots from GitHub, does one batch or one loop step, writes what it did, and stops.

## Verdict: the inside is right, the outside is wrong

### Keep (load-bearing)

- One issue, one branch, one PR. The stages run coder → verifier rounds → reviewer rounds → gatekeeper, and each is a fresh agent.
- `verdict.json` per round, `gate.py`, the severity rules and the merge rule.

Loop 4 left 12 PRs open, and 5 of them were correct refusals on blocking findings. The pipeline did its job.

### Change (caused by the shape)

- Pending decisions lived in one conversation and a temp folder. Compaction reduced them to a summary.
- All bookkeeping ran in one agent at the end of a 103 h call, so the usage limit erased it.
- Workflow resume works only in the session that launched it; a crash loses the plan.
- A loop has no checkpoint inside it. Loop 2 burned 5.2 h before anyone looked.

The rule: GitHub and git are the record; conversations and local folders are caches. A boot never needs a conversation to be correct.

### Recovery means re-planning

Recovery re-plans the work. Resuming is dropped as the recovery method.

A script turns what GitHub and the branches show into the kinds the burn-down already understands (`factory.py plan`). Since this works from any session, a crash mid-batch costs at most the in-flight issues, and those pick up at the stage they reached.

The hand-off is a convenience. The design does not depend on it. Every earlier step posts its own event. When a session dies without a hand-off, the next boot pays for a reconcile pass and loses no information.
