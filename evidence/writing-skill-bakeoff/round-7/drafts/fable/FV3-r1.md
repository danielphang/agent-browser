## P1

A click on a native range input now presses the input's thumb, so the value stays (#346).

On main, `click_node` took its press point from the input's whole box. That point lies on the track, and Chrome moved the thumb there. Main changed the value in 23 of 25 clicks on `rangethumb.html`.

### Changes in `abx/abx/page.py`

- The press point comes from the thumb's box. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, as `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- The press point stays inside the input's box. A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part, which Chrome hit-tests to `<body>`. Click and hover failed with `covered by body` (round 1 verifier, V346-1). The point is now drawn from the part of the thumb's box inside the input's box. With no overlap, it is drawn from the thumb's box.
- A range or date input's own attributes never match its part (review finding R346-1). `_parts` tested the node it was given before that node's shadow tree.
  - `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track. The value moved in 9 of 10 clicks in real Chrome while abx printed ok.
  - `<input type=date role=spinbutton>` was pressed in its own box and missed its first part.
  - `_parts` now yields only nodes below the one it is given, which fixes both callers.
- `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`.

### Tests

- `abx/tests/test_range_click.py` is new (195 lines). With a fake Chrome, the press lands inside the thumb's box. The cases are the low end, the high end, a vertical range, and a custom thumb larger than its input. A range under a named dialog is still refused, and the refusal names the dialog.
- The cropped-thumb tests were red before their fix: 24 of 40 failed with `NotClickable: covered by body`.
- The own-attribute tests were red before their fix: 21 of 21 failed on the unfixed `page.py` (`rvf1-coder/red.txt`).
- `abx/tests/test_type.py` gains 18 lines.
- The first test commit also describes checks 219-221 in `stealth-check/t_abx.py` on `stealth-check/www/rangethumb.html`. They check that the value is unchanged with no input/change event, the range is focused, and one trusted mousedown lands inside the thumb box. It also says `probe.js` logs each mousedown's `isTrusted`.

### Docs

`DESIGN-abx.md`, `TELLS.md` (C3) and `DECISIONS.md` (52 added lines) are updated.

### To check

The commit messages name `skills/browser/SKILL.md` and the `stealth-check` files, and the diff summary outside `evidence/` does not list them.

The branch also carries evidence commits: coder and verifier rounds, two code reviews, and the gatekeeper report with gates and a rebased unit run. Their results are not summarized here.

## P2

Loop 5 has six changes merged on main as of 11:14 +0800 on 2026-12-19. One item needs you: an unlocked screen for one test run.

The slow-site fix (#235) is unproven. 9 focus and frontmost checks were not exercised because the screen was locked. Its report says it needs one unlocked `t_abx.py` run on main.

Merged, times in +0800:

- 01:23: a test checks SKILL.md's act-command list against the parser (#197, PR #367).
- 02:19: the `type` date recipe works without a field before it, and the part lookup runs after the pacer's wait (#313, PR #368, lane B).
- 03:05: `type --settle` waits for the page after the last key (#345, PR #369, lane A).
- 07:18: a click presses a native range input's thumb, so the value stays (#346, PR #373).
- 09:39: `tabs` lists the agent's own tab chain, with the current tab marked (#350, PR #375).
- 11:14: a page still loading from a slow site is not handed off as hung (#235, PR #333).

Deferred at merge:

- From the date recipe fix (#313), three nits and the browser proof moved to follow-ups #370 and #371.
- From the `--settle` wait (#345), two verifier nits moved to follow-up #372.
- From the tabs list (#350), five nits moved to follow-up #377.
- From the slow-site fix (#235), three nits moved to follow-up #378.

The success measures for the lane A2 trial (L5-P1) are not computed yet for loop 5. The trial succeeds if all of these hold:

- Wall-hours per counted attempt are at least 30% below loop 4's.
- There are zero "SETUP ERROR: port" lines.
- There are at most 2 flake comments on item #340.
- Nothing is listening on 9335 or 9350 afterwards.

Otherwise we revert to a serial lane A.

## P3

`cmd_tabs` prints `error: KeyError: 'C'` and exits 1 when the current tab closes just before it lists the tabs. The message tells the agent nothing.

### What happens

`cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer (`abx/abx/cli.py:596-597`). If the tab closes between attach's target list and `cmd_tabs`'s target list, the lookup raises `KeyError`. A login popup that closes itself is one such case.

The window is a few milliseconds wide, so this is rare. The command reports no false success.

### Reproduction

The repro uses a fake browser whose second target list lacks the current tab `C`. The code reviewer reproduced it.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

Code review round 1 of the tabs-list change found this (PR #375, issue #350, finding RV350-1). Its severity is nit, under the correctness lens, and it was deferred at merge. The finding is in `evidence/issues/350-tabs-list/r1-review/verdict.json`, and the saved output is in `repro-closed-current.txt` in the same directory.

## P4

### Proof

The two lanes ran at the same time and no run reported a setup error. Nothing was listening on ports 9335 or 9336 afterwards. The A2 run failed 2 checks in parallel and had 0 failures when run alone. Which 2 checks failed, and why, is not recorded here.

All raw files are in `evidence/skills-lane-a2/`.

#### Integration runs

| Run | File | Result | Exit |
|---|---|---|---|
| Default ports, in parallel with the A2 run | `integration-default.txt` | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |
| A2 ports, in parallel | `integration-a2.txt` | 213 PASS, 2 FAIL, 6 not exercised, 676 INFO | 1 |
| A2 ports, same command, run alone | `integration-a2-rerun.txt` | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |

The A2 runs used `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

In every run, 6 focus, launch and prerender checks were not exercised. The screen was locked: `screen-state.txt` shows `com.apple.loginwindow` frontmost.

#### Port evidence

- `grep "SETUP ERROR"` over the three integration files finds 0 lines.
- After the parallel runs, `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1, so nothing is listening (`ports-after.txt`).
- After the A2 rerun, the same command exits 1 (`ports-after-rerun.txt`).

#### Machine load

`sysctl -n vm.loadavg` gives the 1, 5 and 15 minute load averages.

| File | When | Load average |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

#### Other checks

- Unit tests pass: `cd abx && uv run pytest -q` reports 769 passed in 75.52s (`unit.txt`).
- The burn-down script parses: `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 on node v24.15.0 (`node-check.txt`).
