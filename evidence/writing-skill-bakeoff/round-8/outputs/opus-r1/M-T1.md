# Short shifts over a durable record

This proposal keeps the per-issue pipeline and changes how it runs. Short orchestrator sessions replace the ten-day orchestrator conversation and the 103-hour workflow call. Each session boots from GitHub, does one batch or one loop step, writes what it did, and stops.

## Verdict: the inside is right, the outside is wrong

### Keep (load-bearing)

- One issue gets one branch and one PR. A coder works first, then verifier rounds, then reviewer rounds, then a gatekeeper. Each is a fresh agent.
- One `verdict.json` per round.
- `gate.py`, the severity rules and the merge rule.

The pipeline did its job. Of the 12 PRs left open in loop 4, 5 were correct refusals on blocking findings.

### Change (caused by the shape)

- Pending decisions lived in one conversation and a temp folder. Compaction reduced them to a summary.
- One agent ran all bookkeeping at the end of a 103 h call, so the usage limit erased it.
- Workflow resume works only in the session that launched the workflow. A crash loses the plan.
- A loop has no checkpoint inside it. One loop burned 5.2 h before anyone looked (loop 2).

The rule: GitHub and git are the record. Conversations and local folders are caches. A boot never needs a conversation to be correct.

### Recovery re-plans from the record

A script reads what GitHub and the branches show and turns it into the kinds the burn-down already understands (`factory.py plan`). The script works from any session. A crash mid-batch therefore costs at most the in-flight issues, and those issues pick up at the stage they reached.

The hand-off is a convenience. The next boot does not depend on it, because every earlier step posts its own event. When a session dies without a hand-off, the next boot runs a reconcile pass and loses no information.
