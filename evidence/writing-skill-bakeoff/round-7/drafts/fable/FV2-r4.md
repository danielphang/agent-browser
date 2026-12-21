## P1

A click on a native range input now presses the input's thumb, so the value stays (#346).

On main, `click_node` took its press point from the input's whole box. That point lies on the track, and Chrome moved the thumb there. Main changed the value in 23 of 25 clicks on `rangethumb.html`.

### Changes in `abx/abx/page.py`

- The press point comes from the thumb's box. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, as `first_part` finds date parts. Every guard and hit test still judges the input, so an element that covers the input is named as on main.
- The press point stays inside the input's box. A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part, which Chrome hit-tests to `<body>`. Click and hover failed with "covered by body" (round 1 verifier finding V346-1). The point now comes from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box.
- A range or date input's own attributes never count as its part (review finding R346-1). `_parts` tested the node it was given before that node's shadow tree. So `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track. In real Chrome the value moved 9 of 10 times while abx printed ok. `first_part` shares the walk, so `<input type=date role=spinbutton>` was pressed in its own box. Its first part was not the target. `_parts` now yields only nodes below the one it is given, which fixes both callers.
- `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`.

### Tests

- `abx/tests/test_range_click.py` adds 195 lines and `abx/tests/test_type.py` gains 18 lines.
- With a fake Chrome, the press lands inside the thumb's box: low end, high end, vertical, and a custom thumb larger than its input. A range under a named dialog is still refused, and the refusal names the dialog.
- Before the cropped-thumb fix, 24 of 40 tests failed with `NotClickable: covered by body`.
- Before the own-attribute fix, 21 of 21 tests failed on the unfixed `page.py` (`rvf1-coder/red.txt`).

### Docs and evidence

- `DESIGN-abx.md`, `TELLS.md` (C3) and `DECISIONS.md` are updated.
- `evidence/` holds the coder, verifier, code review and gatekeeper reports, including the gates and the rebased unit run.
- The commit messages also name `stealth-check/t_abx.py` checks 219-221, `probe.js` and `skills/browser/SKILL.md`. The diff summary outside `evidence/` does not list those files.

## P2

Loop 5 has six PRs merged on main, and I need one thing from you. These notes are as of 11:14 +0800 on 2026-12-19.

I need an unlocked screen for one `t_abx.py` run on main. The slow-site fix (#235) is unproven. The screen was locked, so 9 focus and frontmost checks were not exercised. Its report says the PR needs that one unlocked run.

Merged:

- A test checks SKILL.md's act-command list against the parser (#197, PR #367).
- A `type` fix covers the date recipe without a field before it, and the part lookup after the pacer's wait (#313, PR #368, lane B).
- `type --settle` waits for the page after the last key (#345, PR #369, lane A).
- A click presses a native range input's thumb, so the value stays (#346, PR #373).
- `tabs` lists the agent's own tab chain, with the current tab marked (#350, PR #375).
- A page still loading from a slow site is not handed off as hung (#235, PR #333).

Deferred at merge:

- The `type` date fix (#313) has three nits and the browser proof deferred (#370, #371).
- `--settle` (#345) has two verifier nits deferred (#372).
- The tabs list (#350) has five nits deferred (#377).
- The slow-site fix (#235) has three nits deferred (#378).

The lane A2 trial (L5-P1) has no result yet. Its success measures are not computed for loop 5. The trial passes if all of these hold:

- Wall-hours per counted attempt are at least 30% below loop 4's.
- There are zero "SETUP ERROR: port" lines.
- The flake comments number at most 2 (on #340).
- Nothing is listening on 9335 or 9350 afterwards.

Otherwise lane A goes back to serial.

## P3

When the current tab closes while `cmd_tabs` runs, the agent gets `error: KeyError: 'C'` and exit 1. That message tells the agent nothing.

### Cause

`cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer (`abx/abx/cli.py:596-597`). If the tab closes between attach's target list and `cmd_tabs`'s target list, the lookup raises `KeyError`. A login popup that closes itself is one case.

### Impact

The window is a few milliseconds wide, so this is rare. It reports no false success.

### Reproduction

The repro uses a fake browser whose second target list lacks the current tab C.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

Code review round 1 of the tabs-list PR (#375, issue #350) found and reproduced this. It was deferred at merge. The finding is a nit under the correctness lens (RV350-1). The verdict and repro output are in `evidence/issues/350-tabs-list/r1-review/`, in `verdict.json` and `repro-closed-current.txt`.

## P4

### Proof

The two lanes ran in parallel, and the saved output shows no port clash. The integration output has 0 `SETUP ERROR` lines, and nothing was left listening on 9335 or 9336. The A2 run failed 2 checks in parallel and had 0 failures when run alone. All files are in `evidence/skills-lane-a2/`.

#### Integration runs

| Run | PASS | FAIL | Not exercised | INFO | Exit | File |
|---|---|---|---|---|---|---|
| Default ports, in parallel with A2 | 215 | 0 | 6 | 676 | 0 | `integration-default.txt` |
| A2, in parallel with default | 213 | 2 | 6 | 676 | 1 | `integration-a2.txt` |
| A2, same command, run alone | 215 | 0 | 6 | 676 | 0 | `integration-a2-rerun.txt` |

The A2 runs used `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

The saved output given here does not name the 2 checks that failed in the parallel A2 run. It gives no cause.

Each run left 6 focus, launch and prerender checks not exercised. The screen was locked: the frontmost app was `com.apple.loginwindow` (`screen-state.txt`).

#### Ports

- `grep "SETUP ERROR"` over the three integration files returns 0 lines.
- After the parallel runs, `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1, so nothing is listening (`ports-after.txt`).
- After the A2 rerun, the same command exits 1 (`ports-after-rerun.txt`).

#### Machine load

Load averages come from `sysctl -n vm.loadavg` (1, 5 and 15 min).

| When | Time | Load | File |
|---|---|---|---|
| Before the parallel runs | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 | `loadavg-before.txt` |
| 20 s into the parallel runs | not given | 7.14 6.98 5.32 | `loadavg-during.txt` |
| After the parallel runs | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 | `loadavg-after.txt` |
| Before the A2 rerun | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 | `loadavg-a2-rerun-before.txt` |
| After the A2 rerun | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 | `loadavg-a2-rerun-after.txt` |

#### Unit tests and script check

- `cd abx && uv run pytest -q` reports 769 passed in 75.52s (0:01:15) (`unit.txt`).
- `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 on node v24.15.0 (`node-check.txt`).
