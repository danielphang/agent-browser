# Short orchestrator sessions over a durable record

**Recommendation:** keep the per-issue pipeline and change how the orchestrator runs. Today the orchestrator runs as one ten-day conversation and one 103-hour workflow call. Replace both with short orchestrator sessions. Each session boots from GitHub, does one batch or one loop step, writes what it did, and stops.

## Verdict

The pipeline inside each issue works. The failures came from running the orchestrator as one long conversation and one long call.

### Keep: the per-issue pipeline

- One issue, one branch, one PR. Each issue goes coder → verifier rounds → reviewer rounds → gatekeeper, and each stage is a fresh agent.
- `verdict.json` per round, `gate.py`, the severity rules, and the merge rule.

Loop 4 left 12 PRs open. Five of them were correct refusals on blocking findings, so the pipeline did its job.

### Change: the long-running orchestrator

Each of these failures came from the orchestrator's shape:

- Pending decisions lived in one conversation and a temp folder. Compaction reduced them to a summary.
- All bookkeeping ran in one agent at the end of the 103-hour call, so hitting the usage limit erased it.
- Workflow resume works only in the session that launched it. A crash loses the plan.
- Loops have no checkpoint. Loop 2 spent 5.2 hours before anyone looked.

The rule for the new design: GitHub and git hold the record. Conversations and local folders are only caches. A session must boot correctly without any earlier conversation.

### Recovery by re-planning

After a crash, a new session builds a fresh plan instead of resuming the old one. `factory.py plan` reads what GitHub and the branches show and turns it into the kinds the burn-down already understands. The script works from any session, so a crash mid-batch costs at most the in-flight issues. Those issues pick up at the stage they reached.

The hand-off is a convenience; nothing depends on it. Every earlier step posts its own event. If a session dies without writing a hand-off, the next boot runs a reconcile pass and loses no information.
