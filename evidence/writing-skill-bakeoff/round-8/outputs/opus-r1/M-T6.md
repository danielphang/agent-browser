## Automated decisions

The orchestrator proposes workflow changes, and an independent reviewer decides them. The reviewer is Fable 5.2 at high effort with a fresh context, given the skill, the run results and the evidence. In the last two rows, the reviewer proposed the change and the orchestrator accepted it. All six changes were applied in the same PR.

| id | change | decision | reason | applied |
|---|---|---|---|---|
| L6-P3 | Look up checks by name before any lane starts (#374) | Reviewer: accept-with-changes | Two PRs (#302, #91) stopped only because their check numbers collided. Agents on 16 of 46 issues renumbered checks. The change adds a `prep` phase, and both PRs become carries. | yes (same PR) |
| L6-P4 | Known flakes | Reviewer: accept-with-changes | Keep the 3 repeats, since they separate a regression from the flake. Report a flake on the check's own issue. Reports stop going to the earlier issue (#340). Loop 6 starts with the fix for #149. | yes (same PR) |
| L6-P5 | Run unit tests in parallel | Reviewer: accept-with-changes | With `pytest -n 12`, 1,192 tests passed in 58 s. The serial run took 261 s. A serial rerun decides any failure. | yes (same PR) |
| L6-P6 | Stop leftover processes | Reviewer: accept-with-changes | A Chrome process held port 9335 for 4.5 h. A server from 5 December held port 8797. Each agent stops what it started. Preflight and wrap-up sweep the lanes' ports. | yes (same PR) |
| L6-X1 | Fix-wave coders skip the full integration run (trial) | Reviewer proposed; orchestrator accepted | These coders made 38 full runs (20.7 h), and a verifier made a full run after each one. The trial passes if no PR stays open on an integration check that a fix wave broke. Otherwise, revert. | yes (same PR) |
| L6-X2 | Plan 4 agent-hours per browser issue | Reviewer proposed; orchestrator accepted | The old figure was 25 min per issue. Loop 5 measured 3.93 agent-hours per browser attempt. | yes (same PR) |
