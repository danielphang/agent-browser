# #29 — README: `/schedule` cannot drive the local agent Chrome

Closes #29 · PR #87

## What changed
Docs only (README.md, skills/browser/SKILL.md, DECISIONS.md). No code, test, CDP or TELLS change.
- README's "Across conversations, use `/loop` or `/schedule`" is replaced. It now says to leave a `/loop` running in an open session. For checks that must outlive the session, it says to have a local scheduler (cron/launchd) run
  `cd /path/to/agent-browser && PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH" claude -p "…" --allowedTools "Bash(uv run --project abx abx *)"`.
  The README explains each part. The skill loads only from the repo directory. cron's PATH has neither `claude` nor `uv`. A headless run cannot approve abx calls. It also explains why not to use `/schedule`: it starts a cloud agent, which cannot reach the local agent Chrome.
- skills/browser/SKILL.md "Recurring checks" gets the same "Never `/schedule`" clause, because an agent that sets up a recurring check reads only SKILL.md.

## Proof
- In the issue proof, `/schedule` appears on the branch only as a warning with its reason. On main it is still recommended (`r2-review/issue-proof.txt`).
- The literal README recipe was replayed in a cron-like environment (`env -i`, `PATH=/usr/bin:/bin`). The headless agent loaded the browser skill and ran `uv run --project abx abx --help` → `usage: abx`. The same recipe without `--allowedTools` → BLOCKED (`rvf1-verifier/cron-replay.txt`).
- The unit suite passes on the branch based on origin/main f9f4d38: 241 passed (`rebased-tests.txt`). Tests are untouched in every round.

## Unproven / not exercised
- `stealth-check/t_abx.py` was not run. The change is docs-only, another lane owned the ports, and the screen was locked (`gatekeeper/screen-state.txt`). No launch or focus code is touched, so no focus checks are owed.
- The main-vs-branch regression run was not exercised by the reviewers. r1-verifier ran it (`r1-verifier/regression-main-vs-branch.txt`): there is no executable difference.
- The absolute-path abx form being denied under the allow rule is an assumption. It has not been reproduced (see Deferred).

## Deferred → #120
- RVF1-N1 / R2-N2: the allow rule `Bash(uv run --project abx abx *)` does not cover SKILL.md's absolute-path form or its `ABX_AGENT=`-prefixed form. The `ABX_AGENT=` form is BLOCKED (`rvf1-coder/headless-allowedtools.txt`).
- R2-N1: the README "Across conversations" lead-in contradicts itself (`r2-review/issue-proof.txt`).

## Decisions made without you
- Added the `/schedule` clause to skills/browser/SKILL.md even though the issue named only README (DECISIONS.md #29). Undo: revert that line.
- The recipe pre-allows abx through `--allowedTools` for headless runs (review fix wave RV2-S1, DECISIONS.md #29).
- Merged before the loop cap with only nits open, deferred to #120 (DECISIONS.md #29).
- Merged without focus checks: the screen was locked and the change is docs-only.

## Gates
All verdicts gated (`gatekeeper/gates.txt`): every one passes, except review2, which was pass-with-fixes. Its should-fix, RV2-S1, was fixed in rvf1 and confirmed by rvf1-verifier.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-29-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["tests-first red run", "integration test (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| issue proof: README no longer recommends /schedule; README and SKILL.md mention it only as 'Not/Never /schedule' (grep) | pass | `r1-coder/grep-schedule.txt` |
| doc diff: README.md, skills/browser/SKILL.md, DECISIONS.md only | pass | `r1-coder/doc-diff.txt` |
| the suggested 'claude -p' exists in the local claude CLI (-p/--print) | pass | `r1-coder/claude-help-print.txt` |
| unit suite green (cd abx && uv run pytest -q): 191 passed | pass | `r1-coder/unit.txt` |
| no test file changed (abx/tests, stealth-check/t_abx.py) vs origin/main | pass | `r1-coder/test-diff.txt` |
| tests-first red run | not-exercised | Docs-only issue: no code changed, no failing test is possible for prose (per brief, docs-only skips tests). |
| integration test (stealth-check/t_abx.py) | not-exercised | Not run per brief (lane A owns its ports); no browser behaviour changed. Screen was locked (screen-state.txt: com.apple.loginwindow). |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-29-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration test (stealth-check/t_abx.py)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite green on the PR branch (cd abx && uv run pytest -q): 191 passed | pass | `r1-review/unit.txt` |
| tests untouched: git diff origin/main...HEAD -- abx/tests stealth-check/t_abx.py is empty | pass | `r1-review/test-diff.txt` |
| issue proof: main README:93 recommends /schedule; branch README and SKILL.md mention it only as 'Not/Never /schedule'; non-evidence diff is README, SKILL.md, DECISIONS.md only; claude CLI has -p/--print | pass | `r1-review/issue-proof.txt` |
| integration test (stealth-check/t_abx.py) | not-exercised | Docs-only PR, no browser behaviour changed; brief forbids running t_abx.py in this lane. |
| main-vs-branch regression run | not-exercised | No code changed (issue-proof.txt diff --stat: only README.md, SKILL.md, DECISIONS.md); nothing to regress. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-29-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration test (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch rebased onto origin/main f9f4d38 (cd abx && uv run pytest -q): 241 passed | pass | `r1-verifier/rebased-tests.txt` |
| tests untouched: git diff origin/main...HEAD -- abx/tests stealth-check/t_abx.py is empty (no ruling needed) | pass | `r1-verifier/test-diff.txt` |
| issue proof (Done-when): main README:93 recommends /schedule; on the branch README:94 and SKILL.md:180 mention it only as 'Not/Never /schedule' with the cloud-agent reason; /loop and a local cron/launchd + `claude -p` are named; claude 2.1.337 has -p/--print; /schedule = cloud agent per the #18 file on main and independently per this session's skill listing | pass | `r1-verifier/issue-proof-main-vs-branch.txt` |
| main-vs-branch regression run: no .py/abx/stealth-check/allowlist/TELLS difference, so code behaviour is identical; doc grep on both refs in issue-proof-main-vs-branch.txt shows the branch strictly better | pass | `r1-verifier/regression-main-vs-branch.txt` |
| integration test (stealth-check/t_abx.py) | not-exercised | Brief forbids it in this lane (lane A owns ports 9335); docs-only diff, no browser behaviour changed (regression-main-vs-branch.txt). |

### review2 — code-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-29-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["main-vs-branch regression run", "integration test (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch 8a5c087 (merge-base = origin/main f9f4d38, already rebased): cd abx && uv run pytest -q -> 241 passed | pass | `review2/unit.txt` |
| tests untouched: git diff origin/main...HEAD -- abx/tests stealth-check/t_abx.py empty; no change to abx/abx, test_allowlist.py or TELLS.md (no new CDP method/tell) | pass | `review2/test-diff.txt` |
| issue proof (Done-when): origin/main README.md:93 recommends /schedule; branch README.md:94 and SKILL.md:180 mention it only as 'Not/Never /schedule' with the cloud-agent reason; /loop and local cron/launchd + claude -p named; cited #18 evidence exists on main and says /schedule = cloud agent | pass | `review2/issue-proof.txt` |
| main-vs-branch regression run | not-exercised | Docs-only diff (test-diff.txt --stat: DECISIONS.md, README.md, SKILL.md); no code to regress. Verifier's r1-verifier/regression-main-vs-branch.txt covers the same HEAD content. |
| integration test (stealth-check/t_abx.py) | not-exercised | Brief forbids it in this lane (lane A owns port 9335); docs-only diff, no browser behaviour changed. |

Findings:
- **RV2-S1** (should-fix) The new recommended path for checks that outlive the session ('have a local scheduler (cron or launchd) start `claude -p "…"` on this Mac') does not work as written. (a) The browser skill is project-scoped: README.md:14-15 says Claude Code picks it up through `.claude/skills/browser` and README.md:35 says 'In Claude Code, from this directory'; there is no user-level ~/.claude/skills/browser, and cron/launchd start jobs in $HOME, so a scheduled `claude -p` does not load the skill or AGENTS.md. (b) `claude` is in ~/.local/bin, not on cron's default PATH (/usr/bin:/bin), so the literal command fails with not found. (c) Unreproduced: .claude/settings.json has no abx allow rule, so a headless run likely cannot approve its abx Bash calls. A user following the README gets a scheduled run that silently does nothing; this replaces the issue's wrong pointer with a different non-working one. — cron-recipe-gaps.txt ((a) and (b) reproduced: no user-level skill, README.md:35, claude not on cron PATH, 0 abx rules); r1-verifier/cron-path.txt; r1-verifier/headless-permissions.txt

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-29-review-fix-wave-1", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration test (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite green on branch containing origin/main f9f4d38 (cd abx && uv run pytest -q): 241 passed | pass | `rvf1-coder/unit.txt` |
| no test file changed (abx/tests, stealth-check/t_abx.py) vs origin/main | pass | `rvf1-coder/test-diff.txt` |
| issue proof: README recommends a local scheduler running claude -p, mentions /schedule only as 'Not /schedule' | pass | `rvf1-coder/issue-proof.txt` |
| integration test (stealth-check/t_abx.py) | not-exercised | Not run per brief (lane A owns its ports); docs-only change. Screen locked (screen-state.txt: com.apple.loginwindow). |

### rvf1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-29-review-fix-wave-1-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration test (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| RV2-S1 fixed: literal README.md:95 recipe run under a cron-like env (env -i, PATH=/usr/bin:/bin) from the repo dir; headless agent loaded the browser skill, ran `uv run --project abx abx --help` and got `usage: abx ...`; control without --allowedTools -> BLOCKED | pass | `rvf1-verifier/cron-replay.txt` |
| RV2-S1 premises the README parenthetical states: claude and uv absent from cron default PATH; skill only project-level (.claude/skills/browser), none at ~/.claude/skills | pass | `rvf1-verifier/recipe-claims.txt` |
| unit suite on branch rebased onto origin/main f9f4d38 (cd abx && uv run pytest -q): 241 passed | pass | `rvf1-verifier/rebased-tests.txt` |
| no test lines changed vs origin/main (abx/tests, stealth-check/t_abx.py) | pass | `rvf1-verifier/test-diff.txt` |
| integration test (stealth-check/t_abx.py) | not-exercised | Not run per brief (lane A owns its ports); change is docs-only (fix-diff.txt). Screen locked: screen-state.txt shows com.apple.loginwindow. |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "issue-29-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["main-vs-branch regression run", "integration test (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| branch already rebased: merge-base(HEAD 0490f15, origin/main) = origin/main f9f4d38, no rebase needed | pass | `r2-review/base.txt` |
| unit suite on branch: cd abx && uv run pytest -q -> 241 passed | pass | `r2-review/unit.txt` |
| tests/code untouched: git diff origin/main...HEAD --stat -- abx stealth-check TELLS.md is empty (no test change, no CDP method, no tell) | pass | `r2-review/test-diff.txt` |
| issue proof (Done-when): main README.md:93 recommends /schedule; branch README.md:97 and SKILL.md:180 mention it only as 'Not/Never /schedule' with the cloud-agent reason; /loop and local cron/launchd + claude -p named; claude --help has -p/--print and --allowedTools; cited #18 evidence exists on main; recipe replayed headlessly by rvf1-verifier (cron-replay.txt: usage: abx with rule, BLOCKED without) | pass | `r2-review/issue-proof.txt` |
| main-vs-branch regression run | not-exercised | Docs-only diff (test-diff.txt empty for abx/stealth-check); nothing executable to regress. Unit suite on branch covers main's code unchanged. |
| integration test (stealth-check/t_abx.py) | not-exercised | Brief forbids it in this lane (lane A owns ports); docs-only, no browser behaviour changed. |

### gatekeeper — gatekeeper round 1

gate: `{"gate": "pass", "stage": "issue-29-gatekeeper", "round": 1, "role": "gatekeeper", "failed_checks": [], "not_exercised": ["integration test (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| gate.py on every verdict.json: no fail, no invalid (review2 pass-with-fixes; its RV2-S1 fixed in rvf1, confirmed by rvf1-verifier) | pass | `gatekeeper/gates.txt` |
| unit suite on branch based on origin/main f9f4d38 (cd abx && uv run pytest -q): 241 passed, exit 0 | pass | `gatekeeper/rebased-tests.txt` |
| tests untouched: git diff origin/main --stat -- abx stealth-check TELLS.md is empty | pass | `gatekeeper/rebased-tests.txt` |
| integration test (stealth-check/t_abx.py) | not-exercised | Docs-only diff; brief excludes it (lane A owns ports); screen locked (screen-state.txt: com.apple.loginwindow). |
