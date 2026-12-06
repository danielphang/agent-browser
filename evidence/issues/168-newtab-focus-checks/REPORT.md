# #168 harness focus checks: every new-tab click gated, front restored by PID

**What changed.** `stealth-check/t_abx.py` only; no abx code, no CDP method.

- Step 14 is `check_focus(launch_end)` (moved verbatim in c06b6ee, so tests can feed it recorded-shape data).
- Every `click` whose output has `new tab:` is left out of the gating "no focus steal" list, gets its own INFO line
  naming the command, and its own "frontmost app restored after new-tab click" line. Main exempted only the first
  such click (step 8). The two #106 leave-guard clicks would have been counted as steals on an unlocked run.
- The harness gives the front back with abx's `chrome.frontmost()` / `chrome.activate_cmd()`, by PID when the app
  recorded before launch is the operator's Chrome. Its own `front_info()` copy and `open -b` are gone.
- `HARNESS_RESTORES` records each restore the harness makes before a command. A restore within 1 s after a new-tab
  click fails that click's restored check. Without it, the harness's own restore made the 0.7-1.0 s samples look
  restored whether or not abx gave the front back, and with the PID restore that would hold on every machine.

**Proof.** Unit tests on synthetic recorded-shape data (`abx/tests/test_it_focus.py`): 7 of 9 fail on main's logic for
the reasons the issue gives (`r1-coder/red-main-logic.txt`: `stolen during=['click e8', 'click e8']`; one restored
line, not three; `open -b com.google.Chrome`) and all pass at the fix (`r1-coder/pytest.txt`). Replay of the recorded
#106 full run's 101 commands with Chrome made frontmost during each new-tab click and the #34 wait: main's logic FAILs
on the two leave-guard clicks, the branch passes with three INFO and three restored lines; with Chrome left in front
after any one click until the harness's restore, main's logic PASSes and the branch FAILs that click
(`r1-coder/replay-main-logic.txt`, `r1-coder/replay-branch.txt`, script `r1-coder/replay.py`).

**Integration (lane A, screen locked).** Run 3 at the fix: 121 PASS, 0 FAIL, 5 not exercised (lock only; three
restored lines, one per new-tab click), exit 0 (`r1-coder/integration.txt`). Runs 1 and 2 FAILed only on known flakes:
the #34 popup check (#149, the popup was never requested) in both, and #164 V1 (#209 keyup signature) in run 2
(`r1-coder/flakes.txt`). Main's harness on the same abx code: 121 PASS, 0 FAIL, 3 not exercised
(`r1-coder/integration-main.txt`).

**Unproven / not exercised.** The screen was locked (`r1-coder/screen-state.txt`), so no run shows the operator's
Chrome really coming back by PID, and the integration run's focus checks are NOT-EXERCISED. Left for #158, as the
issue says.

**Decisions made without you.** `DECISIONS.md` "Harness focus checks: every new-tab click gated, front restored by
PID": the harness-restore record (not in the issue's proposal), one restored line per click, and the monitor now
sharing abx's lsappinfo parsing. The changed `t_abx.py` lines need the r1 verifier's ruling (test-change rule).
No Comment Sicko pass (no subagent tool in the coder role); comments were checked by hand.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-168-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["issue proof, unlocked machine: operator's Chrome really brought back by PID, focus checks exercised", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: abx/tests/test_it_focus.py committed alone (8c18cf0), 8 of 9 red at the tests commit | pass | `r1-coder/red.txt` |
| red for the issue's reasons on main's step-14 logic moved verbatim (c06b6ee): 7 of 9 fail, e.g. stolen during=['click e8', 'click e8'], one restored line not three, `open -b com.google.Chrome` | pass | `r1-coder/red-main-logic.txt` |
| full unit suite green at the fix ccc45c1 (cd abx && uv run pytest -q): 550 passed | pass | `r1-coder/pytest.txt` |
| issue proof, dry check on recorded data: the #106 run's 101 commands with Chrome frontmost during each new-tab click; main's logic FAIL stolen during=['click e8', 'click e8'], branch PASS with 3 INFO and 3 restored lines; Chrome left in front until the harness restore after click N: main PASS, branch FAIL for that click | pass | `r1-coder/replay-branch.txt` |
| issue proof, harness restore by PID: with the operator's Chrome recorded before launch the harness runs chrome.activate_cmd(pid) and never `open -b com.google.Chrome` (unit, test_harness_gives_the_front_back_to_the_app_recorded_before_launch) | pass | `r1-coder/pytest.txt` |
| issue proof, unlocked machine: operator's Chrome really brought back by PID, focus checks exercised | not-exercised | screen-state.txt, screen-state-run2.txt: frontmost com.apple.loginwindow (screen locked); left for #158 as the issue says |
| tests-untouched diff since the tests commit 8c18cf0: abx/tests unchanged after it (test_it_focus.py added only); stealth-check/t_abx.py changed, it is the subject of the issue (check_focus, restore by PID, HARNESS_RESTORES) - needs the r1 verifier's ruling in DECISIONS.md | pass | `r1-coder/tests-diff.txt` |
| integration t_abx.py at ccc45c1 (lane A, screen locked), three runs: run 3 121 PASS, 0 FAIL, 5 not exercised (lock only; 3 restored lines, one per new-tab click), exit 0, INFO lines name click e23, click e8, click e8; runs 1-2 FAILed only on known flakes, #34 popup (#149, popup never requested) in both and #164 V1 (#209 keyup signature) in run 2; main's harness on the same abx code: 121 PASS, 0 FAIL, 3 not exercised | pass | `r1-coder/integration.txt` |
| known flakes in runs 1-2 are #149 and #209, not this change: popup never requested (headers.jsonl), the same check FAILs on main's harness in recorded runs; main-harness baseline run | pass | `r1-coder/flakes.txt` |
| main-vs-branch regression run | not-exercised | The verifier's check; the coder ran main's harness once only to see whether the flakes are the branch's (integration-main.txt) |
