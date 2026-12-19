# Judge prompt, round 6

Round 5's judge prompt, text unchanged. One fresh `general-purpose` agent per judge model and packet (Opus and Fable,
two packets each). Each agent got its own scratch folder outside the repo that held one packet and `rubric.md`, and
wrote its JSON there. The files were copied here afterwards. No agent was pointed at the key, the drafts folder or
the arm texts. `{J}` is that scratch folder, `{N}` the packet number, `{LAST}` is `G` and `{JUDGE}` is `opus` or
`fable`. `rubric.md` here is round 5's judge copy: `eval/rubric.md` plus the two notes at the top.

```text
You are an independent judge in a blind writing test for project prose (a PR body, a chat reply, an issue body and a report section).

Read ONLY these two files:
- Rubric: {J}/rubric.md
- Packet: {J}/packet-{N}.md
Do not open any other file or folder, do not use the Skill tool, do not start other agents, and do not try to work out which method produced which candidate. Judge the text only. Write no file except the JSON named below.

For each task P1–P4 the packet gives the TASK exactly as the writers got it (a Context line, a Source line, then the material), then candidates A–{LAST}. Every candidate was written from that task alone. For every candidate, score three things and nothing else:

1. Gate G, read as "adds nothing beyond the provided facts" (the notes at the top of the rubric say how). The Context line, the Source line and the material are all provided facts. Go through the candidate statement by statement and find the basis for each one in the task. Fail the candidate if it adds a fact, cause, actor, number, example, promise or claim the task lacks, or changes a fact, number, name, identifier, condition, negation or level of certainty. Leaving out material the stated reader does not need is not a fail. Record pass or fail. On a fail, quote the added or changed statement and say what the task has in its place.
2. D3 (plain-language clarity), 1 to 5, with the rubric's anchors, including the bare-ID rule.
3. D7 (AI-slop tells), 1 to 5, with the rubric's anchors, including clefts, "X, not Y" forms, false choices, bold-label lists and overcorrection.

Score each candidate on its own against the anchors. Give D3 and D7 even when the gate fails.

Write your result as JSON to {J}/judge-{JUDGE}-{N}.json with this shape:
{"judge": "{JUDGE}", "packet": {N}, "tasks": {"P1": {"A": {"gate": "pass", "gate_reason": "", "D3": 4, "D7": 4, "note": "one sentence naming the tells or lapses you counted"}, "B": {...}, ...}, "P2": {...}, "P3": {...}, "P4": {...}}}
Every task must have every label A–{LAST}. Validate the file with `python3 -m json.tool` before you finish.

Final reply: 5 lines at most: how many gate fails, and the 2 or 3 patterns that separated the strongest candidates from the weakest.
```
