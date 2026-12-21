## P1

Clicking a native range input now presses its thumb, so the value stays where it was (#346). On main, `click_node` took its press point from the input's whole box. That point sits on the track, and Chrome moved the thumb there: main changed the value in 23 of 25 clicks on `rangethumb.html`.

### Changes in `abx/abx/page.py`

- The press point comes from the thumb's box. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree. It is found with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts.
- Every guard and hit test still judges the input, so a covering element is still named as on main.
- The helper `_spinbuttons` becomes `_parts(node, name, value)`, which `first_part` and `thumb` share.
- The point is drawn from the part of the thumb's box that lies inside the input's box. With no overlap, it comes from the thumb's box. This fixes a custom thumb larger than its range and cropped by an `overflow:hidden` box. Its point used to land in the cropped part, which Chrome hit-tests to `<body>`, so click and hover failed with "covered by body". The round 1 verifier found this (V346-1).
- The shared helper `_parts` now yields only nodes below the one it is given. It used to test the given node before that node's shadow tree, which broke both callers:
  - A range input with `id=thumb` (`<input type=range id=thumb>`) stood in for its own thumb, so the click pressed anywhere on the track. In real Chrome the value moved 9 of 10 times while abx printed ok.
  - A date input with `role=spinbutton` (`<input type=date role=spinbutton>`) was pressed in its box where its first part should have been pressed.

  The round 1 code review found this (R346-1).

### Tests

- A new test file, `abx/tests/test_range_click.py`, uses a fake Chrome. The press lands inside the thumb's box in each of these cases:
  - at the low end
  - at the high end
  - on a vertical range
  - with a custom thumb larger than its input

  A range under a named dialog is still refused, and the refusal names the dialog.
- The cropped-thumb tests for click and hover failed 24 of 40 with `NotClickable: covered by body` before their fix.
- The own-attribute tests failed 21 of 21 on the unfixed `page.py`. `abx/tests/test_type.py` gains 18 lines.
- Browser checks 219-221 in `stealth-check/t_abx.py` run on `stealth-check/www/rangethumb.html`. They check that:
  - the value is unchanged, with no input or change event
  - the range has focus
  - one trusted mousedown lands inside the thumb box

  The test reads the thumb box from the UA shadow tree. `probe.js` logs each mousedown's `isTrusted`.

### Docs

These docs are updated:
- `DESIGN-abx.md`
- `TELLS.md` C3
- `DECISIONS.md`

The fix commit also names `skills/browser/SKILL.md`, but the diff summary does not list that file.

### Evidence

`evidence/` holds:
- the coder and verifier runs for each round
- both code reviews
- the gatekeeper report, with gates and a rebased unit run

## P2

Loop 5 has merged six PRs to main, the last at 11:14 on Dec 19 (+0800). One item may need you. The fix that stops a page still loading from a slow site being handed off as hung (#235, PR #333) needs one `t_abx.py` run on main with the screen unlocked. Its 9 focus and frontmost checks were not exercised because the screen was locked.

Merged, times +0800:
- 01:23: a test that checks SKILL.md's act-command list against the parser (#197, PR #367)
- 02:19: a fix to the date typing recipe for a date with no field before it, and for part lookup after the pacer's wait (#313, PR #368, lane B)
- 03:05: `--settle`, which waits for the page after the last key (#345, PR #369, lane A)
- 07:18: click presses a range input's thumb, so the value stays (#346, PR #373)
- 09:39: a tab list showing the agent's own tab chain, with the current tab marked (#350, PR #375)
- 11:14: the slow-site fix above (#235, PR #333)

Items deferred at merge went to follow-up issues:
- The date typing fix's three nits and its browser proof (#370, #371)
- The `--settle` change's two verifier nits (#372)
- The tab list's five nits (#377)
- The slow-site fix's three nits (#378)

The lane A2 trial results for loop 5 are not computed yet. The trial passes if:
- wall-hours per counted attempt come in at least 30% below loop 4's
- no "SETUP ERROR: port" lines appear
- at most 2 flake comments are posted (on #340)
- nothing is listening on 9335 or 9350 afterwards

If it misses any of these, lane A goes back to serial.

## P3

The tabs command fails with an unhelpful `KeyError` when the current tab closes mid-command. If the tab closes between attach's target list and the tabs command's own `Target.getTargets` call, the agent gets `error: KeyError: 'C'` and exit 1. That message tells the agent nothing. A login popup that closes itself is one way to hit this.

### Cause

At `abx/abx/cli.py:596-597`, the tabs command's handler `cmd_tabs` indexes `pages[self.tab.target_id]`. It does not check that the current tab is still in the second `Target.getTargets` answer.

### Impact

The window is a few milliseconds wide, so this is rare. It reports no false success.

### Reproduction

The script uses a fake browser whose second target list lacks the current tab C.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`. Or fold this into the follow-up issue.

### Origin

The first code review round of the tab-list change found this correctness nit (RV350-1, PR #375, issue #350). It was deferred at merge. The evidence is in `evidence/issues/350-tabs-list/r1-review/` (`verdict.json`, `repro-closed-current.txt`).

## P4

### Proof

The default lane and lane A2 ran their integration suites at the same time with no port clash. No run logged a `SETUP ERROR`, and nothing was listening on 9335 or 9336 afterwards. The A2 run failed 2 checks while it ran in parallel. Rerun alone with the same command, it passed all 215. The saved output does not say which 2 checks failed or why.

| Run | Ports and base | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default lane, parallel with A2 | default | 215 | 0 | 6 | 676 | 0 |
| A2, parallel with default | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2` | 213 | 2 | 6 | 676 | 1 |
| A2 rerun, alone | same A2 command | 215 | 0 | 6 | 676 | 0 |

`grep "SETUP ERROR"` over the three integration files finds 0 lines.

After the parallel runs and again after the rerun, `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1, meaning nothing is listening (`ports-after.txt`, `ports-after-rerun.txt`). This check covers ports 9335 and 9336 only. No saved file checks web port 8871.

The screen was locked during these runs (frontmost `com.apple.loginwindow`). For that reason, 6 focus, launch and prerender checks per run were not exercised (`screen-state.txt`).

Load average from `sysctl -n vm.loadavg`, at 1, 5 and 15 minutes:

| File | Time | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

Other checks:
- The unit suite, `cd abx && uv run pytest -q`: 769 passed in 75.52s (`unit.txt`).
- With node v24.15.0, `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 (`node-check.txt`).
