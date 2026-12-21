## P1

A click on a native range input now presses the input's thumb, so the value stays (#346). On main, the click changed the value in 23 of 25 clicks on `rangethumb.html`.

### What changed in `abx/abx/page.py`

- **The press point comes from the thumb's box.** `click_node` used to take the point from the input's whole box, a point on the track, and Chrome moved the thumb there. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree. `DOM.describeNode`, which is allowlisted, finds it the way `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- **The press point stays inside the input's box.** A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with "covered by body" (verifier finding V346-1). The point now comes from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box.
- **An input's own attributes never match its part.** `_parts` tested the node it was given before that node's shadow tree. `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track (review finding R346-1). In real Chrome the value moved 9 of 10 times while abx printed ok. `first_part` shares the walk, so `<input type=date role=spinbutton>` was pressed in its box and its first part went unpressed. `_parts` now yields only nodes below the one it is given, which fixes both callers.
- **One shared walk.** `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`.

### Tests

- `abx/tests/test_range_click.py` (new, 195 lines) uses a fake Chrome. The press lands inside the thumb's box at the low end, at the high end, on a vertical range and on a custom thumb larger than its input. A range under a named dialog is still refused, and the refusal names the dialog.
- The cropped-thumb tests were red before their fix: 24 of 40 failed with `NotClickable: covered by body`.
- The own-attribute tests were red before their fix: 21 of 21 (`rvf1-coder/red.txt`).
- `abx/tests/test_type.py` gains 18 lines.

The commit messages and diff summary give no final pass counts. The coder, verifier, code review and gatekeeper evidence, including the rebased unit run, is under `evidence/`.

### Docs

`DECISIONS.md` (+52), `DESIGN-abx.md` and `TELLS.md` (C3).

### To check

The commit messages also name `skills/browser/SKILL.md`, `stealth-check/t_abx.py` checks 219-221, `stealth-check/www/rangethumb.html` and `probe.js`. The diff summary does not list these files.

## P2

Loop 5 has six PRs merged on main as of 11:14 +0800 on 2026-12-19. I need one thing from you: an unlocked screen for one `t_abx.py` run on main.

**Why the run is needed.** The slow-site fix (#235) is unproven. Its 9 focus and frontmost checks were not exercised because the screen was locked. Its report says the PR needs one unlocked `t_abx.py` run on main.

**Merged, 01:23 to 11:14:**

- A test checks SKILL.md's act-command list against the parser (#197, PR #367).
- The date recipe works without a field before it, and part lookup runs after the pacer's wait (#313, PR #368, lane B).
- `--settle` waits for the page after the last key (#345, PR #369, lane A).
- A click presses a native range input's thumb, so the value stays (#346, PR #373).
- `tabs` lists the agent's own tab chain, with the current tab marked (#350, PR #375).
- A page still loading from a slow site is no longer handed off as hung (#235, PR #333).

**Deferred at merge:**

- Date recipe (#313): three nits and the browser proof, now #370 and #371.
- `--settle` (#345): two verifier nits, now #372.
- Tab list (#350): five nits, now #377.
- Slow site (#235): three nits, now #378.

**Lane A2 trial (L5-P1).** No verdict yet. The success measures are not computed for loop 5. The trial passes if all of these hold:

- Wall-hours per counted attempt are at least 30% below loop 4's.
- There are zero "SETUP ERROR: port" lines.
- #340 has at most 2 flake comments.
- Nothing is listening on 9335 or 9350 afterwards.

Otherwise lane A reverts to serial.

## P3

`cmd_tabs` fails with `error: KeyError: 'C'`, exit 1, when the current tab closes between attach's target list and `cmd_tabs`'s own. The message tells the agent nothing.

### Cause

`cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer (`abx/abx/cli.py:596-597`).

### Impact

A login popup that closes itself can trigger this. The window is a few milliseconds wide, so the failure is rare. It reports no false success. The reviewer rated it a nit.

### Reproduce

The repro uses a fake browser whose second target list lacks the current tab `C`.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

The finding names no test to add.

### Origin

Code review round 1 of the tab-list PR (PR #375, issue #350) found this under the correctness lens. The reviewer reproduced it, and it was deferred at merge (finding RV350-1).

- `evidence/issues/350-tabs-list/r1-review/verdict.json`
- `evidence/issues/350-tabs-list/r1-review/repro-closed-current.txt`

## P4

### Proof

The default lane and lane A2 ran their integration suites at the same time, and the saved output shows no port clash. The three integration files contain 0 `SETUP ERROR` lines, and nothing was listening on 9335 or 9336 after the runs.

The parallel A2 run failed 2 checks and exited 1. The same A2 command passed every check when run alone. The saved output does not say which 2 checks failed or why.

All files are in `evidence/skills-lane-a2/`.

#### Integration runs

| Run | How it ran | PASS | FAIL | Not exercised | INFO | Exit | File |
|---|---|---|---|---|---|---|---|
| Default ports | In parallel with the A2 run | 215 | 0 | 6 | 676 | 0 | `integration-default.txt` |
| A2 | In parallel with the default run | 213 | 2 | 6 | 676 | 1 | `integration-a2.txt` |
| A2 rerun | Same A2 command, alone | 215 | 0 | 6 | 676 | 0 | `integration-a2-rerun.txt` |

The A2 runs used `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

Each run left 6 focus, launch and prerender checks not exercised. The screen was locked: the frontmost app was `com.apple.loginwindow` (`screen-state.txt`).

#### Ports

- `grep "SETUP ERROR"` over the three integration files returns 0 lines.
- After the parallel runs, `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1, so nothing is listening (`ports-after.txt`).
- After the A2 rerun, the same command exits 1 (`ports-after-rerun.txt`).

#### Machine load

`sysctl -n vm.loadavg` gives the 1, 5 and 15 minute averages.

| When | Time | 1 min | 5 min | 15 min | File |
|---|---|---|---|---|---|
| Before the parallel runs | Fri Dec 18 07:54:12 PST 2026 | 7.52 | 7.03 | 5.30 | `loadavg-before.txt` |
| 20 s into the parallel runs | (not recorded) | 7.14 | 6.98 | 5.32 | `loadavg-during.txt` |
| After the parallel runs | Fri Dec 18 08:12:12 PST 2026 | 2.74 | 3.53 | 4.33 | `loadavg-after.txt` |
| Before the A2 rerun | Fri Dec 18 08:12:28 PST 2026 | 2.36 | 3.40 | 4.27 | `loadavg-a2-rerun-before.txt` |
| After the A2 rerun | Fri Dec 18 08:30:25 PST 2026 | 2.58 | 3.06 | 3.69 | `loadavg-a2-rerun-after.txt` |

#### Other checks

- Unit tests: `cd abx && uv run pytest -q` reports 769 passed in 75.52s (`unit.txt`).
- Script syntax: `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 on node v24.15.0 (`node-check.txt`).
