# Short shifts over a durable record

This proposal keeps the per-issue pipeline and changes how the orchestrator runs. Short orchestrator sessions replace the ten-day orchestrator conversation and the 103-hour workflow call. Each session boots from GitHub, does one batch or one loop step, writes what it did, and stops.

## Verdict: the inside is right, the outside is wrong

### Keep (load-bearing)

- Each issue gets one branch and one PR. Work runs coder → verifier rounds → reviewer rounds → gatekeeper, and each step is a fresh agent.
- Each round writes its own `verdict.json`. Keep `gate.py`, the severity rules and the merge rule.

The pipeline did its job. Loop 4 left 12 PRs open, and 5 of them were correct refusals on blocking findings.

### Change (caused by the shape)

- Pending decisions lived in one conversation and a temp folder. Compaction reduced them to a summary.
- One agent ran all bookkeeping at the end of a 103 h call, so the usage limit erased it.
- Workflow resume works only in the session that launched it. A crash loses the plan.
- A loop has no checkpoint inside it. Loop 2 burned 5.2 h before anyone looked.

The rule: GitHub and git are the record. Conversations and local folders are caches. A boot never needs a conversation to be correct.

### Recovery is re-planning

Recovery does not try to resume. A script (`factory.py plan`) turns what GitHub and the branches show into the kinds the burn-down already understands. The script works from any session, so a crash mid-batch costs at most the in-flight issues. Those issues pick up at the stage they reached.

The hand-off is a convenience. Nothing depends on it. Every earlier step posts its own event. When a session dies without a hand-off, the next boot runs a reconcile pass and no information is lost.
