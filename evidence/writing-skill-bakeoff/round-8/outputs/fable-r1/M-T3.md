## 3. Run the burn-down

Run the Workflow tool with `scriptPath: ${CLAUDE_SKILL_DIR}/scripts/burn-down.js` and these args:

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

### Labels

Give every lane item a `labels` field. Copy the labels from the step-2 `gh issue list` JSON. Never type them from memory.

The script refuses to start without `labels`. It skips items labeled `needs-user` or `blocked` without spending an agent. Their outcome is `skipped-label`.

### Launch turn

Launch only from the loop request's own turn. Every agent is briefed with the user message current at launch.

One loop (loop 2) was started in a turn whose message was an unrelated walkthrough edit. 32 of 33 agents refused to merge or file as "beyond the user's request". That cost 5.2 h, and nothing merged.

If the launching turn carries another request, finish that request first. Then ask the user to send the loop command on its own.

The script also states the loop's authority in every brief (`AUTH` in `burn-down.js`). Keep it there.

### While it runs

Don't poll while the script runs. You are notified when it ends.

The user can pause the run by stopping the task. To resume, use `resumeFromRunId` and the same args. Finished agents are reused.
