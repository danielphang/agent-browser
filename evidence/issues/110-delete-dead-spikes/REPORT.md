# #110 — Subtraction: delete dead spike scripts and PLAN.md (PR #121)

Closes #110 (parts 1 and 2; part 3 is tracked by open #111).

## What changed
- Deleted `stealth-check/t_patchright.py`, `t_pr2.py` and `t_zendriver.py`. They import patchright/zendriver, which
  `abx/pyproject.toml` does not declare, so they could not run (`r1-verifier/runnable-main.txt`), and nothing outside
  `evidence/` referenced them.
- Deleted `PLAN.md` (the v4 plan, "CLI on patchright", replaced by `DESIGN-abx.md`). Its mentions in `README.md` and
  `ACCEPTANCE.md:12` are gone, and `REPORT.md:59` now points at open #21.
- `stealth-check/rt_enable.py` was **kept**, although the issue listed it. The round-1 verifier (V1) showed it is the B1
  probe's positive control (`TESTS.md:19`): it is the only runnable proof that the `cdpNow` probe can fire.
  `TESTS.md:19` now names it.
- `DECISIONS.md` has a new entry, "Dead spike scripts and PLAN.md deleted (#110)". The non-evidence diff is +19/-110.
  No code, tests or CDP allowlist changed.

## Proof
- The files are gone and their names appear nowhere outside `evidence/` and the DECISIONS.md entry. Main and the branch
  were compared with the same grep (`r2-verifier/refs-main-vs-branch.txt`, `rf1-coder/refs-after.txt`).
- `rt_enable.py` still works end to end on a local probe page with a throwaway Chrome. The probe reads cdpNow
  false -> true -> false, the same on main and on the branch (`r2-verifier/b1-control-branch.txt`, `b1-control-main.txt`).
- The unit suite passes on main and on the branch (241 tests) and again after the rebase (`rebased-tests.txt`). No test
  line changed in any round, so there was nothing to rule under the test-change rule.
- All gates pass (`gates.txt`). The last verifier (`rvf1-verifier`) and last reviewer (`r2-review`) both say pass.

## Unproven / not-exercised
- The integration run (`stealth-check/t_abx.py`) was not run in any round. Lane A owned its ports and the screen was
  locked (`rvf1-verifier/screen-state.txt` = `com.apple.loginwindow`). The diff touches no abx, probe, server or
  `t_abx.py` code, and no launch or focus code.
- The tests-first red run was not exercised because this issue only deletes files and edits docs.

## Deferred
- Part 3 (moving raw evidence out of git) needs the operator's yes and is tracked by **#111**.
- **#122**: `t_b5.py` and `t_focus2.py` also import undeclared patchright but are cited as evidence (r1-review R2,
  r2-review RV2-2).
- **#123**: add a B1 positive control to `t_abx.py` so that `rt_enable.py` can be deleted (r1-verifier V1, CF1-N1).

## Decisions made without you
- `rt_enable.py` was kept against the issue's list, because it is the B1 positive control (V1). Undo: delete it and
  the `TESTS.md:19` mention.
- Part 3 was not done (the issue says it needs your yes) and is tracked by #111.
- Gatekeeper: `DECISIONS.md` now cites #122 and #123, and its evidence pointer now names the final-state file
  `rf1-coder/refs-after.txt` (r2-review RV2-1, a nit). The change is only to these records.
- Proposed issues that duplicated each other were filed once each. The proposed "part 3" issue was not filed because
  #111 already covers it.

## Checks by round

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-110-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["tests-first red run", "integration test (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| issue proof: the 5 files are gone and git grep for their names outside evidence/ (and the new DECISIONS.md entry) returns nothing | pass | `r1-coder/refs-after.txt` |
| before-state: the only references were PLAN.md mentions in ACCEPTANCE.md:12, README.md:165, REPORT.md:59 | pass | `r1-coder/refs-before.txt` |
| t_patchright/t_pr2/t_zendriver import packages abx/pyproject.toml does not declare (rt_enable imports only websockets, which is declared) | pass | `r1-coder/deps-check.txt` |
| unit suite green (cd abx && uv run pytest -q): 241 passed | pass | `r1-coder/unit.txt` |
| no test file changed (abx/tests, stealth-check/t_abx.py) vs origin/main | pass | `r1-coder/tests-diff.txt` |
| tests-first red run | not-exercised | Deletion/docs-only issue: no behaviour to test; per brief docs-only skips tests (proof = diff + grep). |
| integration test (stealth-check/t_abx.py) | not-exercised | Not run per brief (lane A owns its ports); no abx code or browser behaviour changed; deleted scripts are not imported by t_abx.py. Screen locked (screen-state.txt: com.apple.loginwindow). |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-110-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch (cd abx && uv run pytest -q): 241 passed | pass | `r1-verifier/unit-branch.txt` |
| main-vs-branch regression: unit suite on origin/main 2ce2794 (git archive) also 241 passed; same reproduction (refs grep + file presence) on both refs: main has the 5 files and 3 PLAN.md mentions, branch has none outside DECISIONS.md | pass | `r1-verifier/unit-main.txt` |
| issue proof (Done-when parts 1+2): the 5 files are absent on HEAD; git grep for their names outside evidence/ returns only the new DECISIONS.md entry; README.md and ACCEPTANCE.md PLAN.md mentions removed | pass | `r1-verifier/refs-main-vs-branch.txt` |
| issue claim re-checked: main's t_patchright/t_pr2/t_zendriver fail to import in the project env (ModuleNotFoundError patchright/zendriver); rt_enable imports fine (runnable) | pass | `r1-verifier/runnable-main.txt` |
| tests untouched and no abx/skill/probe code changed vs origin/main | pass | `r1-verifier/tests-and-code-untouched.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | Not run per brief (lane A owns ports 9335/probe); diff touches no abx, probe or t_abx.py code (tests-and-code-untouched.txt). Screen locked: screen-state.txt = com.apple.loginwindow. |

Findings:
- **V1** (should-fix) rt_enable.py is not dead: it is the positive control behind TESTS.md:19 ('Raw websocket sends Runtime.enable for 4 s (positive control) ... probe works'), the only evidence the B1 cdpNow probe can fire. t_abx.py has controls for A11 and B3 only; its B1 check (t_abx.py:710) is negative-only, so after this PR the repo has no runnable way to show 'probe: no cdpNow/cdpEver' is not passing because the probe is blind. DECISIONS.md calls it 'unreferenced'; it is referenced by function, not by filename. Not blocking: no tell, no behaviour change, recoverable from history. — f1-rt_enable-is-b1-positive-control.txt

### rf1-coder — coder (fix wave 1) round 2

gate: `{"gate": "pass", "stage": "issue-110-code", "round": 2, "role": "coder (fix wave 1)", "failed_checks": [], "not_exercised": ["integration test (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V1 fix: stealth-check/rt_enable.py restored byte-identical to origin/main | pass | `rf1-coder/restore.txt` |
| issue proof: t_patchright/t_pr2/t_zendriver and PLAN.md absent and unreferenced outside evidence/ and DECISIONS.md; rt_enable.py present and named in TESTS.md:19 | pass | `rf1-coder/refs-after.txt` |
| DECISIONS.md wording corrected and TESTS.md:19 names the control script | pass | `rf1-coder/doc-diff.txt` |
| unit suite green (cd abx && uv run pytest -q): 241 passed | pass | `rf1-coder/unit.txt` |
| no test line changed since the round-1 commit (abx/tests, stealth-check/t_abx.py) | pass | `rf1-coder/tests-diff.txt` |
| integration test (stealth-check/t_abx.py) | not-exercised | Not run per brief (lane A owns its ports); docs plus restoring an unchanged script, no abx code touched. |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-110-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD d70ec1d (cd abx && uv run pytest -q): 241 passed, exit 0 | pass | `r2-verifier/unit-branch.txt` |
| main-vs-branch regression, unit suite: origin/main 2ce2794 via git archive also 241 passed, exit 0 (branch not worse) | pass | `r2-verifier/unit-main.txt` |
| main-vs-branch regression, same reproduction on both refs: main has the 4 scripts + PLAN.md and 3 PLAN.md mentions; HEAD has t_patchright/t_pr2/t_zendriver/PLAN.md absent, rt_enable.py present and byte-identical to main, the only name hits outside evidence/ are the DECISIONS.md entry and TESTS.md:19 | pass | `r2-verifier/refs-main-vs-branch.txt` |
| issue proof as amended by V1 (Done-when a+b): files gone and unreferenced outside evidence/ except DECISIONS.md; rt_enable.py kept and named in TESTS.md:19 | pass | `r2-verifier/refs-main-vs-branch.txt` |
| V1 fix proven end to end on a local page: throwaway Chrome (scratch profile) on 9333, probe server on 8799, tag=baseline page from stealth-check/www; the branch's restored rt_enable.py exits 0 and the probe logs cdpNow=false before, cdpNow=true while Runtime.enable is held, false after disconnect (cdpEver stays true) - matches TESTS.md:19 | pass | `r2-verifier/b1-control-branch.txt` |
| main-vs-branch regression of the same B1 control: main's rt_enable.py (same sha afcdaa7) gives the identical false/true/false pattern | pass | `r2-verifier/b1-control-main.txt` |
| tests and abx/skill/probe code untouched vs origin/main and within fix wave e7fb1ec..d70ec1d (no test line removed or changed, so no DECISIONS.md ruling needed) | pass | `r2-verifier/tests-and-code-untouched.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | Not run per brief (lane A owns ports 9335/probe server); diff touches no abx, probe or t_abx.py code (tests-and-code-untouched.txt). Screen locked: screen-state.txt = com.apple.loginwindow, so focus checks would be not-exercised anyway. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-110-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on PR head ca0961b (cd abx && uv run pytest -q): 241 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests and abx/skill/probe/t_abx.py code untouched vs origin/main; test_allowlist.py unchanged (no CDP method added) | pass | `r1-review/tests-and-code-untouched.txt` |
| issue proof parts 1+2 (as amended by V1): t_patchright/t_pr2/t_zendriver/PLAN.md absent; their names only in the DECISIONS.md entry; rt_enable.py present, byte-identical to main, named in TESTS.md:19; REPORT.md:59 now points at open issue #21 | pass | `r1-review/issue-proof.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | Not run per brief (lane A owns the ports); diff touches no abx, probe, server or t_abx.py code (tests-and-code-untouched.txt), so no browser behaviour changed. |

Findings:
- **R1** (should-fix) Part 3 of #110 is recorded as 'left on the issue for the operator', but the PR says 'Closes #110', so on merge the issue that holds part 3 is closed and the only durable record points at a closed issue. Part 3 is actually tracked by open #111, which neither DECISIONS.md nor the PR body cites (the PR says 'Proposed as its own issue'). Same as verifier V2, still open at head ca0961b; raised to should-fix because the decision log is the cold reader's pointer and becomes wrong the moment the PR merges. One-line fix. — f1-part3-pointer.txt

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-fix-wave", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (241 passed) | pass | `rvf1-coder/unit.txt` |
| tests unchanged vs origin/main (empty diff) | pass | `rvf1-coder/tests-diff.txt` |
| R1: DECISIONS.md cites #111 for part 3 | pass | `rvf1-coder/r1-fix.txt` |
| R1: PR #121 body cites #111 in Closes line and Decisions section (live body read back) | pass | `rvf1-coder/pr-body-live.md` |
| integration t_abx.py | not-exercised | docs-only change; lane A owns the ports; task forbids running it |

### rvf1-verifier — verifier round 3

gate: `{"gate": "pass", "stage": "issue-110-verify", "round": 3, "role": "verifier", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1 fixed: DECISIONS.md:233 now cites '#111 (open)'; 'left on the issue' gone; live PR #121 body cites open #111 in the Closes line and the Part 3 decision; 'Proposed as its own issue' gone; #111 is OPEN | pass | `rvf1-verifier/r1-check.txt` |
| unit suite on branch HEAD 6397cf3 (cd abx && uv run pytest -q): 241 passed, exit 0 (same count as r2-verifier main and branch) | pass | `rvf1-verifier/unit.txt` |
| tests and abx/skill code untouched: fix wave changes only DECISIONS.md (1 line) plus rvf1-coder evidence; origin/main...HEAD diff on abx/tests, abx/abx, skills, stealth-check/t_abx.py is empty | pass | `rvf1-verifier/tests-and-code-untouched.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | Not run per brief (lane A owns the ports); fix is a one-line doc change. Screen locked (screen-state.txt = com.apple.loginwindow). |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "issue-110-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on PR head ad6d6e5 (cd abx && uv run pytest -q): 241 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests and abx/skills/probe/server/t_abx.py untouched vs origin/main; test_allowlist.py diff empty (no CDP method added); branch 0 commits behind origin/main | pass | `r2-review/tests-and-code-untouched.txt` |
| issue proof parts 1+2 (as amended by V1): t_patchright/t_pr2/t_zendriver/PLAN.md absent; names only in the DECISIONS.md entry; rt_enable.py present, byte-identical to main, named in TESTS.md:19 with the port (9333) and tag (baseline) the script actually uses; REPORT.md:59 -> open #21 (warm-up); part 3 -> open #111 | pass | `r2-review/issue-proof.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | Not run per brief (lane A owns the ports); diff touches no abx, probe, server or t_abx.py code (tests-and-code-untouched.txt). Screen locked: screen-state.txt = com.apple.loginwindow. |
