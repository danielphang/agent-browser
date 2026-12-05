# #184 SKILL.md hardcodes one checkout's path for running abx, and its act-command list omits select and upload

**Goal.** An agent that loads `skills/browser/SKILL.md` from any clone, at any path, gets a setup command that starts
that clone's abx. Today the primary command is `uv run --project /Users/dphang/dev/agent-browser/abx abx …`: on another
machine uv cannot find the project, and on this machine a second clone silently runs the first clone's code. The
fallback hint ("the directory two levels above this file") is also wrong where it matters most: Claude Code reports
this skill's base directory as the `.claude/skills/browser` link, uv normalizes `..` without following the link, and
two levels above the link is `.claude/`. Second, the "Every act command (…)" list names seven of the nine commands
that run through `act()`; `select` and `upload` are missing, so agents cannot tell they print `url=` and take
`--dialog accept`.

**Smallest change.** Docs only, in `skills/browser/SKILL.md`: name the repo root as `<root>`, found with
`realpath <this skill's directory>/../..` (realpath follows the link), use `<root>/abx` in the uv and install lines,
and list all nine act commands in parser order.

**Out of scope.** Code, tests, README (it already uses repo-relative commands), the dev-only
`dev-skills/devel-loop-workflow/scripts/burn-down.js` default repo path, the intro sentence at SKILL.md:11 (a summary,
not a complete list).

**Done when / proof.**
- `grep -n '/Users/' skills/browser/SKILL.md` prints nothing.
- In a clone of the branch at another path, the documented root line run on the `.claude/skills/browser` link and on
  `skills/browser` both print the clone's root, and `uv run --project <root>/abx abx --help` (from `/`) and
  `uv run --project abx abx --help` (from the root) exit 0 and import abx from the clone.
- The SKILL.md act list equals the parser's commands that take the `act` parent (`--dialog`): a script that reads
  both fails on main (missing select, upload) and passes on the branch.
- Unit suite green; no test file changed.

**Tier.** small (one doc file, no CDP method, no input or stealth behaviour).
