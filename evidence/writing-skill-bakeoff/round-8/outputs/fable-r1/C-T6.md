## Automated decisions

All six workflow changes below are applied, each in the same PR.

The orchestrator proposes workflow changes and an independent reviewer decides them. The reviewer is Fable 5.2 at high effort with a fresh context. It is given the skill, the run results and the evidence.

### Proposed by the orchestrator, accepted with changes by the reviewer

- Checks are looked up by name before any lane starts (#374, L6-P3). Two PRs stopped only on a check-number collision (#302 and #91), and agents on 16 of 46 issues renumbered checks. The change adds a `prep` phase, and both PRs become carries.
- Known flakes keep their 3 repeats (L6-P4). The repeats separate a regression from the flake. Report a known flake on the check's own issue; reports no longer go on the issue used before (#340). One fix comes first in loop 6 (#149).
- Unit tests run in parallel with `pytest -n 12` (L6-P5). 1,192 passed in 58 s, against 261 s serial. A serial rerun decides any failure.
- Leftover processes are stopped (L6-P6). A Chrome held 9335 for 4.5 h, and a server from 5 December held 8797. Each agent stops what it started. Preflight and wrap-up sweep the lanes' ports.

### Proposed by the reviewer, accepted by the orchestrator

- Fix-wave coders skip the full integration run, as a trial (L6-X1). Those coders made 38 full runs (20.7 h), and a verifier's full run followed each one. The measure is that no PR is left open on an integration check that a fix wave broke. If one is, revert the trial.
- The planning figure is 4 agent-hours per browser issue (L6-X2). The old figure was 25 min per issue. Loop 5 measured 3.93 agent-hours per browser attempt.
