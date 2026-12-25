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

Give every lane item a `labels` field. Copy the labels from the step-2 `gh issue list` JSON. Don't type them from memory. The script refuses to start when `labels` is missing. It skips items labelled `needs-user` or `blocked` without spending an agent, and records them with the outcome `skipped-label`.

**Launch only from the turn that carries the loop request.** Each agent gets a brief built from the user message current at launch. An earlier run (loop 2) started in a turn whose message asked for an unrelated walkthrough edit. In that run, 32 of 33 agents refused to merge or file, calling the work "beyond the user's request". The run took 5.2 h and merged nothing.

If the launching turn carries another request, finish that request first. Then ask the user to send the loop command on its own.

The script also states the loop's authority in every brief (`AUTH` in `burn-down.js`). Keep that statement in place.

While the script runs, don't poll. You get a notification when it ends.

The user can pause the run by stopping the task. To resume, run the script again with `resumeFromRunId` and the same args. The script reuses the agents that already finished.
