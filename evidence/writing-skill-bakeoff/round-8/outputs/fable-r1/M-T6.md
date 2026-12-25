## Automated decisions

The orchestrator proposes workflow changes and an independent reviewer decides them. The reviewer is Fable 5.2 at high effort with a fresh context, and it is given the skill, the run results and the evidence.

| id | proposed | decision | reason | applied |
|---|---|---|---|---|
| L6-P3 | Look checks up by name (#374) before any lane starts | accept-with-changes (independent Fable reviewer) | Two PRs (#302 and #91) stopped only on a check-number collision. Agents on 16 of 46 issues renumbered checks. The change adds a `prep` phase, and both PRs become carries. | yes (same PR) |
| L6-P4 | Known flakes | accept-with-changes (independent Fable reviewer) | Keep the 3 repeats, since they separate a regression from the flake. Report on the check's own issue and stop reporting on #340. Fix #149 first in loop 6. | yes (same PR) |
| L6-P5 | Run unit tests in parallel | accept-with-changes (independent Fable reviewer) | With `pytest -n 12`, 1,192 tests passed in 58 s against 261 s serial. A serial rerun decides any failure. | yes (same PR) |
| L6-P6 | Stop leftover processes | accept-with-changes (independent Fable reviewer) | A Chrome held 9335 for 4.5 h and a server from 5 December held 8797. Each agent stops what it started. Preflight and wrap-up sweep the lanes' ports. | yes (same PR) |
| L6-X1 | Fix-wave coders skip the full integration run (trial) | proposed by the reviewer, accepted by the orchestrator | Those coders made 38 full runs (20.7 h), and a verifier's full run followed each one. The measure is that no PR is left open on an integration check that a fix wave broke. If one is, revert. | yes (same PR) |
| L6-X2 | Planning figure: 4 agent-hours per browser issue | proposed by the reviewer, accepted by the orchestrator | The old figure was 25 min per issue. Loop 5 measured 3.93 agent-hours per browser attempt. | yes (same PR) |
