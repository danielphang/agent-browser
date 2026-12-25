## Automated decisions

Workflow changes proposed by the orchestrator and decided by an independent reviewer (Fable 5.2, high effort, fresh context, given the skill, run results and evidence). The reviewer also proposed two changes of its own, which the orchestrator accepted. All six changes below are applied: yes (same PR).

### Proposed by the orchestrator

Decision on each: accept-with-changes (independent Fable reviewer).

- **Look checks up by name (#374) before any lane starts** (L6-P3)
  - Change: adds a `prep` phase. Both PRs become carries.
  - Reason: #302 and #91 stopped only on a check-number collision. Agents on 16 of 46 issues renumbered checks.
- **Known flakes** (L6-P4)
  - Change: report on the check's own issue, no longer on #340. Fix #149 first in loop 6.
  - Kept: the 3 repeats, since they separate a regression from the flake.
- **Run unit tests in parallel** (L6-P5)
  - Change: `pytest -n 12`. A serial rerun decides any failure.
  - Reason: 1,192 passed in 58 s against 261 s serial.
- **Stop leftover processes** (L6-P6)
  - Change: each agent stops what it started. Preflight and wrap-up sweep the lanes' ports.
  - Reason: a Chrome held 9335 for 4.5 h, and a server from 5 December held 8797.

### Proposed by the reviewer

Decision on each: accepted by the orchestrator.

- **Fix-wave coders skip the full integration run (trial)** (L6-X1)
  - Reason: those coders made 38 full runs (20.7 h), each followed by a verifier's full run.
  - Measure: no PR left open on an integration check that a fix wave broke. Otherwise revert.
- **Planning figure: 4 agent-hours per browser issue** (L6-X2)
  - Reason: the old figure was 25 min per issue. Loop 5 measured 3.93 agent-hours per browser attempt.
