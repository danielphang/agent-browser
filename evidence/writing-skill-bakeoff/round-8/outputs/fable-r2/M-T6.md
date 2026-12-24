## Automated decisions

The orchestrator proposes workflow changes and an independent reviewer decides them. The reviewer is Fable 5.2 at high effort with a fresh context, and is given the skill, run results and evidence.

All six changes below are applied (same PR).

### Accepted with changes

The independent Fable reviewer decided accept-with-changes on these four proposals.

| Proposed | Reason | id |
|---|---|---|
| Look checks up by name (#374) before any lane starts | Two PRs stopped only on a check-number collision (#302 and #91). Agents on 16 of 46 issues renumbered checks. The change adds a `prep` phase, and both PRs become carries. | L6-P3 |
| Known flakes | Keep the 3 repeats, since they separate a regression from the flake. Report on the check's own issue; reports no longer go on the previous issue (#340). Fix #149 first in loop 6. | L6-P4 |
| Run unit tests in parallel | With `pytest -n 12`, 1,192 tests passed in 58 s against 261 s serial. A serial rerun decides any failure. | L6-P5 |
| Stop leftover processes | A Chrome held 9335 for 4.5 h, and a server from 5 December held 8797. Each agent stops what it started. Preflight and wrap-up sweep the lanes' ports. | L6-P6 |

### Proposed by the reviewer

The reviewer proposed these two changes and the orchestrator accepted them.

| Proposed | Reason | id |
|---|---|---|
| Fix-wave coders skip the full integration run (trial) | Those coders made 38 full runs (20.7 h), and a verifier's full run followed each one. The measure: no PR is left open on an integration check that a fix wave broke. If one is, revert. | L6-X1 |
| Planning figure: 4 agent-hours per browser issue | The old figure was 25 min per issue. Loop 5 measured 3.93 agent-hours per browser attempt. | L6-X2 |
