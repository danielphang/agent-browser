# Source

- Upstream: https://github.com/blader/humanizer, `skills/humanizer/SKILL.md`, v5.0.0.
- Last upstream commit to that file: `8ae163ecb5b4ff30fd9e8ab459563b70accde03f` (2026-12-13). Fetched 2026-12-17.
- License: MIT, copyright Siqi Chen. The full text is in `LICENSE`.
- Local changes: the "Local rules for agent-browser" section and the last sentence of the `description` field. Everything else is upstream text, unchanged.
- Not copied: the upstream `scripts/validate-package.py`, `tests/` and plugin manifests. They package the skill, and the skill text never tells an agent to run them.
- Why this skill: `evidence/writing-skill-bakeoff/REPORT.md`.

To update, fetch the new upstream `SKILL.md`, re-apply the local section, and rerun the bake-off scripts in `evidence/writing-skill-bakeoff/scripts/` if the rules changed a lot.
