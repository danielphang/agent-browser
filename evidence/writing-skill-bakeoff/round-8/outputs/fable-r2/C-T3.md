## 3. Run the burn-down

Launch the burn-down only from the turn whose user message is the loop request. Every agent is briefed with the user message that is current at launch. An earlier loop (loop 2) was started in a turn whose message was an unrelated walkthrough edit. 32 of 33 agents refused to merge or file as "beyond the user's request". That run took 5.2 h and merged nothing.

If the launching turn carries another request, finish that request first. Then ask the user to send the loop command on its own.

The script also states the loop's authority in every brief (`AUTH` in `burn-down.js`). Keep it there.

Copy the `labels` for every lane item from the step-2 `gh issue list` JSON. Do not type them from memory. The script refuses to start without `labels`. It skips `needs-user`/`blocked` items without spending an agent and gives them the outcome `skipped-label`.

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

While the script runs, don't poll. You are notified when it ends.

The user can pause the run (stop the task). To resume, use `resumeFromRunId` and the same args. Finished agents are reused.
