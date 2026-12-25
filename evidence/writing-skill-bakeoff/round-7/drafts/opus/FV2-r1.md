## P1

Clicking a native range input now presses its thumb, so the input's value stays where it was (#346). On main, `click_node` took the press point from the input's whole box. That point lands on the track, and Chrome moved the thumb to it: main changed the value in 23 of 25 clicks on `rangethumb.html`.

### Changes in `abx/abx/page.py`

- The press point comes from the thumb's box. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree. It is found with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so a covering element is named as on main.
- A custom thumb can be larger than its range and cropped by an `overflow:hidden` box. Before, the point could land in the cropped part, which Chrome hit-tests to `<body>`, so click and hover failed with `covered by body`. The point now comes from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box.
- `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and the thumb lookup. Before, `_parts` tested the node it was given before that node's shadow tree. So `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track. In real Chrome the value moved 9 of 10 times while abx printed ok. The same walk made a click press `<input type=date role=spinbutton>` in its own box. `_parts` now yields only nodes below the one it is given, so the date input is pressed in its first part.

### Tests

- `abx/tests/test_range_click.py` uses a fake Chrome. It checks that the press lands inside the thumb's box at the low end, at the high end, on a vertical range, and with a custom thumb larger than its input. It also checks that click and hover on a cropped thumb get a point where the thumb shows. A range under a named dialog is still refused with the dialog named.
- `abx/tests/test_type.py` gains 18 lines.
- The cropped-thumb tests failed 24 of 40 on the branch before their fix, with `NotClickable: covered by body`. The tests for an input whose own attributes match a part failed 21 of 21 on the unfixed `page.py`.
- The test commit also adds `stealth-check/t_abx.py` checks 219-221 on `stealth-check/www/rangethumb.html`. They check that the value is unchanged with no input or change event, that the range has focus, and that one trusted mousedown lands inside the thumb box. `probe.js` logs each mousedown's `isTrusted`.

### Docs

`DESIGN-abx.md`, `TELLS.md` C3 and `DECISIONS.md` are updated. The commit message also names `skills/browser/SKILL.md`. The diff summary outside `evidence/` lists no change to that file or to the `stealth-check/` files.

### Evidence

`evidence/` holds the coder and verifier records for each round, two code review rounds, the gatekeeper report, the gates and the rebased unit run.

## P2

Loop 5 has merged 6 PRs, as of 11:14 +0800 on Dec 19. One item may need you: the fix for slow sites being handed off as hung (#235) is unproven. Its 9 focus and frontmost checks were not exercised because the screen was locked. The report says it needs one unlocked `t_abx.py` run on main.

Merged to main (+0800):
- 01:23: a test that checks SKILL.md's act-command list against the parser (#197, PR #367)
- 02:19: a date typing fix for a date with no field before it, and part lookup after the pacer's wait (#313, PR #368, lane B)
- 03:05: `--settle`, which waits for the page after the last key (#345, PR #369, lane A)
- 07:18: a click on a range input now presses its thumb, so the value stays (#346, PR #373)
- 09:39: `tabs` lists the agent's own tab chain with the current tab marked (#350, PR #375)
- 11:14: a page still loading from a slow site is no longer handed off as hung (#235, PR #333)

Work deferred at merge went to follow-up issues:
- Three nits and the browser proof for the date typing fix went to two issues (#370, #371).
- Two verifier nits on `--settle` went to one issue (#372).
- Five nits on the tab list went to one issue (#377).
- Three nits on the slow-site fix went to one issue (#378).

The lane A2 trial's success measures are not computed yet for loop 5. If the trial misses them, lane A goes back to serial.

## P3

### Summary

When the current tab closes while `cmd_tabs` runs, the agent gets `error: KeyError: 'C'` and exit 1. That message tells the agent nothing.

### Cause

`cmd_tabs` indexes `pages[self.tab.target_id]` at `abx/abx/cli.py:596-597`. It does not check that the current tab is still in the second `Target.getTargets` answer. If the tab closes between attach's target list and `cmd_tabs`'s target list, the lookup raises `KeyError`. A login popup that closes itself can cause this.

The window is a few milliseconds wide, so this is rare. The command does not report a false success.

### Reproduction

The repro uses a fake browser whose second target list lacks the current tab C.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`. The review also offered folding this into the follow-up issue.

### Origin

The first code review round on the tabs-list PR (#375, issue #350) found this as a correctness nit. It was deferred at merge (RV350-1). The verdict is in `evidence/issues/350-tabs-list/r1-review/verdict.json`, and the repro output is in `repro-closed-current.txt` beside it.

## P4

### Proof

The default lane and lane A2 ran at the same time, and no integration file has a `SETUP ERROR` line. The parallel A2 run had 2 failures. Run alone afterwards, A2 passed with the same totals as the default lane. The summaries here do not show which checks failed.

| Run | Ports | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default lane, parallel with A2 (`integration-default.txt`) | default | 215 | 0 | 6 | 676 | 0 |
| Lane A2, parallel with default (`integration-a2.txt`) | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2` | 213 | 2 | 6 | 676 | 1 |
| Lane A2, same command run alone (`integration-a2-rerun.txt`) | same as above | 215 | 0 | 6 | 676 | 0 |

`grep "SETUP ERROR"` over the three integration files finds 0 lines.

After the parallel runs and after the rerun, nothing listened on ports 9335 or 9336. `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exited 1 both times (`ports-after.txt`, `ports-after-rerun.txt`). This check did not cover web port 8871.

The screen was locked for these runs (`screen-state.txt`: frontmost `com.apple.loginwindow`). The 6 not-exercised checks in each run are focus, launch and prerender checks.

Load average from `sysctl -n vm.loadavg` (1, 5 and 15 minutes), before, during and after the runs:

| File | Time (PST, Dec 18 2026) | Load |
|---|---|---|
| `loadavg-before.txt` | 07:54:12 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | 08:12:12 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | 08:12:28 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | 08:30:25 | 2.58 3.06 3.69 |

Other checks:

- Unit tests: `cd abx && uv run pytest -q` gave 769 passed in 75.52s (`unit.txt`).
- Script syntax: with node v24.15.0, `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exited 0 (`node-check.txt`).
