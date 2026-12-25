## Automated decisions

The orchestrator proposes workflow changes and an independent reviewer decides them (Fable 5.2, high effort, fresh context, given the skill, run results and evidence). Rows L6-X1 and L6-X2 went the other way: the reviewer proposed them and the orchestrator accepted.

| id | change to the workflow | evidence | decision | applied |
|---|---|---|---|---|
| L6-P3 | Look checks up by name (#374) before any lane starts. Adds a `prep` phase; both PRs become carries. | #302 and #91 stopped only on a check-number collision. Agents on 16 of 46 issues renumbered checks. | accept-with-changes (independent Fable reviewer) | yes (same PR) |
| L6-P4 | Known flakes: keep the 3 repeats, and report on the check's own issue, no longer on #340. Fix #149 first in loop 6. | The 3 repeats separate a regression from the flake. | accept-with-changes (independent Fable reviewer) | yes (same PR) |
| L6-P5 | Run unit tests in parallel with `pytest -n 12`. A serial rerun decides any failure. | 1,192 passed in 58 s against 261 s serial. | accept-with-changes (independent Fable reviewer) | yes (same PR) |
| L6-P6 | Stop leftover processes: each agent stops what it started, and preflight and wrap-up sweep the lanes' ports. | A Chrome held 9335 for 4.5 h, and a server from 5 December held 8797. | accept-with-changes (independent Fable reviewer) | yes (same PR) |
| L6-X1 | Trial: fix-wave coders skip the full integration run. Measure: no PR left open on an integration check that a fix wave broke; otherwise revert. | Those coders made 38 full runs (20.7 h), each followed by a verifier's full run. | proposed by the reviewer, accepted by the orchestrator | yes (same PR) |
| L6-X2 | Planning figure: 4 agent-hours per browser issue, replacing 25 min per issue. | Loop 5 measured 3.93 agent-hours per browser attempt. | proposed by the reviewer, accepted by the orchestrator | yes (same PR) |
