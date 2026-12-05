# #64 — stealth-check scripts no longer default ABX_IT_BASE to one Claude session's scratchpad

Closes #64

## What changed

- `stealth-check/t_abx.py` and `stealth-check/t_profiles.py`: the `ABX_IT_BASE` default is now
  `Path(tempfile.gettempdir()) / "abx-it"` instead of a hard-coded `/private/tmp/claude-501/<session>/scratchpad/abx-it`
  path. `ABX_IT_BASE` still overrides it. Net: 6 lines removed, 2 added in the scripts.
- `README.md` documents `ABX_IT_BASE` and lists `t_profiles.py`; `DESIGN-abx.md` lists `t_profiles.py` in the module
  map (it does not document `ABX_IT_BASE`; #64 does not ask for that).
- New unit test `abx/tests/test_it_scripts.py` (31 lines, additions only) pins the default and the docs listing.
- No abx code, CDP method, allowlist, `TELLS.md` or skill change.

## Proof

- The new test was red before the fix (`r1-coder/red.txt`) and green after.
- Each script's real `SCRATCH` statement, with `ABX_IT_BASE` unset, resolves to `<gettempdir>/abx-it` on the branch
  (this TMPDIR and a simulated other user's TMPDIR) and to the session scratchpad on main; `ABX_IT_BASE=/tmp/custom`
  wins on both (`r1-verifier/proof-default.txt`, re-proved independently by importing both modules in
  `review2/proof-import.txt`).
- End to end: `t_profiles.py` with `ABX_IT_BASE` unset launches its throwaway Chromes under `$TMPDIR/abx-it` and passes
  16/16 on the branch (`r1-verifier/it-profiles-branch.txt`); main also 16/16 under the session scratchpad
  (`r1-verifier/it-profiles-main.txt`), so no regression.
- Full unit suite on the final branch (HEAD on origin/main `a1c5edc`), macOS: 346 passed (`r2-gatekeeper/rebased-tests.txt`).
- The `t_abx.py` lines changed after the tests commit are ruled Accepted in `DECISIONS.md` by the r1 verifier
  (`r1-verifier/tests-diff.txt`); `abx/tests/` is untouched since the tests commit.
- All verdicts gate `pass` (`r2-gatekeeper/gates.txt`).

## Unproven / not-exercised

- `stealth-check/t_abx.py` itself was not run on the final code: no agent on this issue was lane A, and the screen was
  locked (`r2-gatekeeper/screen-state.txt`: `com.apple.loginwindow`). Its only change is the `SCRATCH` default, proven
  above; the same default ran end to end in `t_profiles.py`.
- Focus / frontmost checks: not-exercised (screen locked). The diff touches no launch or focus code.

## Deferred

- #143 — RV2: `ABX_IT_BASE` set but empty resolves to `.` (pre-existing, same on main); RV3: DESIGN-abx.md module-map
  row misaligned by one column.

## Decisions made without you

- r1 verifier: the `t_abx.py` `SCRATCH`/import change after the tests commit is the issue's subject, not a weakening —
  Accepted (`DECISIONS.md`, "#64 test-change ruling").
- Gatekeeper: merged with only nits open, deferring RV2/RV3 to #143 rather than another fix round (`DECISIONS.md`).
- The loop-2 `POSTMORTEM.md` is kept and marked superseded.

## Checks by round

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-64-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration run stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red run of the new tests before the fix (tests commit 9649cf9) | pass | `r1-coder/red.txt` |
| full unit suite on the branch (193 passed) | pass | `r1-coder/unit.txt` |
| issue proof: ABX_IT_BASE default resolves under tempfile.gettempdir() on the branch, to the session scratchpad on main; override still wins | pass | `r1-coder/proof-default.txt` |
| both scripts import and parse args with ABX_IT_BASE unset (--help, exit 0) | pass | `r1-coder/scripts-help.txt` |
| tests-untouched diff since tests commit: abx/tests unchanged; stealth-check/t_abx.py changes only its import list and SCRATCH default, which is the issue's subject (verifier to rule in DECISIONS.md) | pass | `r1-coder/tests-diff.txt` |
| integration run stealth-check/t_abx.py | not-exercised | No browser behaviour changed (only the scratch base path); this agent is not lane A, so it may not take ports 9335/8771; screen is locked (screen-state.txt: com.apple.loginwindow). |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-64-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the branch, re-run by reviewer (193 passed) | pass | `r1-review/unit.txt` |
| issue proof, re-run independently: ABX_IT_BASE unset resolves to <gettempdir>/abx-it on the branch and to the session scratchpad on origin/main; ABX_IT_BASE override still wins | pass | `r1-review/proof-default.txt` |
| abx/tests unchanged since tests commit 9649cf9 (only stealth-check scripts changed after it) | pass | `r1-review/tests-diff.txt` |
| integration run stealth-check/t_abx.py | not-exercised | Reviewer is not lane A; change touches only the scratch base path, no browser behaviour; coder's screen-state.txt shows com.apple.loginwindow. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-64-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration run stealth-check/t_abx.py", "focus / frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the branch rebased onto origin/main a1c5edc (346 passed, macOS) | pass | `r1-verifier/rebased-tests.txt` |
| tests-untouched diff since rebased tests commit 11c102b: abx/tests unchanged; stealth-check/t_abx.py changes (import tempfile, SCRATCH default) ruled Accepted in DECISIONS.md by this verifier | pass | `r1-verifier/tests-diff.txt` |
| issue proof: each script's real SCRATCH statement with ABX_IT_BASE unset resolves to <gettempdir>/abx-it on the branch (this TMPDIR and a simulated other user's TMPDIR) and to the session scratchpad on main; ABX_IT_BASE=/tmp/custom wins on both | pass | `r1-verifier/proof-default.txt` |
| issue proof end to end: t_profiles.py with ABX_IT_BASE unset on the branch launches both throwaway Chromes with --user-data-dir under $TMPDIR/abx-it and passes 16/16 (local pages, ports 9336/9337/8781) | pass | `r1-verifier/it-profiles-branch.txt` |
| main-vs-branch regression run: same t_profiles.py on origin/main a1c5edc (detached worktree) passes 16/16 with run dir under the session scratchpad; branch is no worse (16/16) | pass | `r1-verifier/it-profiles-main.txt` |
| no abx code, CDP allowlist, TELLS.md or skill change; no hard-coded session path left in stealth-check/abx | pass | `r1-verifier/scope.txt` |
| integration run stealth-check/t_abx.py | not-exercised | This verifier is not lane A (t_abx.py ports 9335/8771 are single-lane). The change to t_abx.py is only the SCRATCH default, proven by proof-default.txt; the same default was exercised end to end with real Chromes by t_profiles.py (it-profiles-branch.txt). |
| focus / frontmost checks | not-exercised | screen locked: screen-state.txt and screen-state-before-it.txt show com.apple.loginwindow; t_profiles.py has no focus checks and this diff touches no launch or focus code. |

### review2 — code-reviewer round 2

gate: `{"gate": "pass", "stage": "issue-64-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the rebased branch (HEAD cb46ab6 on origin/main a1c5edc), macOS: 346 passed | pass | `review2/unit.txt` |
| tests-untouched diff since rebased tests commit 11c102b: abx/tests unchanged; stealth-check/t_abx.py changes only the import list and the SCRATCH default, ruled Accepted in DECISIONS.md by the r1 verifier | pass | `review2/tests-diff.txt` |
| issue proof, independent method (import both real modules): ABX_IT_BASE unset -> <gettempdir>/abx-it for this TMPDIR and for a different TMPDIR; ABX_IT_BASE=/tmp/r64-custom wins; no session/uid path | pass | `review2/proof-import.txt` |
| scope: no abx code, CDP allowlist, TELLS.md or skill change; no hard-coded session path left in stealth-check/ or abx/ | pass | `review2/scope.txt` |
| integration run stealth-check/t_abx.py | not-exercised | Reviewer is not lane A (ports 9335/8771 single-lane); screen locked (screen-state.txt: com.apple.loginwindow). The t_abx.py change is only the SCRATCH default (proof-import.txt); the verifier ran t_profiles.py end to end with the same default, 16/16 (r1-verifier/it-profiles-branch.txt). |

### r2-gatekeeper

| check | result | evidence file |
|---|---|---|
| full unit suite on the final branch (346 passed, macOS) | pass | `r2-gatekeeper/rebased-tests.txt` |
| gate.py on every verdict (all pass) | pass | `r2-gatekeeper/gates.txt` |

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SCTd1ZDCFZrWSTTpdRWBxU
