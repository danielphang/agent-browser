## P1

A click on a native range input now presses the input's thumb, so the value stays (#346). On main, `click_node` took its press point from the input's whole box, a point on the track, and Chrome moved the thumb there. Main changed the value in 23 of 25 clicks on `rangethumb.html`.

### Changes in `abx/abx/page.py`

- `click_node` takes the press point from the thumb's box. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, as `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- The press point stays inside the input's box. A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part, which Chrome hit-tests to `<body>`. Click and hover then failed with `covered by body` (verifier finding V346-1). The point now comes from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box.
- A range or date input's own attributes never count as its part (review finding R346-1). `_parts` tested the node it was given before that node's shadow tree, so `<input type=range id=thumb>` stood in for its own thumb and the click pressed anywhere on the track. The value moved 9 of 10 in real Chrome while abx printed ok. `first_part` shares the walk, so `<input type=date role=spinbutton>` was pressed in its box and its first part went unpressed. `_parts` now yields only nodes below the one it is given, which fixes both callers.
- `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`.

### Tests

The tests are in `abx/tests/test_range_click.py` (+195) and `abx/tests/test_type.py` (+18).

- With a fake Chrome, the press lands inside the thumb's box at the low end, at the high end, on a vertical range, and on a custom thumb larger than its input.
- A range under a named dialog is still refused, and the refusal names the dialog.
- Click and hover on a cropped thumb get a point where the thumb shows. Before the fix, 24 of 40 failed with `NotClickable: covered by body`.
- An input whose own attributes match a part is covered. These tests were 21 of 21 red on the unfixed `page.py` (`rvf1-coder/red.txt`).

The gatekeeper report, the gates and the rebased unit run are in `evidence/`.

### Docs

`DECISIONS.md` (+52), `DESIGN-abx.md` and `TELLS.md` (C3) are updated.

The commit messages also name `skills/browser/SKILL.md`, `probe.js`, and checks 219-221 in `stealth-check/t_abx.py` on `stealth-check/www/rangethumb.html`. The diff summary outside `evidence/` does not list those files.

## P2

Loop 5 has six PRs merged on main as of 11:14 +0800 on 2026-12-19. I need one thing from you: the screen unlocked for one `t_abx.py` run on main.

That run is for the slow-site fix (#235, PR #333). It is merged but unproven. 9 focus and frontmost checks were not exercised because the screen was locked, and the report says the PR needs one unlocked `t_abx.py` run on main.

Merged, oldest first:

- A test checks SKILL.md's act-command list against the parser (#197, PR #367).
- The date recipe works without a field before it, and the part lookup runs after the pacer's wait (#313, PR #368).
- `--settle` waits for the page after the last key (#345, PR #369).
- A click on a native range input presses its thumb, so the value stays (#346, PR #373).
- The tabs command lists the agent's own tab chain, with the current tab marked (#350, PR #375).
- A page still loading from a slow site is no longer handed off as hung (#235, PR #333).

Deferred at merge:

- The date recipe's three nits and its browser proof moved to #370 and #371.
- The two verifier nits on `--settle` moved to #372.
- The five nits on the tabs list moved to #377.
- The three nits on the slow-site fix moved to #378.

The lane A2 trial (L5-P1) has no result yet. Its success measures are not computed for loop 5. The trial succeeds if all of these hold:

- Wall-hours per counted attempt are at least 30% below loop 4's.
- There are zero "SETUP ERROR: port" lines.
- #340 has at most 2 flake comments.
- Nothing is listening on 9335 or 9350 afterwards.

Otherwise lane A reverts to serial.

## P3

`cmd_tabs` fails with `error: KeyError: 'C'` and exit 1 when the current tab closes between attach's target list and `cmd_tabs`'s own. The message tells the agent nothing.

### Cause

`cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer (`abx/abx/cli.py:596-597`). A login popup that closes itself can trigger this.

### Impact

The window is a few milliseconds wide, so the failure is rare. It reports no false success. The reviewer rated it a nit under the correctness lens.

### Reproduction

The repro uses a fake browser whose second target list lacks the current tab C. The reviewer reproduced the failure.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

Code review round 1 of the tabs-list PR (#375, issue #350) raised this as finding RV350-1, and it was deferred at merge. The finding is in `evidence/issues/350-tabs-list/r1-review/verdict.json`. The saved repro output is `repro-closed-current.txt` in the same directory.

## P4

### Proof

The default lane and lane A2 ran their integration suites in parallel, and none of the integration output contains a `SETUP ERROR` line. The A2 run failed 2 checks in parallel and passed all of them when rerun alone. The saved summaries do not say which 2 checks failed or why.

All raw files are in `evidence/skills-lane-a2/`.

#### Integration runs

| Run | Ports and base | PASS | FAIL | Not exercised | INFO | Exit | File |
|---|---|---|---|---|---|---|---|
| Default lane, in parallel with A2 | default ports | 215 | 0 | 6 | 676 | 0 | `integration-default.txt` |
| Lane A2, in parallel | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2` | 213 | 2 | 6 | 676 | 1 | `integration-a2.txt` |
| Lane A2, same command, run alone | same as above | 215 | 0 | 6 | 676 | 0 | `integration-a2-rerun.txt` |

`grep "SETUP ERROR"` over the three integration files returns 0 lines.

In each run, 6 focus, launch and prerender checks were not exercised. The screen was locked, with `com.apple.loginwindow` frontmost (`screen-state.txt`).

#### Ports afterwards

Nothing was listening on 9335 or 9336 after the parallel runs or after the rerun. `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exited 1 both times (`ports-after.txt`, `ports-after-rerun.txt`).

#### Machine load

Load averages come from `sysctl -n vm.loadavg` (1, 5 and 15 minutes).

| When | Time | Load | File |
|---|---|---|---|
| Before the parallel runs | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 | `loadavg-before.txt` |
| 20 s into the parallel runs | | 7.14 6.98 5.32 | `loadavg-during.txt` |
| After the parallel runs | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 | `loadavg-after.txt` |
| Before the A2 rerun | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 | `loadavg-a2-rerun-before.txt` |
| After the A2 rerun | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 | `loadavg-a2-rerun-after.txt` |

#### Unit tests and script check

The unit tests pass: `cd abx && uv run pytest -q` reports 769 passed in 75.52s (`unit.txt`).

The burn-down script parses: `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 on node v24.15.0 (`node-check.txt`).
