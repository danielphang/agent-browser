## P1

A click on a native range input now presses its thumb, so the value stays (#346). On main, 23 of 25 clicks on `rangethumb.html` changed the value.

### Cause and fix

`click_node` took its press point from the input's whole box. That point lies on the track, and Chrome moved the thumb there. The point now comes from the thumb's box. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree. It is found with the allowlisted `DOM.describeNode`, as `first_part` finds date parts. Every guard and hit test still judges the input, so whatever covers the input is still named, as on main.

`_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`.

### Fixes from verification and review

The round 1 verifier found that a cropped thumb got a point outside the visible part (r1-verifier V346-1). The case is a custom thumb larger than its range, cropped by an `overflow:hidden` box. The point fell in the cropped part, which Chrome hit-tests to `<body>`, so click and hover failed with `covered by body`. The point now comes from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box.

Review fix wave 1 covers an input whose own attributes match a part (R346-1). `_parts` tested the node it was given before that node's shadow tree. So `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track. In real Chrome the value moved 9 of 10 times while abx printed ok. `first_part` shares the walk, so the press on `<input type=date role=spinbutton>` landed in the input's box. It belongs on the input's first part. `_parts` now yields only nodes below the one it is given, which fixes both callers.

### Tests

- `abx/tests/test_range_click.py` (new, 195 lines) uses a fake Chrome. The press lands inside the thumb's box in each of these cases:
  - at the low end
  - at the high end
  - on a vertical range
  - on a custom thumb larger than its input
- A range under a named dialog is still refused, and the refusal names the dialog.
- The cropped-thumb tests cover click and hover. Before the fix, 24 of 40 failed with `NotClickable: covered by body`.
- All 21 own-attribute tests failed on the unfixed `page.py` (`rvf1-coder/red.txt`).
- `abx/tests/test_type.py` gains 18 lines.

The commit messages do not state the final test counts. The gatekeeper report, gates and rebased unit run are in the last evidence commit (0fabc19f).

### Files outside `evidence/`

```
 DECISIONS.md                  |  52 +
 DESIGN-abx.md                 |  10 +-
 TELLS.md                      |   2 +-
 abx/abx/page.py               |  43 +-
 abx/tests/test_range_click.py | 195 +
 abx/tests/test_type.py        |  18 +
```

The `TELLS.md` change is to C3.

The commit messages also name three changes that this diff summary does not list:

- Checks 219-221 in `stealth-check/t_abx.py`, run on `stealth-check/www/rangethumb.html`. They check that the value is unchanged with no input/change event, that the range is focused, and that one trusted mousedown lands inside the thumb box.
- A `probe.js` change that logs each mousedown's `isTrusted`.
- A doc update to `skills/browser/SKILL.md`.

## P2

Loop 5 has six PRs merged on main as of 11:14 +0800 on 2026-12-19. I need one thing from you: the screen unlocked for one `t_abx.py` run on main.

That run is for the slow-site fix (issue #235), which is unproven. Its 9 focus and frontmost checks were not exercised because the screen was locked. Its report says the PR needs one unlocked `t_abx.py` run on main.

Merged, oldest first:

- Test that checks SKILL.md's act-command list against the parser (issue #197, PR #367)
- Date recipe fix for `type` (issue #313, PR #368)
- `type --settle`, which waits for the page after the last key (issue #345, PR #369)
- Range input click presses the thumb, so the value stays (issue #346, PR #373)
- `tabs` lists the agent's own tab chain, current tab marked (issue #350, PR #375)
- A page still loading from a slow site is no longer handed off as hung (issue #235, PR #333)

Deferred at merge:

- Date recipe: three nits and the browser proof (#370, #371)
- `--settle`: two verifier nits (#372)
- Tabs list: five nits (#377)
- Slow-site fix: three nits (#378)

The lane A2 trial (L5-P1) has no result yet. Its success measures are not computed yet for loop 5. The measures are:

- wall-hours per counted attempt at least 30% below loop 4's
- zero "SETUP ERROR: port" lines
- at most 2 flake comments (on #340)
- nothing listening on 9335 or 9350 afterwards

If any of them fails, lane A goes back to serial.

## P3

`cmd_tabs` fails with `error: KeyError: 'C'`, exit 1, when the current tab closes between attach's target list and `cmd_tabs`'s own. The message tells the agent nothing.

### Cause

`cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer (`abx/abx/cli.py:596-597`). A login popup that closes itself can trigger this.

### Impact

The failure is rare, because the window is a few milliseconds wide. It reports no false success.

### Reproduction

The repro script uses a fake browser whose second target list lacks the current tab `C`. The reviewer reproduced the failure:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

The saved output is in `evidence/issues/350-tabs-list/r1-review/repro-closed-current.txt`.

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

Code review round 1 of the tabs-list PR (#375, issue #350) raised this as a correctness nit, and it was deferred at merge. The reviewer's finding (RV350-1) is in `evidence/issues/350-tabs-list/r1-review/verdict.json`.

## P4

### Proof

The default-port run and the A2 run ran in parallel, and neither output contains a `SETUP ERROR` line. The A2 run had 2 FAIL in parallel and 0 FAIL when run alone. The summary lines do not say which 2 checks failed or why.

Raw files are in `evidence/skills-lane-a2/`.

#### Integration runs

| Run | File | Settings | Summary | Exit |
|---|---|---|---|---|
| Default-port run, in parallel with A2 | `integration-default.txt` | default ports | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |
| A2 run, in parallel | `integration-a2.txt` | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2` | 213 PASS, 2 FAIL, 6 not exercised, 676 INFO | 1 |
| A2 run, alone | `integration-a2-rerun.txt` | same A2 command | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |

The screen was locked during the runs (`screen-state.txt`: frontmost `com.apple.loginwindow`). In each run, 6 focus, launch and prerender checks were not exercised.

#### Ports

- `grep "SETUP ERROR"` over the three integration files returns 0 lines.
- After the parallel runs, nothing listens on 9335 or 9336: `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1 (`ports-after.txt`).
- After the A2 rerun, the same command exits 1 again (`ports-after-rerun.txt`).

#### Machine load

Load averages come from `sysctl -n vm.loadavg` (1, 5 and 15 minutes).

| File | When | 1 min | 5 min | 15 min |
|---|---|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 | 7.03 | 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 | 6.98 | 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 | 3.53 | 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 | 3.40 | 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 | 3.06 | 3.69 |

#### Unit tests and script check

- `cd abx && uv run pytest -q` reports 769 passed in 75.52s (`unit.txt`).
- `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 on node v24.15.0 (`node-check.txt`).
