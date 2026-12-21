## P1

A click on a native range input now presses the input's thumb, so the value stays (#346).

### The bug

`click_node` took its press point from the input's whole box, which is a point on the track, and Chrome moved the thumb there. On main, the value changed in 23 of 25 clicks on `rangethumb.html`.

### What changes in `abx/abx/page.py`

- The press point comes from the thumb's box. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, as `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- The press point stays inside the input's box. A custom thumb larger than its range, cropped by an `overflow:hidden` box, used to get a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with 'covered by body' (round 1 verifier finding V346-1). The point is now drawn from the part of the thumb's box inside the input's box. With no overlap, it is drawn from the thumb's box.
- An input's own attributes never match its part. `_parts` tested the node it was given before that node's shadow tree, so `<input type=range id=thumb>` stood in for its own thumb and the click pressed anywhere on the track. The value moved 9 of 10 in real Chrome while abx printed ok (review finding R346-1). `_parts` now yields only nodes below the one it is given.
- The same change fixes `first_part`, which shares the walk. Before it, `<input type=date role=spinbutton>` was pressed in its box and its first part was missed.
- `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`.

### Tests

- `abx/tests/test_range_click.py` adds 195 lines and `abx/tests/test_type.py` adds 18.
- With a fake Chrome, the press lands inside the thumb's box at the low end, at the high end, on a vertical range and on a custom thumb larger than its input.
- A range under a named dialog is still refused, and the refusal names the dialog.
- The cropped-thumb tests were red on the branch's `page.py` before the fix: 24 of 40 failed with `NotClickable: covered by body`.
- The own-attribute tests were red on the unfixed `page.py`: 21 of 21 (`rvf1-coder/red.txt`).

### Docs and evidence

- `DECISIONS.md` (+52), `DESIGN-abx.md` and `TELLS.md` (C3) are updated.
- The commit messages also name `skills/browser/SKILL.md`, `stealth-check/t_abx.py` checks 219-221 and `probe.js`. The diff summary outside `evidence/` does not list those files.
- `evidence/` holds the coder and verifier records, two rounds of code review, and the gatekeeper report with the gates and the rebased unit run.

## P2

Loop 5 has six PRs merged on main as of 11:14 +0800 on 2026-12-19.

The slow-site fix (#235, PR #333) is merged but unproven: its 9 focus and frontmost checks were not exercised because the screen was locked. Its report says it needs one `t_abx.py` run on main with the screen unlocked, so that run is the one thing I need from you.

#### Merged, oldest first

- A test checks SKILL.md's act-command list against the parser (#197, PR #367).
- The `type` fix covers the date recipe without a field before it, and the part lookup after the pacer's wait (#313, PR #368). Three nits and the browser proof are deferred (#370, #371).
- `type --settle` waits for the page after the last key (#345, PR #369). Two verifier nits are deferred (#372).
- A click presses a native range input's thumb, so the value stays (#346, PR #373).
- `tabs` lists the agent's own tab chain, with the current tab marked (#350, PR #375). Five nits are deferred (#377).
- A page still loading from a slow site is not handed off as hung (#235, PR #333). Three nits are deferred (#378).

#### Lane A2 trial

The trial is not scored yet, because its success measures are not computed for loop 5 (L5-P1). It succeeds if all four hold:

- wall-hours per counted attempt at least 30% below loop 4's
- zero "SETUP ERROR: port" lines
- at most 2 flake comments on #340
- nothing listening on 9335 or 9350 afterwards

If any measure fails, lane A reverts to serial.

## P3

`cmd_tabs` prints `error: KeyError: 'C'` and exits 1 when the current tab closes just before it lists the tabs. The message tells the agent nothing.

### What happens

`cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer (`abx/abx/cli.py:596-597`). If the tab closes between attach's target list and `cmd_tabs`'s, the lookup raises `KeyError`. A login popup that closes itself is one such case.

The window is a few milliseconds wide, so this is rare. The command reports no false success.

### Reproduce

The script uses a fake browser whose second target list lacks the current tab `C`.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

The reviewer reproduced it. The saved output is in `evidence/issues/350-tabs-list/r1-review/repro-closed-current.txt`.

### Fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

Code review round 1 of the tabs-list PR found this, and it was deferred at merge (finding RV350-1, PR #375, issue #350). Its severity is nit and its lens is correctness. The finding is recorded in `evidence/issues/350-tabs-list/r1-review/verdict.json`.

## P4

### Proof

The default lane and lane A2 ran in parallel, and the runs show no sign of a port clash. The three integration files contain 0 "SETUP ERROR" lines, and nothing was listening on 9335 or 9336 after the runs.

The parallel A2 run still failed 2 checks and exited 1. The same A2 command, run alone, passed 215 checks with 0 failures. The summary line does not name the two failed checks or their cause.

All raw files are in `evidence/skills-lane-a2/`.

#### Integration runs

The A2 runs set `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

| Run | File | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default ports, in parallel with A2 | `integration-default.txt` | 215 | 0 | 6 | 676 | 0 |
| A2, in parallel with default | `integration-a2.txt` | 213 | 2 | 6 | 676 | 1 |
| A2, run alone | `integration-a2-rerun.txt` | 215 | 0 | 6 | 676 | 0 |

Each run left 6 focus, launch and prerender checks not exercised. The screen was locked: `screen-state.txt` records `com.apple.loginwindow` as frontmost.

#### Ports

- `grep "SETUP ERROR"` over the three integration files returns 0 lines.
- After the parallel runs, `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1, so nothing is listening (`ports-after.txt`).
- After the rerun, the same command exits 1 (`ports-after-rerun.txt`).
- The `lsof` check covers 9335 and 9336. It does not cover the A2 web port, 8871.

#### Machine load

Load averages come from `sysctl -n vm.loadavg` (1, 5 and 15 minutes).

| File | When | 1 min | 5 min | 15 min |
|---|---|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 | 7.03 | 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 | 6.98 | 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 | 3.53 | 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 | 3.40 | 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 | 3.06 | 3.69 |

#### Other checks

- Unit tests pass: `cd abx && uv run pytest -q` reports 769 passed in 75.52s (`unit.txt`).
- The burn-down script parses: `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 on node v24.15.0 (`node-check.txt`).
