# Report: `abx forward` (#351)

## What changed

`abx forward` goes one page forward in the agent's tab, as Cmd+] does. It loads the entry after the current one with `Page.navigateToHistoryEntry`, the call `back` uses, paced on that entry's site, then settles and prints the usual act lines. At the newest entry it exits 1 with `error: no next page in this tab` before the act begins: it takes no pacing turn and sends nothing. A "Leave site?" it raises ends in the exit-3 hand-off, and `--dialog accept` leaves, as with `back`.

`back` and `forward` share one history step (`Run.step_history` in `abx/abx/cli.py`). It reads the history again after the pacing wait and loads nothing when no entry is left that way. On main, `back` then indexed entry -1 and loaded the tab's newest entry (coder finding C1-F1, round r1).

The change sits in `abx/abx/cli.py`, the fixtures `stealth-check/www/hist-a.html`, `hist-b.html` and `hist-c.html`, `t_abx.py` checks 291 to 293, `abx/tests/test_forward.py`, `skills/browser/SKILL.md`, `DESIGN-abx.md`, `README.md` and `DECISIONS.md`. No CDP method was added (`r1-coder/cdp-methods.txt`); `abx/tests/test_allowlist.py` and `TELLS.md` are unchanged.

## Proof

The coder ran `t_abx.py` at commit 25471e82 with the screen locked: 290 PASS, 0 FAIL, 23 lock-forced not exercised, exit 0 (`r1-coder/integration.txt`).

- Open hist-a, click to hist-b, click to hist-c, `back`, `forward`: `back` printed `url=` of hist-b, `forward` exited 0 with `url=` of hist-c, and hist-c then showed `navigation type: back_forward`, 3 of 3 fresh runs (check 291).
- At the newest entry `forward` exited 1 with `error: no next page in this tab`. Chrome requested no page, the probe counted no input on hist-c, and `text` still read History C (check 292).
- On leaveguard.html after a click on it, `forward` exited 3 with the "Leave site?" hand-off and no `ok`; the next snapshot still read leaveguard.html (check 293).
- Unit tests with a fake Chrome cover the next entry, the newest entry (only reads sent, no pacing turn), pacing on the next entry's site, the "Leave site?" hand-off and `--dialog accept`, and the history read again after the pacing wait. They failed before the change (`r1-coder/red.txt`) and pass after it; the full suite passed, 1099 (`r1-coder/unit.txt`).
- No test line changed after the tests commit (1d33a87c), which adds lines only (`r1-coder/tests-diff.txt`).

## Unproven or not exercised

- The focus and frontmost checks did not run: the screen was locked (`com.apple.loginwindow`), 23 NOT-EXERCISED lines (`r1-coder/screen-state.txt`). The diff touches no launch or focus code.
- The history read after the pacing wait is proven only with the fake Chrome; no integration check makes a page navigate during the wait.
- A back/forward-cache restore going forward still counts as an answer from the site (#318). In these runs hist-c loaded fresh on every `forward`, so no check met a restore (`r1-coder/proto/raw-forward-proto.txt`).

## Decisions made without the user

- `forward` in a crashed tab, or one Chrome holds while a page is on its way, exits 1 as other acts do; only `open` and `back` go on there (#334). Recorded in `DECISIONS.md`.
- `back` loads nothing and exits 1 with `error: no previous page in this tab` when the page leaves no previous entry during the pacing wait. Recorded in `DECISIONS.md`.

## Gates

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
