# Short shifts over a durable record

**Proposal:** keep the per-issue pipeline and change how it is orchestrated. Today there is a ten-day orchestrator conversation and a 103-hour workflow call. Replace both with short orchestrator sessions. Each session boots from GitHub, does one batch or one loop step, writes down what it did, and stops.

## Verdict: the inside is right, the outside is wrong

### Keep: the pipeline is load-bearing

- One issue, one branch, one PR. Each issue goes coder → verifier rounds → reviewer rounds → gatekeeper, and each of those is a fresh agent.
- One `verdict.json` per round, plus `gate.py`, the severity rules and the merge rule.

The pipeline did its job. Loop 4 left 12 PRs open, and 5 of those were correct refusals on blocking findings.

### Change: the failures come from the shape around it

- **Decisions were lost to compaction.** Pending decisions lived in one conversation and a temp folder, and compaction reduced them to a summary.
- **Bookkeeping was lost to the usage limit.** All of it ran in one agent at the end of a 103 h call, so hitting the limit erased it.
- **A crash loses the plan.** Workflow resume only works in the session that launched it.
- **Nothing checks progress mid-loop.** There is no checkpoint inside a loop, so loop 2 burned 5.2 h before anyone looked.

The rule that fixes all four: **GitHub and git are the record; conversations and local folders are caches.** A boot never needs a conversation to be correct.

### Recovery is re-planning, not resuming

A script, `factory.py plan`, reads what GitHub and the branches show and turns it into the kinds the burn-down already understands. It works from any session. A crash mid-batch therefore costs at most the in-flight issues, and those pick up at the stage they reached.

The hand-off a session writes when it stops is a convenience, not a dependency. Every earlier step posts its own event. If a session dies without writing a hand-off, the next boot pays for one reconcile pass but loses no information.
