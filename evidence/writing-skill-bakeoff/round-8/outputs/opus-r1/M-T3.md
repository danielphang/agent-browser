## 3. Run the burn-down

To start the burn-down, run the Workflow tool with `scriptPath: ${CLAUDE_SKILL_DIR}/scripts/burn-down.js` and these args:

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

Give every lane item a `labels` field. Copy the labels from the step-2 `gh issue list` JSON. Don't type them from memory. The script refuses to start if an item lacks `labels`. It skips `needs-user` and `blocked` items without spending an agent and records the outcome `skipped-label`.

**Launch only from the turn that carries the loop request.** Each agent's brief includes the user message that is current at launch. An earlier run (loop 2) started in a turn whose message asked for an unrelated walkthrough edit. Of its 33 agents, 32 refused to merge or file as "beyond the user's request". That run took 5.2 h and merged nothing. If the launching turn carries another request, finish that request first. Then ask the user to send the loop command on its own.

The script also states the loop's authority in every brief (`AUTH` in `burn-down.js`). Keep that statement there.

While the script runs, don't poll. You get a notification when it ends. The user can pause the run by stopping the task. To resume, run the script with `resumeFromRunId` and the same args. The resumed run reuses finished agents.
