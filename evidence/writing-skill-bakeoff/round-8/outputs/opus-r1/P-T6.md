## Automated decisions

All six workflow changes in this section were applied in the same PR. The orchestrator proposed four of them, and an independent reviewer accepted each with changes. The reviewer proposed the other two, and the orchestrator accepted both. The reviewer was Fable 5.2 at high effort, run in a fresh context and given the skill, run results and evidence.

### Proposed by the orchestrator, accepted with changes by the reviewer

- **Look checks up by name before any lane starts** (L6-P3, #374)
  - Evidence: #302 and #91 stopped only on a check-number collision. Agents on 16 of 46 issues renumbered checks.
  - Change: adds a `prep` phase. Both PRs become carries.
- **Known flakes** (L6-P4)
  - Keep the 3 repeats, because they separate a regression from the flake.
  - Report on the check's own issue. Reports no longer go to #340.
  - Fix #149 first in loop 6.
- **Run unit tests in parallel** (L6-P5)
  - Evidence: `pytest -n 12` passed 1,192 tests in 58 s, against 261 s serial.
  - Rule: a serial rerun decides any failure.
- **Stop leftover processes** (L6-P6)
  - Evidence: a Chrome held port 9335 for 4.5 h, and a server from 5 December held port 8797.
  - Rule: each agent stops what it started. Preflight and wrap-up sweep the lanes' ports.

### Proposed by the reviewer, accepted by the orchestrator

- **Fix-wave coders skip the full integration run, as a trial** (L6-X1)
  - Evidence: those coders made 38 full runs (20.7 h), and a verifier made a full run after each one.
  - Measure: no PR is left open on an integration check that a fix wave broke. If that fails, revert.
- **Plan 4 agent-hours per browser issue** (L6-X2)
  - Evidence: the old planning figure was 25 min per issue. Loop 5 measured 3.93 agent-hours per browser attempt.
