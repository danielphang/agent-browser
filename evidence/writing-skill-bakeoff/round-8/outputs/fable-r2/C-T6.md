## Automated decisions

The orchestrator proposes workflow changes and an independent reviewer decides them. The reviewer is Fable 5.2 at high effort with fresh context, given the skill, run results and evidence. All six changes below are applied (same PR).

### Proposed by the orchestrator, accepted with changes by the independent Fable reviewer

- Checks are looked up by name before any lane starts (#374). Two PRs stopped only on a check-number collision (#302 and #91), and agents on 16 of 46 issues renumbered checks. The change adds a `prep` phase, and both PRs become carries. (L6-P3)
- Known flakes keep the 3 repeats, since the repeats separate a regression from the flake. Reports go on the check's own issue, and the earlier location is no longer used (#340). One fix comes first in loop 6 (#149). (L6-P4)
- Unit tests run in parallel with `pytest -n 12`. The parallel run passed 1,192 tests in 58 s, against 261 s serial. A serial rerun decides any failure. (L6-P5)
- Leftover processes are stopped. A Chrome held port 9335 for 4.5 h, and a server from 5 December held port 8797. Each agent stops what it started, and preflight and wrap-up sweep the lanes' ports. (L6-P6)

### Proposed by the reviewer, accepted by the orchestrator

- Fix-wave coders skip the full integration run, as a trial. Those coders made 38 full runs (20.7 h), and a verifier's full run followed each one. The measure is that no PR is left open on an integration check that a fix wave broke. If one is, revert the trial. (L6-X1)
- The planning figure is 4 agent-hours per browser issue. The old figure was 25 min per issue, and loop 5 measured 3.93 agent-hours per browser attempt. (L6-X2)
