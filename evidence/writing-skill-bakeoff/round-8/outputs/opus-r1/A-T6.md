## Automated decisions

The same PR applies all six workflow changes below. The orchestrator proposes each change, and an independent reviewer decides it. The reviewer is Fable 5.2 at high effort with a fresh context, and it gets the skill, the run results and the evidence. In the last two rows, the reviewer proposed the change and the orchestrator accepted it.

| id | change | proposed by | decision | reason | applied |
|---|---|---|---|---|---|
| L6-P3 | Before any lane starts, look up checks by name (#374). | orchestrator | accept-with-changes (independent Fable reviewer) | Two PRs stopped only on a check-number collision (#302, #91). On 16 of 46 issues, agents renumbered checks. The change adds a `prep` phase, and both PRs become carries. | yes (same PR) |
| L6-P4 | Known flakes | orchestrator | accept-with-changes (independent Fable reviewer) | Keep the 3 repeats, since they separate a regression from the flake. Report a flake on the check's own issue. Reports no longer go to #340. In loop 6, fix the issue in #149 first. | yes (same PR) |
| L6-P5 | Run unit tests in parallel. | orchestrator | accept-with-changes (independent Fable reviewer) | With `pytest -n 12`, 1,192 tests passed in 58 s. The serial run took 261 s. A serial rerun decides any failure. | yes (same PR) |
| L6-P6 | Stop leftover processes. | orchestrator | accept-with-changes (independent Fable reviewer) | A Chrome held port 9335 for 4.5 h. A server from 5 December held port 8797. Each agent stops what it started. Preflight and wrap-up sweep the lanes' ports. | yes (same PR) |
| L6-X1 | Trial: fix-wave coders skip the full integration run. | reviewer | accepted by the orchestrator | Those coders made 38 full runs (20.7 h), and a verifier made a full run after each one. The trial succeeds if no PR is left open on an integration check that a fix wave broke. Otherwise, revert it. | yes (same PR) |
| L6-X2 | Plan 4 agent-hours per browser issue. | reviewer | accepted by the orchestrator | The old figure was 25 min per issue. Loop 5 measured 3.93 agent-hours per browser attempt. | yes (same PR) |
