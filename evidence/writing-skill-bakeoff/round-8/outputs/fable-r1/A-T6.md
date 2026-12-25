## Automated decisions

The orchestrator proposes workflow changes and an independent reviewer decides them. The reviewer is Fable 5.2 at high effort with a fresh context, and it is given the skill, the run results and the evidence.

| Change | Decision | Reason | Applied | ID |
|---|---|---|---|---|
| Look checks up by name before any lane starts (#374) | accept-with-changes (independent Fable reviewer) | Two PRs stopped only on a check-number collision (#302 and #91). Agents renumbered checks on 16 of 46 issues. The change adds a `prep` phase, and both PRs become carries. | yes (same PR) | L6-P3 |
| Known flakes | accept-with-changes (independent Fable reviewer) | The 3 repeats stay, since they separate a regression from the flake. Report a flake on the check's own issue. Reporting on the issue used until now stops (#340). One fix goes first in loop 6 (#149). | yes (same PR) | L6-P4 |
| Run unit tests in parallel | accept-with-changes (independent Fable reviewer) | With `pytest -n 12`, 1,192 tests passed in 58 s. The serial run took 261 s. A serial rerun decides any failure. | yes (same PR) | L6-P5 |
| Stop leftover processes | accept-with-changes (independent Fable reviewer) | A Chrome held port 9335 for 4.5 h, and a server from 5 December held port 8797. Each agent stops what it started. Preflight and wrap-up sweep the lanes' ports. | yes (same PR) | L6-P6 |
| Fix-wave coders skip the full integration run (trial) | proposed by the reviewer, accepted by the orchestrator | Those coders made 38 full runs (20.7 h), and a verifier's full run followed each. The measure is that no PR is left open on an integration check that a fix wave broke. If one is, revert. | yes (same PR) | L6-X1 |
| Plan 4 agent-hours per browser issue | proposed by the reviewer, accepted by the orchestrator | The old figure was 25 min per issue. Loop 5 measured 3.93 agent-hours per browser attempt. | yes (same PR) | L6-X2 |
