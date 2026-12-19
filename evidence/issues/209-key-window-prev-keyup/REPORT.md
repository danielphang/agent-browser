# #209 report: a command's event window in the integration harness opens at the command's start

## What changed
- `stealth-check/t_abx.py`: `in_window` counts the probe page's events from the command's `t0` to 300 ms after its
  `t1`. Before, the window opened 300 ms before `t0`. One line changed. It covers `keys_in`, `clicks_in`, the range
  check's change events and the non-ASCII check's input events.
- Tests first, in their own commit (31cadfe5): `abx/tests/test_it_key_window.py` loads the harness and writes a probe
  log in which the previous command's last keyup, and in a second case its last mousedown, sits 250 ms before `t0`.
  `keys_in` and `clicks_in` must list the command's own events and nothing else.
- `DECISIONS.md`: the #209 entry, the verifier's ruling on the changed `t_abx.py` line, and the gatekeeper's deferral.
  abx, `README.md`, `skills/browser/SKILL.md`, `TELLS.md` and the CDP allowlist are unchanged.

## Proof (Done-when: both #164 V1 and RV1 checks ignore a keyup from the previous command)
| claim | evidence |
|---|---|
| On main's harness both new unit cases fail: `keys_in` lists `('u', 'e', 'latefield')` from before `t0`, and `clicks_in` lists the previous mousedown on `lateicon` | `r1-coder/red.txt`, `r1-verifier/red-main.txt` |
| With the fix both pass, and the full unit suite passes (912) | `r1-coder/unit.txt`, `r1-verifier/unit.txt`, `r1-review/unit.txt` |
| Live on a throwaway Chrome, the verifier ran checks 112-114 twelve times and judged each probe log with both harnesses. Main's harness failed the focusable-icon check 4 times and the custom-select check 4 times, each with the previous `type`'s last key 223 to 296 ms before `t0`. The branch's harness passed all 36 checks | `r1-verifier/repro-live.txt` |
| A replay of 393 recorded `t_abx.py` runs through main's and the branch's harness: main reproduces all 83 recorded focusable-icon FAILs (#164 V1) and 51 of the 52 custom-select FAILs (#164 RV1). The branch passes those 134. The other custom-select FAIL comes from a red run that sent no keys and fails on both | `r1-coder/replay.txt`, `r1-coder/replay_key_window.py` |
| Over every command of those runs, the branch drops 1925 key and click events that main counted, and each one falls inside the previous command's window. The earliest event the branch counts for any command came 116 ms after its `t0` | `r1-coder/replay.txt` |
| Integration on lane A2: 230 PASS, 0 FAIL, 11 not exercised (screen lock), exit 0, in the coder's run and again in the verifier's run at d7d42dca | `r1-coder/integration.txt`, `r1-verifier/integration.txt` |
| The one `t_abx.py` line changed after the tests commit is ruled accepted by the r1 verifier in `DECISIONS.md` | `r1-verifier/tests-diff.txt`, `r1-review/tests-diff.txt` |
| `origin/main` merged into the branch (already up to date at 31d5d8b6); the full unit suite passes (912) | `rebased-tests.txt` |
| Every verdict gates `pass`; the gatekeeper opened the verifier's and reviewer's raw files and they say what the verdicts claim | `gates.txt`, `spot-check.txt` |

## Unproven or not exercised
- Focus and frontmost checks: the screen was locked in both integration runs (`r1-coder/screen-state.txt`,
  `r1-verifier/screen-state.txt`). The diff touches no launch or focus code.
- Neither integration run hit the race: replayed through main's harness, their focusable-icon and custom-select key
  windows hold no stray keyup (`r1-coder/replay-this-run.txt`, `r1-verifier/replay-this-run.txt`). The live
  repetition and the recorded-run replay cover it.
- The replay reads each run's whole probe log at the end of the run. In 2 runs recorded as PASS, main's harness
  replays the custom-select check as FAIL with the previous keyup in its window; the branch passes them. A record
  that reached the log after the check read it would explain this (inferred, not measured).
- The trailing 300 ms pad stays. Over 394 recorded runs it counts the next command's keys toward a command only for
  the non-ASCII `type` then `press Enter` pair, and that check reads its keys before `press Enter` runs
  (`r1-verifier/trailing-overlap.txt`).

## Deferred
- Two review nits go to follow-up #391: the parameter name `pad_ms` now pads only the window's end (RV1-N1), and the
  test's probe records carry fields the helpers never read (RV1-N2).
- The third review nit (RV1-N3, this report and the PR body still asking for the verifier's ruling) is fixed in this
  report and the PR body.
- Pre-existing on main: the harness-loading fixture `t` is copied in four test files (`r1-review/verdict.json`).

## Decisions made without you
- The fix goes in `in_window`, so it covers every caller. Filtering keys to the checked field would have let a key
  that lands in the wrong field pass the focusable-icon check (`DECISIONS.md`, #209 entry).
- The gatekeeper merged below the loop cap with the two code nits open in #391 (`DECISIONS.md`, #209 gatekeeper
  entry).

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

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-209-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at d7d42dca (cd abx && uv run pytest -q): 912 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| the new tests fail on main's harness for the issue's reason (origin/main 31d5d8b6 exported with git archive plus the branch's test file): keys_in lists ('u','e',...) from before t0, clicks_in lists ['lateicon', 'lateicon2']; 2 failed | pass | `r1-verifier/red-main.txt` |
| integration t_abx.py at d7d42dca on lane A2 (CDP 9350, web 8871), load { 3.77 4.51 5.45 }: 230 PASS, 0 FAIL, 11 not exercised, exit 0; checks 112-114 pass | pass | `r1-verifier/integration.txt` |
| focus and frontmost checks in the integration run | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow; t_abx.py reports 11 checks NOT-EXERCISED. The diff touches no launch or focus code |
| tests-untouched diff after tests commit 31cadfe5: abx/tests untouched, no merge commits, 1 changed line in stealth-check/t_abx.py (in_window window start), ruled accepted by this verifier in DECISIONS.md | pass | `r1-verifier/tests-diff.txt` |
| issue proof (Done-when: both #164 V1 and RV1 checks ignore a keyup from the previous command), live on a throwaway Chrome (CDP 9351, web 8880) and index.html: checks 112-114 repeated 12 times with the harness's own abx()/predicates; the previous type's last key came 223-296 ms before t0 in 8 checks, and the branch's harness passed all 36 checks with only the command's own keys | pass | `r1-verifier/repro-live.txt` |
| main-vs-branch on the same reproduction (same commands, same probe log, judged by main 31d5d8b6's and the branch's harness): main 113 FAIL 4/12 and 114 FAIL 4/12, branch 0/36 FAIL; every main FAIL had gap < 300 ms, every main PASS gap >= 309 ms; branch never does worse. Replay of this round's integration run through both harnesses: same verdicts on 112-114 | pass | `r1-verifier/repro-live.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-209-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at d15d4b56 (cd abx && uv run pytest -q): 912 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched diff 31cadfe5..HEAD -- abx/tests stealth-check/t_abx.py: abx/tests untouched after the tests commit (which only adds test_it_key_window.py), no merge commits, 1 changed line in stealth-check/t_abx.py:223, ruled accepted by the r1 verifier in DECISIONS.md | pass | `r1-review/tests-diff.txt` |
