# #64 — stealth-check scripts default ABX_IT_BASE to one session's scratchpad

Closes #64

**Status: not merged (draft). The merge rule does not hold: there is no verifier verdict, and a test-file change has no ruling.**

## What changed

- `stealth-check/t_abx.py` and `stealth-check/t_profiles.py`: the `ABX_IT_BASE` default is now
  `Path(tempfile.gettempdir()) / "abx-it"` instead of a hard-coded `/private/tmp/claude-501/<session>/scratchpad/abx-it`
  path. `ABX_IT_BASE` still overrides it.
- `README.md` and `DESIGN-abx.md` list `t_profiles.py` next to `t_abx.py` and document `ABX_IT_BASE`.
- New unit test `abx/tests/test_it_scripts.py` pins both (red before: `r1-coder/red.txt`; green after: `r1-coder/unit.txt`).

## Proof

- Default resolution on the branch vs origin/main, plus the override, re-run independently by the reviewer:
  `r1-review/proof-default.txt` (branch: `SCRATCH=/tmp/abx-it` with `TMPDIR=/tmp/u2/`; main: the session scratchpad
  path; `ABX_IT_BASE=/tmp/custom` wins). The gatekeeper opened this file and it says what the verdict claims.
- Full unit suite, 193 passed: `r1-coder/unit.txt`, `r1-review/unit.txt`.

## Why it is not merged

1. **No verifier round.** No `r*-verifier/verdict.json` exists in this folder (`r1-gatekeeper/gates.txt`). Merge
   rule (1) needs the last verifier verdict to have no blocking finding and no failed check; with none, it cannot hold.
2. **Unruled test change (blocking, Severity rule e).** `stealth-check/t_abx.py` lines changed after the tests commit
   9649cf9 (import list and the `SCRATCH` default — `r1-review/tests-diff.txt`). The test-change rule says only that
   round's verifier rules it, in `DECISIONS.md`; `grep '#64' DECISIONS.md` exits 1 (`r1-gatekeeper/gates.txt`).
   The reviewer flagged this as RV1. Still unruled at the gatekeeper means blocking; the gatekeeper does not rule it
   in the verifier's place.

The change itself looks correct (coder and reviewer evidence agree); what is missing is process, not code. See
`POSTMORTEM.md`.

## Unproven / not-exercised

- `stealth-check/t_abx.py` integration run: not-exercised (not lane A; screen locked per `r1-coder/screen-state.txt`,
  `com.apple.loginwindow`). The change touches no browser, launch or focus code.
- No independent verifier tried to break the change.

## Open nits (from r1-review)

- RV1 — DECISIONS.md ruling for the `t_abx.py` change (now blocking at the gatekeeper, above).
- RV2 — `ABX_IT_BASE=''` resolves `SCRATCH` to `.` (pre-existing); fix: `os.environ.get("ABX_IT_BASE") or …`.
- RV3 — `DESIGN-abx.md:46` module-map row is one column wider than the others.

## Deferred

None filed: the PR is left open, so these nits stay with it for the next round.

## Decisions made without the user

- Left PR #99 as a draft instead of merging, because a verifier ruling is missing (the rules make it blocking).
- Outcome recorded as left-open rather than abandoned: the fix is one verifier round (ruling RV1 and the proof), not a
  different design.

## Checks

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
