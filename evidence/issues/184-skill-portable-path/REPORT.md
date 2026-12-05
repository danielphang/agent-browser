# #184 Report: SKILL.md setup works from any clone; act list names all nine commands

## What changed
- `skills/browser/SKILL.md` setup: the hardcoded `/Users/dphang/dev/agent-browser` is gone. The root is now
  `realpath <this skill's directory>/../..`, written `<root>`, and the uv and install commands use `<root>/abx`.
- `skills/browser/SKILL.md` output section: "Every act command" lists `open click hover type select press scroll upload
  back`, the nine commands built on the `act` parent (paced, take `--dialog`, print `url=`).
- `DECISIONS.md`: why `realpath` and not the issue's "two directories above SKILL.md".

## Root cause beyond the issue
Claude Code reports this skill's base directory as the committed `.claude/skills/browser` link
(`r1-coder/skill-base-dir.txt`). uv resolves `..` in `--project` lexically, so `<link>/../../abx` is `.claude/abx` and
uv exits 2 (`r1-coder/main-repro.txt` §4). main's own fallback sentence ("two levels above this file") had this fault,
and the issue's proposed wording would have kept it. `realpath` follows the link.

## Proof
On a clone of the branch at another path, the documented root line gives the clone's root from both the link and the
real directory, and `uv run --project <root>/abx abx --help` exits 0 and imports the clone's abx
(`r1-coder/proof-copy.txt`). The same commands on a copy of main fail where the branch passes, with no row the other
way (`r1-coder/main-vs-branch.txt`). `r1-coder/check_act_list.py` compares the SKILL.md list with the parser.

## Unproven / not-exercised
- `uv tool install --editable <root>/abx` was not run: it would change the user's global uv tools.
- Integration `t_abx.py`: not run; nothing in the browser path changed.

## Decisions made without you
- `realpath` over the issue's "two directories above SKILL.md" (`DECISIONS.md`, #184 entry).

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-184-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration t_abx.py", "uv tool install --editable <root>/abx"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at fd8322f: 498 passed | pass | `r1-coder/unit.txt` |
| tests untouched: docs-only, no tests commit; git diff origin/main -- abx/tests stealth-check/t_abx.py is empty | pass | `r1-coder/tests-diff.txt` |
| issue proof 1: grep -n '/Users/' skills/browser/SKILL.md prints nothing (exit 1) | pass | `r1-coder/proof-copy.txt` |
| issue proof 2: in a clone of the branch at another path, realpath <skill dir>/../.. gives the clone's root from both the .claude/skills/browser link and skills/browser; uv run --project <root>/abx abx --help exits 0 from /, imports abx from the clone; uv run --project abx abx --help from the root exits 0 | pass | `r1-coder/proof-copy.txt` |
| issue proof 3: SKILL.md act list == parser commands with the act parent (open click hover type select press scroll upload back), check_act_list.py exit 0; matches the 9 parents=[act] lines | pass | `r1-coder/act-list.txt` |
| main vs branch, same commands on a main copy and a branch clone away from the original checkout: main fails the user-path count, the link-relative root (uv exit 2) and the act list; the branch passes all; no row where main passes and the branch fails | pass | `r1-coder/main-vs-branch.txt` |
| integration t_abx.py | not-exercised | docs-only change (SKILL.md, DECISIONS.md); no browser behaviour changed, and this lane may not run t_abx.py (lane A owns its ports) |
| uv tool install --editable <root>/abx | not-exercised | not run: it installs into the user's global uv tools. Its argument is the same <root>/abx project dir that issue proof 2 ran uv against (proof-copy.txt section 6 lists <root>/abx/pyproject.toml) |
