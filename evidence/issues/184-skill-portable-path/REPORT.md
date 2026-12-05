# #184 Report: SKILL.md setup works from any clone; act list names all nine commands

## What changed
- `skills/browser/SKILL.md` setup: the hardcoded `/Users/dphang/dev/agent-browser` is gone. The root is now
  `realpath "<this skill's directory>/../.."`, written `<root>`, and the uv and install commands use `"<root>/abx"`.
  The placeholders are quoted so a clone path with a space works (r1 review RV1, fixed in 411d3cd).
- `skills/browser/SKILL.md:105`: "Every act command" lists `open click hover type select press scroll upload back`,
  the nine parsers built on the `act` parent (paced, take `--dialog`, print `url=`).
- `DECISIONS.md`: why `realpath` and not the issue's "two directories above SKILL.md".
- No code, no test, no CDP method changed. Outside `evidence/` the diff is SKILL.md and DECISIONS.md only
  (`r2-review/tests-diff.txt`).

## Root cause beyond the issue
Claude Code reports this skill's base directory as the committed `.claude/skills/browser` link
(`r1-coder/skill-base-dir.txt`). uv resolves `..` in `--project` lexically, so `<link>/../../abx` is `.claude/abx` and
uv exits 2 (`r1-coder/main-repro.txt` §4). main's own fallback sentence ("two levels above this file") had this fault,
and the issue's proposed wording would have kept it. `realpath` follows the link.

## Proof (Done-when at the final code)
- `grep -n '/Users/' skills/browser/SKILL.md` exits 1 (`r2-review/done-when.txt`).
- On a `git archive` copy of the final code at a path with a space, reached through the real `.claude/skills/browser`
  link and run from `/`: `realpath "<link>/../.."` prints the copy root, `uv run --project "<root>/abx" abx --help`
  exits 0 and imports abx from the copy (`r2-review/done-when.txt`). `uv tool install --editable "<root>/abx"` into
  a scratch `UV_TOOL_DIR` exits 0 and the installed abx runs (`rvf1-verifier/fixed-head.txt`).
- SKILL.md's act list equals the parser's nine `parents=[act]` commands in order (`r2-review/done-when.txt`,
  `r1-coder/act-list.txt`).
- Regression: the same commands fail on main and pass on the branch, with no row the other way
  (`r1-verifier/main-vs-branch.txt`). The pre-quote head cea23d8 fails all three setup lines on a space path, the
  final code passes all three (`rvf1-verifier/prefix-cea23d8.txt`).
- Unit suite: 498 passed in every round (`r2-review/unit.txt`), and after merging `origin/main` (`rebased-tests.txt`).
- Tests untouched: no test line added, removed or changed on the branch (`r2-review/tests-diff.txt`). No ruling needed.
- Gates for every round: `gates.txt`.

## Unproven / not-exercised
- Integration `t_abx.py`: not run. The diff is docs only, lane A owns its ports in this loop, and the screen was locked
  (`r2-review/screen-state.txt`: `com.apple.loginwindow`). The focus checks were not exercised; the diff does not
  touch launch or focus code.
- The setup lines were run by hand-filled placeholders, not by a naive agent reading SKILL.md on a real site
  (no acceptance run; the change is not site behaviour).

## Review findings and how they closed
- RV1 (should-fix, unquoted placeholders): fixed in 411d3cd, re-verified by `rvf1-verifier`.
- RV2 (nit) and R2-1 (should-fix, this report was stale): closed by this rewrite, which the gatekeeper writes. It
  quotes the forms, drops the tool install from Unproven and carries tables for every round.
- R2-2 (nit, DECISIONS.md cited `skill-base-dir.txt` and `main-repro.txt` without their folder): the gatekeeper added
  `r1-coder/` to both citations. Evidence-path wording only; not re-reviewed.
- C2 (nit, nothing keeps the act list in step with the parser): deferred to a follow-up issue (see Deferred).

## Deferred
- C2 / reviewer follow-up: a unit test that keeps SKILL.md's act list equal to the parser's act commands,
  filed as #197.

## Decisions made without you
- `realpath` over the issue's "two directories above SKILL.md" (`DECISIONS.md`, #184 entry).
- The gatekeeper closed R2-1 and R2-2 itself (this report; two citation paths in DECISIONS.md) instead of a further
  coder round. Both are evidence wording, not behaviour. Undo: revert the gatekeeper commit.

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

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-184-verifier", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 2a49466: 498 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| tests untouched: origin/main..HEAD changes nothing under abx/ or stealth-check/; tests log -p is 0 lines; no test line to rule | pass | `r1-verifier/tests-diff.txt` |
| issue proof (Done-when) on a copy of HEAD at a path with a space: grep '/Users/' SKILL.md empty; realpath <skill dir>/../.. gives the copy's root from the in-repo .claude link, the real dir and a user-level ~/.claude/skills/browser link; uv run --project <root>/abx abx --help exits 0 from / and imports abx from the copy; from the root uv run --project abx exits 0; act list == parser's 9 act-parent commands | pass | `r1-verifier/branch-run.txt` |
| main vs branch, same verify.sh: main fails grep, root from the in-repo link, root from a user-level link, its absolute-path command (runs the original checkout's abx, not the copy's) and the act list; branch passes all; no row main passes and branch fails | pass | `r1-verifier/main-vs-branch.txt` |
| uv tool install --editable <root>/abx into a scratch UV_TOOL_DIR/UV_TOOL_BIN_DIR: exit 0, installed abx --help exits 0, imports from the copy; global uv tools unchanged | pass | `r1-verifier/tool-install.txt` |
| integration t_abx.py | not-exercised | docs-only diff (tests-diff.txt: nothing under abx/ or stealth-check/); lane A owns its ports; screen locked (screen-state.txt: com.apple.loginwindow) |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-184-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 6d2009a: 498 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests untouched: git log -p --first-parent --no-merges origin/main..HEAD -- abx/tests stealth-check/t_abx.py is 0 lines; non-evidence diff is SKILL.md and DECISIONS.md only | pass | `r1-review/tests-diff.txt` |
| issue Done-when, re-run by the reviewer on a git-archive copy of HEAD at another path: grep '/Users/' SKILL.md exit 1; realpath <link>/../.. gives the copy's root; uv run --project "<root>/abx" abx --help exits 0 and imports abx from the copy; lexical <link>/../../abx exits 2 as the doc warns; act list equals the 9 parents=[act] subcommands in parser order | pass | `r1-review/done-when.txt` |
| integration t_abx.py | not-exercised | docs-only diff (tests-diff.txt: no file under abx/ or stealth-check/ changed); lane A owns its ports |

Findings:
- **RV1** (should-fix) The new placeholders are unquoted: `realpath <this skill's directory>/../..`, `uv run --project <root>/abx abx …`, `uv tool install --editable <root>/abx`. The PR's goal is a setup that works from any clone at any path, but an agent filling them in literally on a clone whose path has a space (e.g. ~/My Projects/agent-browser) gets realpath exit 1 and uv exit 2. Quoted, both work. Raised from the verifier's nit V1 because it is exactly the case the PR claims to fix, and the fix is six quote marks. — space-path.txt (unquoted realpath exit 1, unquoted uv exit 2, quoted uv exit 0); ../r1-verifier/branch-run.txt section 5

### rvf1-coder — coder (review fix wave 1) round 2

gate: `{"gate": "pass", "stage": "issue-184-coder", "round": 2, "role": "coder (review fix wave 1)", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at the fix: 498 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| tests untouched: git log -p --first-parent --no-merges origin/main..HEAD -- abx/tests stealth-check/t_abx.py is 0 lines and this wave's diff touches only SKILL.md and DECISIONS.md | pass | `rvf1-coder/tests-diff.txt` |
| issue Done-when on the fixed SKILL.md: grep '/Users/' exit 1; act list equals the 9 parents=[act] commands (check_act_list.py exit 0) | pass | `rvf1-coder/done-when.txt` |
| issue Done-when, documented commands from a copy at another path whose name has a space ('My Projects/agent-browser'), each line taken verbatim from SKILL.md and pasted into sh with the placeholders filled in literally: realpath exit 0 and prints the copy root; uv run --project "<root>/abx" abx --help exit 0; uv tool install --editable "<root>/abx" exit 0 into a scratch UV_TOOL_DIR and the installed abx --help exits 0; user's global uv tools have no abx | pass | `rvf1-coder/space-path-after.txt` |
| regression run, prior branch head cea23d8 vs this fix, same script on the same kind of copy: before 0/3 lines pass (realpath exit 1, uv run exit 2, uv tool install exit 2), after 3/3; no line passes before and fails after | pass | `rvf1-coder/before-vs-after.txt` |
| integration t_abx.py | not-exercised | docs-only change (tests-diff.txt: SKILL.md and DECISIONS.md only); lane A owns its ports; screen locked (screen-state.txt: com.apple.loginwindow) |

### rvf1-verifier — verifier (re-check after review fix wave 1) round 2

gate: `{"gate": "pass", "stage": "issue-184-verify", "round": 2, "role": "verifier (re-check after review fix wave 1)", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| RV1 fixed: at HEAD ac4a97e, each SKILL.md setup line (extracted by grep from the backticks, placeholders filled literally) run in a fresh sh from / on a copy at '<scratch>/HEAD/Path With Space/agent-browser' whose .claude/skills/browser is the real link: realpath exit 0 and prints the copy root; uv run --project "<root>/abx" abx --help exit 0; uv tool install --editable "<root>/abx" exit 0 into a scratch UV_TOOL_DIR and the installed abx --help exit 0 | pass | `rvf1-verifier/fixed-head.txt` |
| regression run, pre-fix head cea23d8 vs HEAD ac4a97e, same script: before realpath exit 1, uv run exit 2, uv tool install exit 2; after all three exit 0; no line passes before and fails after | pass | `rvf1-verifier/prefix-cea23d8.txt` |
| unit suite at HEAD ac4a97e: 498 passed, exit 0 (same 498 as r1-coder, r1-verifier, rvf1-coder; docs-only wave) | pass | `rvf1-verifier/unit.txt` |
| tests untouched: git log -p --first-parent --no-merges origin/main..HEAD -- abx/tests stealth-check/t_abx.py is 0 lines, no merge commits on the branch; fix wave 1 changes only SKILL.md (6 lines) and DECISIONS.md (6 lines) outside evidence/ | pass | `rvf1-verifier/tests-diff.txt` |
| issue Done-when at HEAD: grep /Users/ in SKILL.md exit 1; SKILL.md:105 lists open click hover type select press scroll upload back, the 9 parents=[act] parsers in cli.py; no unquoted <placeholder> after realpath/--project/--editable in SKILL.md, README.md, AGENTS.md; user's global uv tools have no abx | pass | `rvf1-verifier/done-when.txt` |
| integration t_abx.py | not-exercised | docs-only fix wave (tests-diff.txt); lane A owns its ports per the brief; screen locked (screen-state.txt: com.apple.loginwindow) |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-184-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["main-vs-branch regression run", "integration t_abx.py"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 9f15743: 498 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests untouched: no merge commits on the branch; git log -p --first-parent --no-merges origin/main..HEAD -- abx/tests stealth-check/t_abx.py is 0 lines; outside evidence/ the PR changes only SKILL.md (+6/-5) and DECISIONS.md (+10) | pass | `r2-review/tests-diff.txt` |
| issue Done-when, re-run by this reviewer on a git-archive copy of HEAD at '<scratch>/Some Dir/agent-browser' through the real .claude/skills/browser link, from /: grep '/Users/' SKILL.md exit 1; realpath "<link>/../.." exit 0 and equals the copy root; uv run --project "<root>/abx" abx --help exit 0 and imports abx from the copy; the lexical <link>/../../abx form the doc warns against exits 2; SKILL.md act list equals the 9 parents=[act] parsers in cli.py order | pass | `r2-review/done-when.txt` |
| main-vs-branch regression run | not-exercised | not re-run in review: this round adds no code; r1-verifier/main-vs-branch.txt (main fails, branch passes, no reverse row) and rvf1-verifier/prefix-cea23d8.txt (pre-fix head 0/3, HEAD 3/3) cover it, and I opened fixed-head.txt to confirm |
| integration t_abx.py | not-exercised | docs-only diff (tests-diff.txt); lane A owns its ports per the brief; screen locked (screen-state.txt: com.apple.loginwindow) |

Findings:
- **R2-1** (should-fix) REPORT.md describes the pre-fix head, not the PR. Line 5 gives the setup unquoted (`realpath <this skill's directory>/../..`, `<root>/abx`) while SKILL.md:18,23,25 now quote it; line 23 and table row 42 still say `uv tool install --editable` was not run, but rvf1-coder/space-path-after.txt and rvf1-verifier/fixed-head.txt ran it (exit 0 into a scratch UV_TOOL_DIR); the tables stop at r1-coder, so no REPORT row proves the Done-when at the final head (merge rule 4). This is r1 nit RV2 left unaddressed after the fix wave; the PR body links this file as the full report. — REPORT.md lines 5, 23, 31, 42 (grep in this review); ../rvf1-verifier/fixed-head.txt shows the quoted lines and the tool install at exit 0
