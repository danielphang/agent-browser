# #270: t_abx.py fails each `ALL_CHECKS` name the run never reported

Closes #270. Round 1 (coder); the verifier, reviewer and gatekeeper rounds add their sections below.

## What changed

- `stealth-check/t_abx.py` ends `run_checks` with `fail_unreported()`. For each `ALL_CHECKS` name that no row in
  `RESULTS` carries, it adds a `FAIL` row and prints `FAIL <name> — not reported: nothing in the run checked it`. A
  `check_*` call dropped from `run_checks` now exits 1 and names each check it skipped. Before, the run printed fewer
  `PASS` lines and exited 0.
- The rows go through a new `record()`, the append-and-print half of `check()`. `check()` turns a focus or `frontmost`
  row into `NOT-EXERCISED` on a locked screen; `record()` does not, so a never-run focus check stays `FAIL`.
- Names match exactly. The issue suggested a prefix match, but `back`, `screenshot` and `delayed render: wait --text`
  each start other `ALL_CHECKS` names, so a reported `back: …` row would hide an unreported `back`. The one name not
  reported verbatim, `ALL_CHECKS[70]`, now reports under its own name with `--max 12000` or `--max 4000` at the head of
  its detail.
- `abx/tests/test_it_status.py`: three tests drive the harness module. README, the t_abx.py docstring and DECISIONS.md
  (#270 entry) describe the rule. No file under `abx/abx/` changes and no CDP method is added.

## Proof

- Tests first. At the tests commit `69d1b061` the three new tests fail, because `fail_unreported` does not exist
  (`r1-coder/red.txt`). At the branch head the full unit suite passes, 844 tests (`r1-coder/unit.txt`).
- The branch's own t_abx.py run reports every `ALL_CHECKS` name and adds no `FAIL`: 220 PASS, 0 FAIL, 6 not exercised,
  exit 0, the same counts as main's last runs (`r1-coder/integration.txt`).
- Done-when. In a scratch tree with `check_upload()` and `check_focus(launch_end)` removed from `run_checks`
  (`r1-coder/scratch-removed-calls.diff`), t_abx.py exits 1 with 31 `FAIL … not reported` lines and no other `FAIL`
  (`r1-coder/scratch-removed-calls.txt`). They name exactly `ALL_CHECKS[146..175]`, the upload checks, and
  `ALL_CHECKS[42]`, the focus-steal check (`r1-coder/scratch-unreported-check.txt`). The screen was locked, and the
  focus-steal row is `FAIL`.

## Test changes

After the tests commit, `stealth-check/t_abx.py` changes three existing lines (`r1-coder/tests-untouched.txt`):
`return ok` in `check()` moves below the new `record(...)` call, and the `ALL_CHECKS[70]` call moves ` --max {cap}`
from its name to the head of its detail. They await the r1 verifier's ruling. `abx/tests` changes only by added lines.

## Unproven / not exercised

- The focus checks of the branch run. The screen was locked (`r1-coder/screen-state.txt`, `com.apple.loginwindow`).
- The main-vs-branch regression run is left to the verifier.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["tests diff after the tests commit 69d1b061 (git diff 69d1b061 -- abx/tests stealth-check/t_abx.py): 17 added, 3 removed, all in stealth-check/t_abx.py", "focus checks of the branch run", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at branch head aad04018: 844 passed, exit 0 | pass | `r1-coder/unit.txt` |
| integration run t_abx.py on the branch (lane A2, at 6c73096d; later commits change only the docstring, README and DECISIONS): SUMMARY 220 PASS, 0 FAIL, 6 not exercised, 748 INFO, exit 0; no 'not reported' FAIL; every ALL_CHECKS name reported verbatim, including ALL_CHECKS[70] twice with --max 12000 and --max 4000 in the detail | pass | `r1-coder/integration.txt` |
| issue proof: scratch tree of 1d3c6aee (aad04018 adds only README and DECISIONS) with check_upload() and check_focus(launch_end) removed from run_checks (scratch-removed-calls.diff), on a locked screen: t_abx.py exits 1 with 31 FAIL 'not reported' lines, exactly ALL_CHECKS[146..175] (check_upload) and ALL_CHECKS[42] (check_focus, FAIL even though the lock makes it NOT-EXERCISED when it runs); no other FAIL | pass | `r1-coder/scratch-removed-calls.txt` |
| issue proof, name-by-name comparison of the scratch run's FAIL rows with the names the removed calls report (unreported.py) | pass | `r1-coder/scratch-unreported-check.txt` |
| tests diff after the tests commit 69d1b061 (git diff 69d1b061 -- abx/tests stealth-check/t_abx.py): 17 added, 3 removed, all in stealth-check/t_abx.py | not-exercised | tests-untouched.txt lists 3 changed lines that await the r1 verifier's ruling (the coder may not rule): check()'s 'return ok' moves below the new record(...) call, and the ALL_CHECKS[70] call drops its ' --max {cap}' name suffix and puts '--max {cap}' at the head of its detail. Reason for each: DECISIONS.md #270 entry |
| focus checks of the branch run | not-exercised | screen locked: screen-state.txt and screen-state-scratch.txt show com.apple.loginwindow; integration.txt lists the 6 lock NOT-EXERCISED rows, as on main |
| main-vs-branch regression run | not-exercised | left to the verifier. The coder ran the branch only. Main's last runs (evidence/issues/346-range-thumb-click/*/it/results.json) score 220 PASS, 6 not exercised, 748 INFO, the same counts as integration.txt |
