# Report: `abx forward` (#351)

## What changed

`abx forward` goes one page forward in the agent's tab, as Cmd+] does. It loads the entry after the current one with `Page.navigateToHistoryEntry`, the call `back` uses, paced on that entry's site, then settles and prints the usual act lines. At the newest entry it exits 1 with `error: no next page in this tab` before the act begins: it takes no pacing turn and loads nothing. A "Leave site?" it raises ends in the exit-3 hand-off, and `--dialog accept` leaves, as with `back`.

`back` and `forward` share one history step (`Run.step_history` in `abx/abx/cli.py`). It reads the history again after the pacing wait and loads nothing when no entry is left that way. On main, `back` then indexed entry -1 and loaded the tab's newest entry (coder finding C1-F1, round r1).

The change sits in `abx/abx/cli.py`, the fixtures `stealth-check/www/hist-a.html`, `hist-b.html` and `hist-c.html`, `t_abx.py` checks 291 to 293, `abx/tests/test_forward.py`, `skills/browser/SKILL.md`, `DESIGN-abx.md`, `README.md` and `DECISIONS.md`. No CDP method was added (`r1-coder/cdp-methods.txt`, `r1-review/mechanical.txt`); `abx/tests/test_allowlist.py` and `TELLS.md` are unchanged.

## Proof

Each item of the issue's Done-when holds in a real Chrome on local pages.

- Open hist-a, click to hist-b, click to hist-c, `back`, `forward`: `back` printed `url=` of hist-b, `forward` exited 0 with `url=` of hist-c, and hist-c then showed `navigation type: back_forward`. This held in 3 of 3 fresh runs in each of the coder's and the verifier's integration runs (check 291, `r1-coder/integration.txt`, `r1-verifier/integration.txt` line 233), and in 3 of 3 fresh-profile runs of the verifier's own script (`r1-verifier/proof-branch.txt`).
- At the newest entry `forward` exited 1 with `error: no next page in this tab`. Chrome requested no page, the probe counted no input on hist-c, and `text` still read History C (check 292; `r1-verifier/proof-branch.txt` lines 67 to 73 list the CDP calls, none of them a navigation or input).
- On leaveguard.html after a click on it, `forward` exited 3 with the "Leave site?" hand-off and no `ok`; the next snapshot still read leaveguard.html, and `forward --dialog accept` then exited 0 on page2.html (check 293, `r1-verifier/proof-branch.txt`).
- Unit tests with a fake Chrome cover the next entry, the newest entry, pacing on the next entry's site, the "Leave site?" hand-off and `--dialog accept`, and the history read again after the pacing wait. They failed before the change (`r1-coder/red.txt`) and pass after it. `abx/tests/test_allowlist.py` passes unchanged.
- SKILL.md lists `forward` among the act commands (`test_skill_act_list.py` passes) and describes it; DESIGN-abx.md and README.md do too (`r1-verifier/code-and-docs-diff.txt`).

Main against the branch on the same script: main exits 2 on every `forward` (unknown command), and `back` steps the same way on both (`r1-verifier/main-vs-branch.txt`).

Integration runs: the coder's at 25471e82 had 290 PASS, 0 FAIL. The verifier's at 93d8b306 had 289 PASS and 1 FAIL, the wait-popup check for #34, outside this diff. Run alone 3 times it passed 3 of 3 (`r1-verifier/repeat-34/tally.txt`), so it counts as a flake, commented on #340. Both runs had the screen locked.

No test line changed after the tests commit (1d33a87c), which adds lines only, and the branch has no merge commit (`r1-review/mechanical.txt`). `origin/main` is still the branch base (102a57a0), so `git merge origin/main` was a no-op; the full unit suite then passed, 1099 (`rebased-tests.txt`).

## Unproven or not exercised

- The focus and frontmost checks did not run: the screen was locked (`com.apple.loginwindow`, `r1-verifier/screen-state.txt`), 23 NOT-EXERCISED lines in each integration run. The diff touches no launch or focus code.
- Pacing on the next entry's site is proven only with the fake Chrome: abx never paces 127.0.0.1 or localhost (`abx/abx/pace.py`, `pace_skipped`).
- The history read after the pacing wait is proven only with the fake Chrome; no integration check makes a page navigate during the wait.
- A back/forward-cache restore going forward still counts as an answer from the site (#318). Check 291's `forward` loaded hist-c fresh every time. After `back` to about:blank, two `forward`s ended on hist-b restored from the back/forward cache in 3 of 3 of the verifier's runs (`r1-verifier/proof-branch.txt`, SUMMARY), so abx can now reach #318 itself; that evidence is a comment on #318.

## Deferred

Follow-up issue #439 holds two doc nits:

- SKILL.md says `forward` at the newest entry sends nothing, though abx takes its error screenshot, as `back` does at its first entry (verifier nit V351-1).
- SKILL.md's unreachable-page paragraph names click, press and back, and leaves out `forward` (reviewer nit R351-1).

## Decisions made without the user

- `forward` in a crashed tab, or one Chrome holds while a page is on its way, exits 1 as other acts do; only `open` and `back` go on there (#334). Recorded in `DECISIONS.md`.
- `back` loads nothing and exits 1 with `error: no previous page in this tab` when the page leaves no previous entry during the pacing wait. Recorded in `DECISIONS.md`.
- The PR merges with the two doc nits sent to #439 and no fix wave for them; the loop was below its cap and no finding was should-fix. Recorded in `DECISIONS.md`.

## Gates

`gates.txt` holds the gate of every verdict: coder, verifier and reviewer round 1 all pass.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite: 1099 passed, on a tree identical to 25471e82 (run before the commit, no edits after) | pass | `r1-coder/unit.txt` |
| integration t_abx.py at 25471e82, lane A ports 9341/8781, screen locked: 290 PASS, 0 FAIL, 23 not exercised (every one lock-forced), exit 0 | pass | `r1-coder/integration.txt` |
| issue proof, check 291: open hist-a, click to hist-b, click to hist-c, back, forward: back printed url= of hist-b, forward exited 0 with url= of hist-c, and hist-c then showed `navigation type: back_forward`, 3 of 3 fresh runs (fw0, fw1, fw2) | pass | `r1-coder/integration.txt` |
| issue proof, check 292: forward at the newest entry (hist-c) exited 1 `error: no next page in this tab`; Chrome requested no page (no new GET in headers.jsonl), the probe's [inputs, mousemoves, wheels, keys] on hist-c stayed [0, 0, 0, 0], and text still read History C | pass | `r1-coder/integration.txt` |
| issue proof, check 293: on leaveguard.html after a click on Arm, with page2.html after it in the history, forward exited 3 with the "Leave site?" hand-off (`dialog: beforeunload "" -> dismissed`, no `ok`), and the next snapshot read leaveguard.html | pass | `r1-coder/integration.txt` |
| issue proof, unit tests with the fake Chrome: next entry loaded, newest entry exits 1 with only reads sent and no pacing turn, pacing on the next entry's site (refused into a held site, at once out of one), Leave site? hand-off and --dialog accept, the history read again after the pacing wait; red before the implementation (forward unknown, exit 2), green after | pass | `r1-coder/red.txt` |
| issue proof, allowlist: abx/tests/test_allowlist.py passes unchanged (in unit.txt), and abx/abx/*.py names the same CDP methods as origin/main 102a57a0 | pass | `r1-coder/cdp-methods.txt` |
| issue proof, docs: skills/browser/SKILL.md lists forward among the act commands (test_skill_act_list.py passes) and describes it; DESIGN-abx.md, README.md and DECISIONS.md updated | pass | `r1-coder/code-and-docs-diff.txt` |
| tests-untouched: `git diff 1d33a87c -- abx/tests stealth-check/t_abx.py` is empty; the tests commit itself adds lines only (0 removed lines against origin/main) | pass | `r1-coder/tests-diff.txt` |
| main-vs-branch: on main's code (the tests commit) the new tests fail 8 of 8, and main's back loads the tab's newest entry (`ok`, `url=http://b.test/`) when no previous entry is left after the pacing wait; on the branch they pass, and every existing back test passes unchanged | pass | `r1-coder/red.txt` |
| focus and frontmost checks in the integration run | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow; 23 lock-forced NOT-EXERCISED lines in integration.txt. The diff touches no launch or focus code. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run", "forward paced on the next entry's site in a real Chrome"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the branch at 93d8b306: 1099 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at 93d8b306 (CDP 9342, web 8784, screen locked): 289 PASS, 1 FAIL, 23 not exercised (all lock-forced). The one FAIL (#34 wait popup, line 225) is outside the diff and passed 3 of 3 when repeated alone (repeat-34/tally.txt): a flake, commented on #340. Checks 291-293 (#351) PASS | pass | `r1-verifier/integration.txt` |
| #34 wait-popup FAIL repeated alone 3 times with the same ports: 0 of 3 failing (flake, commented on #340) | pass | `r1-verifier/repeat-34/tally.txt` |
| tests-untouched: git diff 1d33a87c HEAD -- abx/tests stealth-check/t_abx.py is empty; no merge commits; 0 removed test lines against main (no DECISIONS.md ruling needed) | pass | `r1-verifier/tests-diff.txt` |
| issue proof 1: open hist-a, click to hist-b, click to hist-c, back, forward: back prints url= of hist-b, forward exits 0 with url= of hist-c, hist-c shows `navigation type: back_forward`, 3 of 3 runs each in a fresh Chrome profile (also check 291 in integration.txt) | pass | `r1-verifier/proof-branch.txt` |
| issue proof 2: forward at the newest entry exits 1 `error: no next page in this tab`; no GET reaches the server within 1.5 s, the CDP trace has no Page.navigateToHistoryEntry and no input event, text still reads History C, 3 of 3 runs (also check 292) | pass | `r1-verifier/proof-branch.txt` |
| issue proof 3: on leaveguard.html after a click on Arm, forward exits 3 with the Leave site? hand-off, the next snapshot reads leaveguard.html; forward --dialog accept then exits 0 on page2.html (also check 293) | pass | `r1-verifier/proof-branch.txt` |
| issue proof 4: unit tests with the fake Chrome cover both paths; test_allowlist.py unchanged and passing; CDP method names in abx/abx/*.py identical to origin/main | pass | `r1-verifier/cdp-methods-and-allowlist.txt` |
| issue proof 5: SKILL.md lists forward among the act commands and describes it (test_skill_act_list.py passes); DESIGN-abx.md and README.md describe it | pass | `r1-verifier/code-and-docs-diff.txt` |
| main-vs-branch, same reproduction (proof.py) with main's abx (102a57a0) and the branch's: main exits 2 on every forward (unknown command); back steps match on both (back walks to about:blank, the tab's first entry, then exits 1 `no previous page in this tab` on main); branch adds no worse result | pass | `r1-verifier/main-vs-branch.txt` |
| focus and frontmost checks in the integration run | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow; 23 lock-forced NOT-EXERCISED lines in integration.txt. The diff touches no launch or focus code. |
| forward paced on the next entry's site in a real Chrome | not-exercised | local pages are on 127.0.0.1/localhost, which pace.pace_skipped never paces (abx/abx/pace.py:35-37); covered only by the fake-Chrome unit tests test_forward_into_a_site_held_over_the_limit_is_refused_and_names_it and test_forward_out_of_a_held_site_loads_the_free_one_at_once_and_keeps_the_hold |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at the PR head 77381890: 1099 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched: git diff 1d33a87c HEAD -- abx/tests stealth-check/t_abx.py is empty, no merge commits on the branch, 0 removed test lines against origin/main (102a57a0, unchanged since the branch was cut) | pass | `r1-review/mechanical.txt` |
| no CDP method added: quoted Domain.method names in every abx/abx/*.py are identical at origin/main and HEAD; abx/tests/test_allowlist.py and TELLS.md unchanged | pass | `r1-review/mechanical.txt` |
