# Short shifts over a durable record

Keep the per-issue pipeline, and change how it is driven. Replace the ten-day orchestrator conversation and the 103-hour workflow call with short orchestrator sessions. Each session boots from GitHub, does one batch or one loop step, writes what it did, and stops.

## Verdict: the inside is right, the outside is wrong

### Keep: the pipeline is load-bearing

- One issue, one branch, one PR, passing from coder to verifier rounds to reviewer rounds to gatekeeper, each a fresh agent.
- `verdict.json` per round, `gate.py`, the severity rules and the merge rule.

The pipeline did its job. Of the 12 PRs loop 4 left open, 5 were correct refusals on blocking findings.

### Change: the failures came from the shape

- **Pending decisions were lost.** They lived in one conversation and a temp folder, and compaction reduced them to a summary.
- **Bookkeeping was erased.** It all ran in one agent at the end of a 103 h call, so the usage limit erased it.
- **A crash loses the plan.** Workflow resume works only in the session that launched it.
- **Nothing checks progress inside a loop.** Loop 2 burned 5.2 h before anyone looked.

The rule is that GitHub and git are the record, and conversations and local folders are caches. A boot never needs a conversation to be correct.

## Recovery is re-planning, not resuming

A script, `factory.py plan`, turns what GitHub and the branches show into the kinds the burn-down already understands. It works from any session, so a crash mid-batch costs at most the in-flight issues, and those pick up at the stage they reached.

The hand-off is a convenience, not a dependency. Every earlier step posts its own event, so a session that dies without a hand-off costs the next boot a reconcile pass, not information.
