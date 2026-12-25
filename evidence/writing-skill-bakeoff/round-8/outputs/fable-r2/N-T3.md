## 3. Run the burn-down

### Check the launching turn first

**Launch only from the loop request's own turn.** Every agent is briefed with the user message current at launch, so the launching turn's message must be the loop request itself. If the turn carries another request, finish that request first and ask the user to send the loop command on its own.

Loop 2 shows what happens otherwise. It was started in a turn whose message was an unrelated walkthrough edit, and 32 of 33 agents refused to merge or file as "beyond the user's request". The run took 5.2 h and merged nothing.

The script also states the loop's authority in every brief (`AUTH` in `burn-down.js`). Keep it there.

### Launch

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

Every lane item carries `labels`. Copy them from the step-2 `gh issue list` JSON; do not type them from memory. The script refuses to start without them. It skips `needs-user`/`blocked` items without spending an agent and gives them the outcome `skipped-label`.

### While it runs

Don't poll; you are notified when the run ends.

The user can pause the run by stopping the task. To resume, run it again with `resumeFromRunId` and the same args. Finished agents are reused.
