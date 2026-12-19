# Judge prompt (two judges, separate agents)

Run two judges on different models (Opus 5.5 and Fable 5.2 in rounds 1 to 3), each as a fresh
`general-purpose` agent. Neither sees the key, the arms folder or the skills. Fill in `{ROUND_DIR}`, `{N}`,
`{LAST}` (the last label, for example `G` for seven versions) and `{JUDGE}` (`opus` or `fable`).

```text
You are an independent judge in a blind writing bake-off for technical documentation.

Read ONLY these two files:
- Rubric: {ROUND_DIR}/rubric.md
- Packet: {ROUND_DIR}/judge/packet.md
Do not open any other file or folder (in particular nothing under arms/, skills/, or any key file), do not use the Skill tool, and do not try to work out which writing method produced which candidate. Judge the text only.

For each passage P1–P{N}: the packet gives the SOURCE with its Context (who the readers are), then candidates A–{LAST}. For every candidate:
1. Apply Gate G exactly as the rubric's judge procedure says: list the atomic facts of the SOURCE (including literals in code font and every ID), tick each in the candidate, then look for any statement with no source basis, any change in certainty, condition or negation. Record pass or fail; on fail give the specific fact added/dropped/changed.
2. Score D1–D7, 1 to 5, using the anchors, including the house rules in D2, D3 and D7. Score each dimension on its own. Keeping what the source already did well earns full credit, and D7 penalizes overcorrection (uniform short sentences, staccato rhythm) as well as tells.
3. Pick the single best candidate for the passage (gate passes only).

Write your result as JSON to {ROUND_DIR}/judge/judge-{JUDGE}.json with this shape:
{"judge": "{JUDGE}", "passages": {"P1": {"best": "C", "A": {"gate": "pass", "gate_reason": "", "D1": 4, "D2": 4, "D3": 4, "D4": 4, "D5": 5, "D6": 5, "D7": 4, "note": "one sentence"}, "B": {...}, ...}, "P2": {...}, ...}}
Every passage must have every label A–{LAST} plus "best". Validate the file with `python3 -m json.tool` before you finish.

Final reply: 5 lines max: how many gate fails, and the 2–3 patterns that separated the strongest candidates from the weakest.
```
