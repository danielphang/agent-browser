## Automated decisions

The orchestrator proposed workflow changes and an independent reviewer decided them. The reviewer was Fable 5.2 at high effort, working in a fresh context with the skill, the run results and the evidence. In two rows the roles are reversed: the reviewer proposed the change and the orchestrator accepted it.

All six changes below were applied in the same PR.

| id | change | decision | evidence and terms | applied |
|---|---|---|---|---|
| L6-P3 | Look up checks by name (#374) before any lane starts | Accepted with changes by the independent Fable reviewer | #302 and #91 stopped only because of a check-number collision, and agents on 16 of 46 issues renumbered checks. Adds a `prep` phase. Both PRs become carries. | yes (same PR) |
| L6-P4 | Known flakes | Accepted with changes by the independent Fable reviewer | Keep the 3 repeats, because they separate a regression from the flake. Report on the check's own issue instead of #340. Fix #149 first in loop 6. | yes (same PR) |
| L6-P5 | Run unit tests in parallel | Accepted with changes by the independent Fable reviewer | `pytest -n 12` passed 1,192 tests in 58 s, against 261 s serial. Any failure is decided by a serial rerun. | yes (same PR) |
| L6-P6 | Stop leftover processes | Accepted with changes by the independent Fable reviewer | A Chrome held port 9335 for 4.5 h, and a server from 5 December held 8797. Each agent now stops what it started, and preflight and wrap-up sweep the lanes' ports. | yes (same PR) |
| L6-X1 | Trial: fix-wave coders skip the full integration run | Proposed by the reviewer, accepted by the orchestrator | These coders made 38 full runs (20.7 h), and a verifier made another full run after each one. Success measure: no PR is left open on an integration check that a fix wave broke. If that fails, revert. | yes (same PR) |
| L6-X2 | Planning figure of 4 agent-hours per browser issue | Proposed by the reviewer, accepted by the orchestrator | The old figure was 25 min per issue. Loop 5 measured 3.93 agent-hours per browser attempt. | yes (same PR) |
