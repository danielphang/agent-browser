## P1

A click on a native range input now presses the input's thumb, so the value stays (#346).

### What was wrong

`click_node` took its press point from the input's whole box. That point lay on the track, and Chrome moved the thumb there. On main, the value changed in 23 of 25 clicks on `rangethumb.html`.

### What changed

- **Press point.** The point now comes from the thumb's box. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, as `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- **Cropped thumb.** A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with `covered by body` (round 1 verifier finding V346-1). The point is now drawn from the part of the thumb's box inside the input's box. With no overlap, it is drawn from the thumb's box.
- **Input's own attributes.** `_parts` tested the node it was given before that node's shadow tree (review finding R346-1).
  - `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track. In real Chrome the value moved in 9 of 10 clicks while abx printed ok.
  - `<input type=date role=spinbutton>` was pressed in its box when the press belongs on its first part.
  - `_parts` now yields only nodes below the one it is given, which fixes both callers.
- **Refactor.** `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`.

### Tests

- `abx/tests/test_range_click.py` is new and uses a fake Chrome. The press lands inside the thumb's box at the low end, at the high end, on a vertical range and on a custom thumb larger than its input. A range under a named dialog is still refused, and the refusal names the dialog.
- The cropped-thumb tests were red before their fix: 24 of 40 failed with `NotClickable: covered by body`.
- The own-attribute tests were red on the unfixed `page.py`: 21 of 21 (`rvf1-coder/red.txt`).
- The commit messages also describe `stealth-check/t_abx.py` checks 219-221 on `stealth-check/www/rangethumb.html`: the value is unchanged with no input/change event, the range is focused, and one trusted mousedown lands inside the thumb box. `probe.js` logs each mousedown's `isTrusted`.

### Files outside `evidence/`

```
 DECISIONS.md                  |  52 +
 DESIGN-abx.md                 |  10 +-
 TELLS.md                      |   2 +-
 abx/abx/page.py               |  43 +-
 abx/tests/test_range_click.py | 195 +
 abx/tests/test_type.py        |  18 +
```

The commit messages name `skills/browser/SKILL.md` and the `stealth-check/` files as changed, and this diff summary does not list them.

The verifier, code review and gatekeeper reports for each round are in the evidence commits.

## P2

Loop 5 has six changes merged on main, and one of them needs you. The slow-site fix (#235) is unproven until `t_abx.py` runs once on main with the screen unlocked. The screen was locked, so 9 focus and frontmost checks were not exercised.

Merged as of 2026-12-19 11:14 +0800:

- 01:23: a test checks SKILL.md's act-command list against the parser (#197, PR #367)
- 02:19: date recipe fix for typing (#313, PR #368)
- 03:05: `--settle` waits for the page after the last key (#345, PR #369)
- 07:18: a range click presses the thumb, so the value stays (#346, PR #373)
- 09:39: `tabs` lists the agent's own tab chain, current tab marked (#350, PR #375)
- 11:14: a page still loading from a slow site is no longer handed off as hung (#235, PR #333)

Deferred at merge:

- Date recipe: three nits and the browser proof (#370, #371)
- `--settle`: two verifier nits (#372)
- Tabs list: five nits (#377)
- Slow-site fix: three nits (#378)

The lane A2 trial (L5-P1) has no result yet. Its success measures are not computed for loop 5:

- wall-hours per counted attempt at least 30% below loop 4's
- zero "SETUP ERROR: port" lines
- at most 2 flake comments on #340
- nothing listening on 9335 or 9350 afterwards

If the trial misses these, lane A reverts to serial.

## P3

`cmd_tabs` fails with `error: KeyError: 'C'` and exit 1 when the current tab closes just before it runs. The message tells the agent nothing.

### Cause

`cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer (`abx/abx/cli.py:596-597`). If the tab closes between attach's target list and `cmd_tabs`'s target list, the lookup raises `KeyError`. A login popup that closes itself is one such case.

### Impact

The window is a few milliseconds wide, so the failure is rare. It reports no false success. The reviewer rated it a nit.

### Reproduction

The reproduction uses a fake browser whose second target list lacks the current tab `C`. The reviewer reproduced the failure, and the output is saved in `evidence/issues/350-tabs-list/r1-review/repro-closed-current.txt`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

Raise a `Fail` with a plain message when `chain[0]` is not in `pages`. The reviewer's example message is `this tab was closed; run the command again`.

### Origin

Code review round 1 of PR #375 (issue #350) found this under the correctness lens and it was deferred at merge. The finding is RV350-1 in `evidence/issues/350-tabs-list/r1-review/verdict.json`.

## P4

### Proof

The two lanes ran in parallel and neither hit a setup error, but the parallel A2 run failed 2 checks. The same A2 command passed all of them when run alone. The saved summaries shown here do not name the two failed checks or their cause.

#### Integration runs

| Run | File | Ports | Result |
|---|---|---|---|
| Default lane, in parallel with A2 | `integration-default.txt` | default | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO; exit 0 |
| A2 lane, in parallel | `integration-a2.txt` | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2` | 213 PASS, 2 FAIL, 6 not exercised, 676 INFO; exit 1 |
| A2 lane, alone | `integration-a2-rerun.txt` | same A2 command | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO; exit 0 |

#### Port checks

- `grep "SETUP ERROR"` over the three integration files finds 0 lines.
- After the parallel runs, nothing listens on 9335 or 9336: `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1 (`ports-after.txt`).
- After the A2 rerun, the same command exits 1 again (`ports-after-rerun.txt`).

#### Machine load

Load averages come from `sysctl -n vm.loadavg` (1, 5 and 15 minutes).

| File | When | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

#### Other checks

- Unit tests pass: `cd abx && uv run pytest -q` reports 769 passed in 75.52s (`unit.txt`).
- The burn-down script parses: `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 on node v24.15.0 (`node-check.txt`).

#### Not exercised

The screen was locked during the runs, with `com.apple.loginwindow` frontmost (`screen-state.txt`). In each run, 6 focus, launch and prerender checks were not exercised.
