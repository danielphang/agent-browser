# #284 report: a "Leave site?" an act raises hands off with exit 3, never ok

## What changed

On main, abx answered Stay (Cancel) when an act's navigation raised "Leave site?", and the act went on as if
nothing had happened. `abx back` printed `ok` on the page it never left. `abx open` exited 1 with `navigation failed:
net::ERR_ABORTED`. Both added `(to answer OK instead, rerun with --dialog accept)`, which tells the agent to drop
the user's unsaved input without asking them (`r1-verifier/main-vs-branch.txt`, main half).

`Run.on_dialog` (`abx/abx/cli.py`, 9 lines) still answers Stay after the same human pause. It then ends the act with
exit 3:

```
error: this page asks before leaving ("Leave site?") and abx stayed on it — ask the user whether to leave (changes made there may not be saved), then continue
dialog: beforeunload "" -> dismissed
```

The hand-off covers every act: `back` through history, `open`, a link `click` and a `press Enter` that submits.
`--dialog accept` still leaves, as on main. abx uses no new CDP method and makes no new call. SKILL.md's exit-3 row
and its JS dialogs paragraph tell the agent to ask the user, and to use `--dialog accept` only when the user says
leave. DESIGN-abx.md and DECISIONS.md record the behaviour.

## Proof (Done-when)

| Done-when | result | evidence |
|---|---|---|
| In the agent's own window, after `open page2.html`, `open leaveguard.html` and a click on Arm, `abx back` exits 3, prints no `ok`, and the tab stays on leaveguard.html | pass | `r1-coder/integration.txt` line 159; `r1-verifier/integration.txt` line 159 and `integration-run2.txt` line 159 |
| On the same setup, `abx open page2.html` exits 3, prints no `ok`, and the tab stays on leaveguard.html | pass | `r1-coder/integration.txt` line 160; `r1-verifier/integration.txt` line 160 and `integration-run2.txt` line 160 |
| The existing close-path checks (#106, 77/78) still pass | pass | `r1-verifier/integration.txt` lines 155-156, `integration-run2.txt` lines 155-156 |
| Main does no better than the branch: 6 of 28 steps differ and all 6 are the intended change, while URL, typed text and the page's own event log are the same on main and branch | pass | `r1-verifier/main-vs-branch.txt` |
| Unit suite after `git merge origin/main` (already up to date at `09d71e7f`), macOS | pass | `rebased-tests.txt`: 728 passed, exit 0 |
| No test line changed after the tests commit `35f8ac9a`, and the branch has no merge commit | pass | `gk-tests-untouched.txt` |

`abx/` and `stealth-check/` are unchanged since the fix commit `35d18cd1`, which every integration run used
(`gk-tests-untouched.txt`). The gates for every round are in `gates.txt`, and all pass.

## Unproven or not exercised

- The five focus/frontmost checks of `t_abx.py` were not exercised. The screen was locked at every integration run
  (`r1-verifier/screen-state-integration.txt`, `com.apple.loginwindow`). The diff touches no launch or focus code.
- The verifier's two `t_abx.py` runs each exit 1, and each FAIL is a known flake on main: #209 (two #164 type checks,
  run 1) and #149 (the #34 wait-popup check, run 2). Each check that failed in one run passed in the other
  (`r1-verifier/integration-summary.txt`). The coder's run at the same code had 193 PASS and 0 FAIL.
- Click and key hand-offs were shown only by one-off repros (`r1-verifier/repro-branch.txt` case linkkey), not by an
  automated test (V284-1, deferred).

## Deferred

- #316 (Follow-up to #284): V284-1 (no automated test for the click/key hand-off), R284-1 (the hint condition lists
  the dialogs that do not get the hint), R284-2 (a vacuous `page.url == GUARD` assertion), R284-3 (SKILL.md's `back`
  bullet).
- #315: the close path (`back` closing an adopted tab) still leaves Chrome's dialog up and blocks the tab. Unifying
  it needs `Page.enable` on the closing tab, which is a TELLS B11 ruling (coder finding C284-1).

## Decisions made without you

- **Answer Stay, then hand off, rather than leave Chrome's dialog up as the close path does.** A spike of the
  second option (`r1-coder/spike-option-leave-open.txt`) left the tab blocked. Every later command timed out until
  someone clicked in the agent window, and a user on another device could not answer. Recorded in DECISIONS.md "A
  "Leave site?" an act raises is answered Stay and handed to the user". Undo: revert the squash commit.
- **Merged with four nits open, deferred to #316.** Recorded in DECISIONS.md "#284 merged with open nits deferred to
  #316".

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-284-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py (launch frontmost restored, no focus steal, 3x frontmost restored after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: 35f8ac9a adds abx/tests/test_leave_site.py and t_abx.py checks 192/193 only; at main's code the two hand-off cases fail for the issue's reason (back exit 0 `ok` + accept hint; open exit 1 `navigation failed: net::ERR_ABORTED` + accept hint), the two --dialog accept guards pass: 2 failed, 726 passed | pass | `r1-coder/red.txt` |
| full unit suite at the fix commit 35d18cd1 (cd abx && uv run pytest -q): 728 passed, exit 0 | pass | `r1-coder/unit.txt` |
| tests-untouched diff: git diff 35f8ac9a -- abx/tests stealth-check/t_abx.py at 35d18cd1 is empty; the tests commit itself only adds lines (122 + 26, 0 removed: tests-commit.txt) | pass | `r1-coder/tests-untouched.txt` |
| issue's Done-when, integration t_abx.py at 35d18cd1: check 192 (back) and 193 (open page2.html) in the ls agent's own window after open page2, open leaveguard, click Arm: each exit 3, line 1 `this page asks before leaving ("Leave site?") and abx stayed on it ...`, no `ok`, `dialog: beforeunload "" -> dismissed` with no hint, next snapshot header `.../leaveguard.html · Leave guard` | pass | `r1-coder/integration.txt` |
| existing close-path checks 77/78 (#106) still pass in the same run: closing an adopted tab runs beforeunload; a tab kept by "Leave site?" exits 3 with the unchanged close-path message, guard tab left | pass | `r1-coder/integration.txt` |
| integration t_abx.py at 35d18cd1, all checks: 193 PASS, 0 FAIL, 5 not exercised, exit 0 | pass | `r1-coder/integration.txt` |
| focus/frontmost checks of t_abx.py (launch frontmost restored, no focus steal, 3x frontmost restored after new-tab click) | not-exercised | screen locked (com.apple.loginwindow frontmost) for the whole run: screen-state-integration.txt; t_abx.py reports them NOT-EXERCISED |
| main-vs-branch on the issue's scenario (repro.py, real throwaway Chrome, local pages): back main exit 0 `ok` + hint -> branch exit 3 hand-off; open main exit 1 `navigation failed` + hint -> branch exit 3 hand-off; both keep leaveguard.html (/json/list, last committed entry, renderer answers); back --dialog accept identical on both (exit 0, lands on page2.html) | pass | `r1-coder/main-vs-branch.txt` |
| generic act path: on a guarded scratch page, `press Enter` that submits a form and `click` on a link each exit 3 with the hand-off, the page and the typed `draft` kept (supports SKILL.md's 'a click or a key') | pass | `r1-coder/repro-click-key-branch.txt` |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-284-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py (launch frontmost restored, no focus steal, frontmost restored after new-tab click x3)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 5810c526 (cd abx && uv run pytest -q): 728 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| tests-untouched: the tests commit 35f8ac9a only adds lines (148 insertions, 0 removed test lines); git log -p --first-parent --no-merges 35f8ac9a..HEAD -- abx/tests stealth-check/t_abx.py is empty; no merges on the branch. No test line to rule in DECISIONS.md | pass | `r1-verifier/tests-untouched.txt` |
| integration t_abx.py at 5810c526, two runs (screen locked): #284 checks (back, open) and #106 close-path checks (V106-1 x2) PASS in both; each run exits 1 only on known open flakes, each failing check passing in the other run: run 1 the two #164 type checks (#209), run 2 the #34 wait-popup check (#149). No FAIL touches beforeunload or dialogs | pass | `r1-verifier/integration-summary.txt` |
| issue's Done-when: in the agent's own window, open page2.html, open leaveguard.html, click Arm; abx back and abx open page2.html each exit 3, print no ok, and the tab stays on leaveguard.html (t_abx.py and verify284.py case donewhen, read back by a harness-side Runtime.evaluate); existing close-path check still passes | pass | `r1-verifier/repro-branch.txt` |
| main-vs-branch, same verify284.py (origin/main 09d71e7f vs 5810c526): 28 steps, 6 differ and all 6 are the intended change (back/press/click exit 0 ok + accept hint, open exit 1 ERR_ABORTED + hint -> exit 3 hand-off, no hint); every harness read of the page (href, typed text 'booking notes 42'/'draft', the page's own key/mouse/beforeunload event log) is identical; controls identical (back --dialog accept lands page2 exit 0, unguarded back exit 0, dismissed confirm exit 0 with its hint) | pass | `r1-verifier/main-vs-branch.txt` |
| focus/frontmost checks of t_abx.py (launch frontmost restored, no focus steal, frontmost restored after new-tab click x3) | not-exercised | screen locked (com.apple.loginwindow frontmost) for both integration runs and the repro: screen-state-integration.txt, screen-state-integration-run2.txt, screen-state-repro.txt; this change touches no launch or focus code |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-284-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 197d018b (cd abx && uv run pytest -q): 728 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched: tests commit 35f8ac9a adds 148 lines and removes none; git log -p --first-parent --no-merges 35f8ac9a..HEAD -- abx/tests stealth-check/t_abx.py is empty; no merges on the branch, so no test line needs a ruling | pass | `r1-review/tests-untouched.txt` |
