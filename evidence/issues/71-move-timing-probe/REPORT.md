# #71 — Probe + t_abx.py: check mouse-move timing and path shape (C9, C2 linear)

Closes #71

**Status: left open (draft).** The verify loop reached its cap with one `blocking` finding (F1) open and two failed
checks. Not merged. See `POSTMORTEM.md`.

## What changed
- `stealth-check/www/probe.js` logs every raw move (pointermove + `getCoalescedEvents()`) as `[t, x, y]` since the
  last mouseup and attaches it to each click as `path`.
- `stealth-check/movestats.py` (new, pure): interval median/sd, burst fraction, bow, step-length cv; since the r1 fix
  wave (5c35f2a) it judges only the approach after the last gap > `GAP_MS` (100 ms) (fix for V1).
- `stealth-check/t_abx.py`: gating checks "probe: mouse-move intervals jittered, no burst (C9)" and
  "probe: pointer path curved, eased (C2 linear, C9)" over every abx click, plus a negative control.
- `abx/tests/test_movestats.py` (added only), TELLS C2/C9 rows, DECISIONS.md. No abx code change, no new CDP method.

## Proof
- Done-when 1 (unit): holds. 207 passed on the PR head (`r3-verifier/unit.txt`).
- Done-when 3 (tests diff): holds. The one changed test block (t_abx.py move control) was ruled **accepted** by the r1
  verifier in DECISIONS.md; every later wave is added-only (`r3-verifier/test-diff.txt`). No unruled test change.
- Main-vs-branch: no check PASSes on main and fails on the branch (`r3-verifier/main-vs-branch.txt`).
- Done-when 2 (integration): **fails.** The C9 timing check and the control PASS, but the C2 shape check FAILs on an
  abx click (farbtn) in two consecutive runs (`r2-verifier/integration-branch.txt`, `r3-verifier/integration-branch.txt`).

## Open blocking finding
- **F1** (r2, re-confirmed r3): `approach()` cuts a path at any gap > 100 ms, but a delivery stall inside one abx
  movement is also > 100 ms. On farbtn the pointer moved 476 px across a 261 ms gap (`r3-verifier/farbtn-gap.txt`); only
  the eased tail was judged (bow 0.0068 vs 0.0604 for the whole path, `r3-verifier/farbtn-audit.txt`), so the check
  false-fails abx. Pure repro: 39–127 of 200 stalled abx paths flagged on the branch (`r3-verifier/f1-recheck.txt`) vs
  0/200 before the fix wave (`r2-verifier/stall-repro-prefix.txt`).
  Suggested fix: count a gap as a pause only when the pointer was (nearly) still across it (distance / gap below a
  small speed), and add a unit test from `r2-verifier/stall_repro.py` while
  `test_only_the_approach_after_the_last_pause_is_judged` stays flagged.

## Unproven / not-exercised
- Focus/frontmost checks (launch restore, no focus steal, new-tab restore): not-exercised in every round, screen
  locked (`r3-verifier/screen-state.txt`: com.apple.loginwindow). The diff does not touch launch or focus code.
- No reviewer round ran: the verify loop never reached a passing gate.
- V2 (nit, r1): "120 Hz display" and "Playwright's awaited mouse.move" wording in DECISIONS/TELLS is not backed by a
  saved file; still unaddressed.

## Deferred
None filed: the PR is not merged, so F1 and V2 stay on this PR for the next loop's carry-over (burn-down order (1)).

## Decisions made without the user
- r1 verifier ruled the t_abx.py control change accepted (DECISIONS.md, "Test-change ruling: #71").
- Integration runs went ahead with the screen locked; focus checks recorded not-exercised (project rule).
- Gatekeeper: not merged; PR set to draft and left open for a carry-over fix wave rather than closed, because the fix
  for F1 is known, small and confined to `movestats.approach()`.

## Gates (`gates.txt`)
r1-coder pass-with-fixes · r1-verifier pass-with-fixes · rf1-coder pass · r2-verifier **fail** · r3-verifier **fail**.
Spot-checked: `r3-verifier/integration-branch.txt` line 55 (`FAIL probe: pointer path curved ... farbtn bow 0.0068`),
`r3-verifier/farbtn-gap.txt` (261.3 ms, 476 px), `r3-verifier/farbtn-audit.txt` (approach n 28 bow 0.0068), and
`r3-verifier/code-since-fixwave.txt` (empty) — all say what the r3 verdict claims.

### r1-coder — coder round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py", "tests diff since tests commit 8e8b46d (abx/tests, t_abx.py) added-only or ruled", "main-vs-branch regression run"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red run on the tests commit 8e8b46d (movestats missing: unit collection error, t_abx.py import error) | pass | `r1-coder/red.txt` |
| unit suite (cd abx && uv run pytest -q): 205 passed incl. 14 in test_movestats.py | pass | `r1-coder/unit.txt` |
| integration t_abx.py: 52 PASS; the only FAILs are the 3 lock-forced 'NOT EXERCISED: screen locked' focus/frontmost checks | pass | `r1-coder/integration.txt` |
| issue proof: 'probe: mouse-move intervals jittered, no burst (C9)' and 'probe: pointer path curved, eased (C2 linear, C9)' PASS for all 9 abx clicks; control 'raw CDP straight-line burst -> C9/C2 flagged' PASS (awaited: straight + constant speed; pipelined: burst) | pass | `r1-coder/integration.txt` |
| focus/frontmost checks in t_abx.py | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow frontmost |
| tests diff since tests commit 8e8b46d (abx/tests, t_abx.py) added-only or ruled | not-exercised | test-diff.txt shows 19 changed lines in t_abx.py's move control (cdp_playwright_move_click -> cdp_straight_moves, check_move_control); the ruling is the verifier's, not the coder's (finding C1) |
| main-vs-branch regression run | not-exercised | verifier's job this round; the coder ran the branch only (integration.txt) plus the earlier branch run integration-run1-awaited-control.txt |

Findings:
- **C1** (should-fix) The C9/C2 control in the tests commit expected Playwright-style awaited moves to be flagged as a burst. Measured: each awaited Input.dispatchMouseEvent returns once per frame, so the moves arrive frame-paced (median 8.35 ms, sd 1.9 ms, burst 5%) and the timing gate rightly passes them; only the shape gate flags them. The control was changed after the tests commit to also send a pipelined (no-wait) straight burst without a click, which the timing gate flags (median 0.1 ms, 100% burst). Needs the verifier's ruling in DECISIONS.md. — integration-run1-awaited-control.txt (FAIL line for the control) vs integration.txt (PASS); test-diff.txt

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, new-tab restore)"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q): 205 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py on branch 4e73ee6: 52 PASS; only FAILs are the 3 lock-forced 'NOT EXERCISED: screen locked' focus/frontmost checks | pass | `r1-verifier/integration-branch.txt` |
| focus/frontmost checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen locked: screen-state.txt and screen-state-main.txt show com.apple.loginwindow frontmost |
| issue proof: C9 timing and C2 shape checks PASS for all 9 abx clicks; control flags awaited straight move (shape) and pipelined burst (timing) | pass | `r1-verifier/integration-branch.txt` |
| tests diff since tests commit 8e8b46d: abx/tests added-only; 19 changed t_abx.py control lines ruled accepted in DECISIONS.md | pass | `r1-verifier/test-diff.txt` |
| main-vs-branch regression: main 1ec5375 vs branch, same t_abx.py run; no check PASS on main and not on branch; branch adds 3 PASS + 1 INFO | pass | `r1-verifier/main-vs-branch.txt` |

Findings:
- **V1** (should-fix) A click's `path` is every move since the last mouseup, so when a command moves the pointer twice before clicking (scroll-into-view then approach) the log spans two movements with a multi-second pause. Bow is then measured against the chord from the first move's start to the click, and the pause inflates the interval sd. In this run 2 of 9 abx clicks are judged this way (innerbtn: max gap 3733 ms, sd 451 ms, bow 0.91; loadmore: gap 4342 ms, sd 400 ms, bow 0.53), so for those clicks the C9 sd and C2 bow checks pass regardless of the approach's own shape. Reproduced with pure movestats: two straight, fixed-tick (sd 0) Playwright-style moves of different lengths separated by a 3 s pause give path_problems == [] although the approach alone is flagged constant interval + straight + constant speed. — path-audit.txt (per-click max_gap_ms, sd, bow from integration-branch/probe-abx.jsonl); v1-multisegment-repro.txt (v1_repro.py)

### rf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, new-tab restore)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q): 207 passed (205 + 2 new V1 tests) | pass | `rf1-coder/unit.txt` |
| V1 red: new test_only_the_approach_after_the_last_pause_is_judged fails on pre-fix movestats (d48e5e7): sd 468 ms, problems [] | pass | `rf1-coder/red-before-fix.txt` |
| V1 repro after fix: both two-segment straight fixed-tick cases flagged constant interval + straight + constant speed | pass | `rf1-coder/v1-repro-after.txt` |
| integration t_abx.py on fix: 52 PASS; only FAILs are the 3 lock-forced 'NOT EXERCISED: screen locked' focus/frontmost checks; C9, C2 and control PASS | pass | `rf1-coder/integration.txt` |
| focus/frontmost checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow frontmost |
| every abx click judged on its approach: innerbtn 61->30 moves, loadmore 126->54, all problems [] (fresh run); r1 run re-judged the same way also clean | pass | `rf1-coder/reaudit-rf1-run.txt` |
| tests diff this wave (since d48e5e7): added lines only, 0 removed/changed | pass | `rf1-coder/test-diff.txt` |

### r2-verifier — verifier round 2

gate: `{"gate": "fail", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": ["integration t_abx.py on branch 5c35f2a: 51 PASS, 4 FAIL; 3 are lock-forced NOT EXERCISED, the 4th is a real FAIL of 'probe: pointer path curved, eased (C2 linear, C9)' (farbtn: straight: bow 0.0056 < 0.01)", "issue proof: C9 timing PASS for all 9 abx clicks and control flags awaited straight move + pipelined burst (PASS), but C2 shape check FAILs on an abx click (farbtn)"], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, new-tab restore)"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) on 5c35f2a: 207 passed | pass | `r2-verifier/unit.txt` |
| integration t_abx.py on branch 5c35f2a: 51 PASS, 4 FAIL; 3 are lock-forced NOT EXERCISED, the 4th is a real FAIL of 'probe: pointer path curved, eased (C2 linear, C9)' (farbtn: straight: bow 0.0056 < 0.01) | fail | `r2-verifier/integration-branch.txt` |
| focus/frontmost checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen locked: screen-state.txt and screen-state-main.txt show com.apple.loginwindow frontmost |
| issue proof: C9 timing PASS for all 9 abx clicks and control flags awaited straight move + pipelined burst (PASS), but C2 shape check FAILs on an abx click (farbtn) | fail | `r2-verifier/integration-branch.txt` |
| tests diff: since tests commit 8e8b46d only test_movestats.py additions + the t_abx.py control change ruled in DECISIONS.md by r1; this wave (d48e5e7..5c35f2a) removed/changed 0 test lines | pass | `r2-verifier/test-diff.txt` |
| main-vs-branch regression: main 1ec5375 vs branch 5c35f2a, same t_abx.py run; no check PASS on main and not PASS on branch (the failing C2 check is new on the branch) | pass | `r2-verifier/main-vs-branch.txt` |

Findings:
- **F1** (blocking) The V1 fix cuts a click's path at the last gap > 100 ms, assuming such a gap is a pause between movements. A delivery stall inside ONE abx movement is also > 100 ms: in this run farbtn's single movement has a 160.3 ms gap while the pointer kept moving (395 px across the gap, same direction). approach() then judges only the eased, near-straight tail (19 of 40 moves, bow 0.0056) and the C2 check FAILs, so the issue's Done-when (C9/C2 checks PASS for abx clicks) does not hold on the branch. The whole path passes (bow 0.0768) and pre-fix movestats flags 0/1800 stalled abx paths where the branch flags 20-64% (stall at 50-70% of the move). Main lacks the check, so this is not a main-vs-branch regression, but it is criterion (c) and introduced by this fix wave. — integration-branch.txt (FAIL probe: pointer path curved ... farbtn); farbtn-audit.txt (farbtn max_gap 160.3, approach n 19 bow 0.0056 vs whole bow 0.0768); stall-repro.txt (branch: 39-127/200 abx paths flagged with one 150 ms mid-move stall) vs stall-repro-prefix.txt (d48e5e7: 0/200)

### r3-verifier — verifier round 3

gate: `{"gate": "fail", "stage": "06-verify", "round": 3, "role": "verifier", "failed_checks": ["integration t_abx.py on branch b552cc5 (code identical to 5c35f2a, code-since-fixwave.txt empty): 51 PASS, 4 FAIL; 3 lock-forced NOT EXERCISED, the 4th a real FAIL of 'probe: pointer path curved, eased (C2 linear, C9)' on farbtn (straight: bow 0.0068 < 0.01)", "issue proof (Done-when 2): C9 timing PASS for all 9 abx clicks and the control PASS, but the C2 shape check FAILs on an abx click (farbtn) for the second run in a row"], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, new-tab restore)"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) on b552cc5: 207 passed | pass | `r3-verifier/unit.txt` |
| integration t_abx.py on branch b552cc5 (code identical to 5c35f2a, code-since-fixwave.txt empty): 51 PASS, 4 FAIL; 3 lock-forced NOT EXERCISED, the 4th a real FAIL of 'probe: pointer path curved, eased (C2 linear, C9)' on farbtn (straight: bow 0.0068 < 0.01) | fail | `r3-verifier/integration-branch.txt` |
| focus/frontmost checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen locked: screen-state.txt and screen-state-main.txt show com.apple.loginwindow frontmost |
| issue proof (Done-when 2): C9 timing PASS for all 9 abx clicks and the control PASS, but the C2 shape check FAILs on an abx click (farbtn) for the second run in a row | fail | `r3-verifier/integration-branch.txt` |
| tests diff: since 8e8b46d only test_movestats.py additions + the t_abx.py control change ruled in DECISIONS.md by r1; since d48e5e7 0 removed/changed test lines; no new commit since r2, so nothing to rule this round | pass | `r3-verifier/test-diff.txt` |
| main-vs-branch regression: main 1ec5375 vs branch b552cc5, same t_abx.py run; no check PASS on main and not PASS on branch (the failing C2 check is new on the branch) | pass | `r3-verifier/main-vs-branch.txt` |

Findings:
- **F1** (blocking) Still open: no fix wave has been made since r2 raised F1 (PR #95 head b552cc5 is r2's evidence commit; code-since-fixwave.txt is empty). Re-verified on a fresh run: approach() cuts farbtn's single abx movement at a 261.3 ms delivery stall although the pointer moved 476 px across it (1822 px/s, steps of 14.6 and 23.6 px either side), judges only the 28-move eased tail (bow 0.0068 vs 0.0604 for the whole path) and the C2 check FAILs. The pure repro still flags 39-127 of 200 abx paths with one 150 ms stall at 50-70% of the move. Criterion (c): the issue's own Done-when proof fails. — integration-branch.txt (FAIL probe: pointer path curved ... farbtn bow 0.0068); farbtn-gap.txt (gap 261.3 ms, 476 px moved); farbtn-audit.txt (approach n 28 bow 0.0068 vs whole bow 0.0604); f1-recheck.txt (39-127/200 flagged at HEAD b552cc5)
