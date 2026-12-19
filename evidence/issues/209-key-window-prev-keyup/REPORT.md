# #209 report: a command's event window in the integration harness opens at the command's start

## What changed
- `stealth-check/t_abx.py`: `in_window` counts the probe page's events from the command's `t0` to 300 ms after its
  `t1`. Before, the window opened 300 ms before `t0`. One line changed. It covers `keys_in`, `clicks_in`, the range
  check's change events and the non-ASCII check's input events.
- Tests first, in their own commit (31cadfe5): `abx/tests/test_it_key_window.py` loads the harness and writes a probe
  log in which the previous command's last keyup, and in a second case its last mousedown, sits 250 ms before `t0`.
  `keys_in` and `clicks_in` must list the command's own events and nothing else.
- `DECISIONS.md`: the #209 entry. abx, `README.md`, `skills/browser/SKILL.md`, `TELLS.md` and the CDP allowlist are
  unchanged.

## Proof (Done-when)
| claim | evidence |
|---|---|
| On main's harness both new cases fail: `keys_in` lists `('u', 'e', 'latefield')` from before `t0`, and `clicks_in` lists the previous mousedown on `lateicon` | `r1-coder/red.txt` |
| With the fix both pass, and the full unit suite passes (912) | `r1-coder/unit.txt` |
| A replay of 393 recorded `t_abx.py` runs through main's and the branch's harness: main reproduces all 83 recorded focusable-icon FAILs (#164 V1) and 51 of the 52 custom-select FAILs (#164 RV1), each with the previous command's last key first in its key list. The branch passes those 134 with only the command's own keys. The other custom-select FAIL comes from a red run that sent no keys and fails on both | `r1-coder/replay.txt`, `r1-coder/replay_key_window.py` |
| Over every command of those runs, the branch drops 1925 key and click events that main counted, and each one falls inside the previous command's window. The earliest event the branch counts for any command came 116 ms after its `t0` | `r1-coder/replay.txt` |
| Integration on lane A2, run with the fix before its commit (its `t_abx.py` is the same as fix commit 9dff0a91): 230 PASS, 0 FAIL, 11 not exercised (screen lock), exit 0 | `r1-coder/integration.txt` |

## Unproven or not exercised
- Focus and frontmost checks: the screen was locked (`r1-coder/screen-state.txt`). The diff does not touch launch or
  focus code.
- The integration run passed the two `type` checks, but its replay through main's harness shows no stray keyup in
  their windows, so that run did not exercise the race (`r1-coder/replay-this-run.txt`). The recorded-run replay
  covers it.
- The replay reads each run's whole probe log at the end of the run. In 2 runs recorded as PASS, main's harness
  replays the custom-select check as FAIL with the previous keyup in its window; the branch passes them. A record
  that reached the log after the check read it would explain this (inferred, not measured).
- The fix changes one line of `stealth-check/t_abx.py` after the tests commit (`r1-coder/tests-diff.txt`). It needs a
  verifier's ruling in `DECISIONS.md`.

## Decisions made without you
- The fix goes in `in_window`, so it covers every caller. Filtering keys to the checked field would have let a key
  that lands in the wrong field pass the focusable-icon check (`DECISIONS.md`, #209 entry).

## Rounds
### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-209-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run (launch restore, no focus steal, new-tab restore, tabs frontmost, prerender)", "tests diff after the tests commit 31cadfe5 (git diff 31cadfe5 -- abx/tests stealth-check/t_abx.py): abx/tests untouched; stealth-check/t_abx.py 1 changed line (in_window drops ` - pad_ms` from the window's start)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: 31cadfe5 adds abx/tests/test_it_key_window.py alone. On main's harness both cases fail for the reason the issue names: keys_in lists the previous command's keyup ('u', 'e', 'latefield') stamped 250 ms before t0, and clicks_in lists the previous mousedown on lateicon | pass | `r1-coder/red.txt` |
| full unit suite (cd abx && uv run pytest -q) with the fix: 912 passed, exit 0 | pass | `r1-coder/unit.txt` |
| issue proof (Done-when), replay of 393 recorded t_abx.py runs whose probe log and transcript are still on disk, through main 31d5d8b6's harness and the branch's: main's keys_in reproduces all 83 recorded focusable-icon (#164 V1) FAILs and 51 of 52 custom-select (#164 RV1) FAILs, each with the previous command's last key ('e' on latefield or latefield2: 133 keyups, 1 keydown) first in the key list; the branch's harness passes those 134 with only the command's own keys. The other recorded RV1 FAIL is a #164 red run with no keys and fails on both. 2 runs recorded PASS replay FAIL on main and PASS on the branch | pass | `r1-coder/replay.txt` |
| nothing a command caused is lost: over every command of the 393 runs, the branch drops 1925 key and click events that main counted, and each one falls inside the previous command's window (t0 to t1 + 300 ms). The earliest event the branch counts for any command came 116 ms after its t0 (31927 windows) | pass | `r1-coder/replay.txt` |
| integration t_abx.py at tests commit 31cadfe5 plus the uncommitted in_window fix (t_abx.py identical to fix commit 9dff0a91) on lane A2 (CDP 9350, web 8871), screen locked, load 4.41 5.30 6.44: 230 PASS, 0 FAIL, 11 not exercised (all screen-lock), 788 INFO, exit 0. Checks 112-114 pass. Replayed through main's harness, this run's V1/RV1 key windows hold no stray keyup, so it does not exercise the race | pass | `r1-coder/integration.txt` |
| focus and frontmost checks in the integration run (launch restore, no focus steal, new-tab restore, tabs frontmost, prerender) | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow; t_abx.py reports these 11 checks NOT-EXERCISED. The diff does not touch launch or focus code |
| tests diff after the tests commit 31cadfe5 (git diff 31cadfe5 -- abx/tests stealth-check/t_abx.py): abx/tests untouched; stealth-check/t_abx.py 1 changed line (in_window drops ` - pad_ms` from the window's start) | not-exercised | tests-diff.txt shows the changed line; it awaits the r1 verifier's ruling (the coder may not rule). Reason: DECISIONS.md #209 entry |
