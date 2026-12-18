# AGENTS.md

For any task that needs a website, use the `browser` skill: read `skills/browser/SKILL.md` and follow it.
It drives the user's real, visible agent Chrome through the `abx` CLI (`uv run --project abx abx …` from this
directory). Do not use curl/WebFetch/fetch() against sites you browse.

Project layout and rules for working on abx itself: `WORKFLOW.md`, `DESIGN-abx.md`, tests in `abx/tests/`
(`cd abx && uv run pytest -q`) and `stealth-check/t_abx.py` (integration).

Prose you write in this repo (docs, README and SKILL.md text, `REPORT.md`, PR descriptions, issue bodies) follows
`dev-skills/crisp-writing/SKILL.md`, starting with its first rule: add no facts.
