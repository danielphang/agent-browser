## 3. Run the burn-down

Launch the burn-down only from the turn that carries the loop request. Every agent's brief includes the user message current at launch. Loop 2 started in a turn whose message asked for an unrelated walkthrough edit. In that run, 32 of 33 agents refused to merge or file, calling the work "beyond the user's request". The run took 5.2 h and merged nothing. If the launching turn carries another request, finish that request first. Then ask the user to send the loop command on its own.

Give every lane item a `labels` field copied from the step-2 `gh issue list` JSON. Don't type labels from memory. The script refuses to start without them. It skips `needs-user` and `blocked` items without spending an agent and records the outcome `skipped-label`.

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

The script states the loop's authority in every brief (`AUTH` in `burn-down.js`). Keep that statement there.

While the burn-down runs, don't poll. You get a notification when it ends. The user can pause it by stopping the task. To resume, run the Workflow tool with `resumeFromRunId` and the same args. Finished agents are reused.
