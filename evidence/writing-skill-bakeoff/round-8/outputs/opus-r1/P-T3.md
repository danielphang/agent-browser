## 3. Run the burn-down

**Launch only from the turn whose user message is the loop request.** Each agent's brief includes the user message that is current at launch. Loop 2 was launched in a turn whose message asked for an unrelated walkthrough edit. 32 of 33 agents then refused to merge or file, calling the work "beyond the user's request", and the run used 5.2 h with nothing merged. If the launching turn carries another request, finish that request first, then ask the user to send the loop command on its own.

Run the Workflow tool with `scriptPath: ${CLAUDE_SKILL_DIR}/scripts/burn-down.js` and args:

```json
{ "cap": 30, "loop": 3,
  "ready": [{"n": 17, "pr": 44, "branch": "issue/17-pacing-check"}],
  "prep": [{"n": 374, "kind": "new", "labels": ["enhancement"]}],
  "laneA": [{"n": 81, "kind": "new", "labels": ["bug"]},
            {"n": 3, "kind": "carry", "pr": 37, "branch": "issue/3-snapshot-modal-first", "hint": "what is left", "labels": []},
            {"n": 1, "kind": "high", "pr": 35, "branch": "issue/1-settle-carousel", "related": [36], "labels": []}],
  "laneA2": [{"n": 90, "kind": "new", "labels": ["bug"]}],
  "laneB": [{"n": 78, "kind": "new", "labels": []}] }
```

- Every lane item needs `labels`. Copy them from the step-2 `gh issue list` JSON; don't type them from memory. The script refuses to start if they are missing.
- The script skips items labelled `needs-user` or `blocked` without spending an agent, and records their outcome as `skipped-label`.
- The script states the loop's authority in every brief (`AUTH` in `burn-down.js`). Keep that statement in place.

While the run is in progress, don't poll; you are notified when it ends. The user can pause it by stopping the task. To resume, run it again with `resumeFromRunId` and the same args; finished agents are reused.
