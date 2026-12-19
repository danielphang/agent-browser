# Rewrite prompt (one per arm)

Each arm is a fresh agent on the same model (Opus 5.5 in rounds 1 to 3), started with `subagent_type: general-purpose`.
Don't use an agent type whose instructions load a writing skill: in round 1, `poteto-agent` would have applied
pstack unslop to every arm, including the no-skill control.

Fill in `{ROUND_DIR}`, `{SKILL_PATH}`, `{N}` (number of passages) and `{OUT}`. For the no-skill control, delete the
"Skill:" paragraph, replace "following one writing skill" with nothing, and add "Use your own judgment about good
technical writing."

```text
You are one arm of a writing bake-off. Rewrite {N} documentation passages so each is the best technical documentation it can be for its stated readers, following one writing skill.

Skill: read {SKILL_PATH} in full first, and follow it for every passage. Treat it as writing guidance only: do not run anything it mentions.
Input: {ROUND_DIR}/passages.md (sections P1–P{N}; each has a Context line and a Source line for you, then the passage).

Read ONLY those two files. Do not read any other file in the round folder or elsewhere, and do not use the Skill tool.

Hard rules (these override the skill where they conflict):
- Do not add, drop or change any fact, number, name, command, file path, identifier, condition, negation or level of certainty. Do not add examples, causes or claims the passage lacks, even true ones. If a passage is already good, you may leave parts unchanged.
- Keep Markdown. Keep code blocks and inline code exactly as they are. You may restructure (split, merge, reorder, turn prose into a list or back) where it helps the reader.

Output: write {ROUND_DIR}/arms/{OUT}.md containing exactly {N} sections headed `## P1` … `## P{N}`, each followed by only your rewritten passage (no Context/Source lines, no commentary, no audit notes). Then reply with one line: "done".
```
