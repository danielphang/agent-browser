## Automated decisions

All six changes below are applied (same PR). The independent reviewer is Fable 5.2 at high effort, with fresh context, given the skill, run results and evidence.

### Proposed by the orchestrator, decided by the independent reviewer

The reviewer's decision on each was accept-with-changes.

- **Look checks up by name (#374) before any lane starts (L6-P3).** Adds a `prep` phase. PRs #302 and #91 become carries. Both stopped only on a check-number collision, and agents on 16 of 46 issues renumbered checks.
- **Known flakes (L6-P4).** Keep the 3 repeats, since they separate a regression from the flake. Report on the check's own issue, no longer on #340. Fix #149 first in loop 6.
- **Run unit tests in parallel (L6-P5).** With `pytest -n 12`, 1,192 passed in 58 s against 261 s serial. A serial rerun decides any failure.
- **Stop leftover processes (L6-P6).** Each agent stops what it started. Preflight and wrap-up sweep the lanes' ports. A Chrome held 9335 for 4.5 h and a server from 5 December held 8797.

### Proposed by the reviewer, accepted by the orchestrator

- **Fix-wave coders skip the full integration run, as a trial (L6-X1).** Those coders made 38 full runs (20.7 h), each followed by a verifier's full run. Measure: no PR left open on an integration check that a fix wave broke; otherwise revert.
- **Planning figure: 4 agent-hours per browser issue (L6-X2).** The old figure was 25 min per issue. Loop 5 measured 3.93 agent-hours per browser attempt.
