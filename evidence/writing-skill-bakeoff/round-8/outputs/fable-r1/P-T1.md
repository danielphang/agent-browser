# Proposal: short orchestrator sessions that boot from GitHub

Keep the per-issue pipeline. Replace the ten-day orchestrator conversation and the 103-hour workflow call with short orchestrator sessions. Each session boots from GitHub, does one batch or one loop step, writes what it did, and stops.

## Verdict: keep the pipeline, change how it is orchestrated

### Keep

- One issue, one branch, one PR.
- The stage order: coder → verifier rounds → reviewer rounds → gatekeeper, each a fresh agent.
- `verdict.json` per round, `gate.py`, the severity rules, and the merge rule.

The pipeline did its job. Loop 4 left 12 PRs open, and 5 of them were correct refusals on blocking findings.

### Change

Each of these problems came from running everything in one long conversation and one long workflow call:

- Pending decisions lived in one conversation and a temp folder. Compaction reduced them to a summary.
- All bookkeeping ran in one agent at the end of a 103 h call, so the usage limit erased it.
- Workflow resume works only in the session that launched it, so a crash loses the plan.
- There was no checkpoint inside a loop. Loop 2 spent 5.2 h before anyone looked.

The rule: GitHub and git are the record. Conversations and local folders are caches. A boot never needs a conversation to be correct.

## Design notes

### Recover by re-planning

A script, `factory.py plan`, turns what GitHub and the branches show into the kinds the burn-down already understands. It works from any session, unlike workflow resume. A crash mid-batch therefore costs at most the in-flight issues, and those pick up at the stage they reached.

### The next boot does not depend on the hand-off

The hand-off is a convenience. Every earlier step posts its own event. If a session dies without writing a hand-off, the next boot runs a reconcile pass and loses no information.
