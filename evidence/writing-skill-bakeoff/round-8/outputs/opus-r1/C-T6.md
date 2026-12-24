## Automated decisions

The orchestrator proposes workflow changes, and an independent reviewer decides them. The reviewer is Fable 5.2 at high effort, with fresh context, given the skill, the run results and the evidence. The reviewer also proposed two changes, and the orchestrator accepted both. All six changes below are applied in the same PR.

### Proposed by the orchestrator, accepted with changes by the independent Fable reviewer

- **Look up checks by name before any lane starts (L6-P3, #374).** Two PRs stopped only on a check-number collision (#302, #91). Agents on 16 of 46 issues renumbered checks. The change adds a `prep` phase, and both PRs become carries.
- **Handle known flakes (L6-P4).** Keep the 3 repeats, since they separate a regression from the flake. Report each flake on the check's own issue. Reports no longer go to #340. Loop 6 starts with the fix for issue #149.
- **Run unit tests in parallel (L6-P5).** With `pytest -n 12`, 1,192 tests passed in 58 s. The serial run takes 261 s. A serial rerun decides any failure.
- **Stop leftover processes (L6-P6).** A Chrome held port 9335 for 4.5 h, and a server from 5 December held port 8797. Each agent stops what it started. Preflight and wrap-up sweep the lanes' ports.

### Proposed by the reviewer, accepted by the orchestrator

- **Fix-wave coders skip the full integration run, as a trial (L6-X1).** These coders made 38 full runs (20.7 h), and a verifier made a full run after each one. The trial's measure: no PR is left open on an integration check that a fix wave broke. If one is, revert the change.
- **Plan 4 agent-hours per browser issue (L6-X2).** The old planning figure was 25 min per issue. Loop 5 measured 3.93 agent-hours per browser attempt.
