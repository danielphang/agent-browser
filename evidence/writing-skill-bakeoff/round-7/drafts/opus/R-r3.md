## P1

Clicking a native range input now presses its thumb, so the value stays put (#346).

On main, `click_node` took its press point from the input's whole box. That point sits on the track, and Chrome moved the thumb there. Main changed the value in 23 of 25 clicks on `rangethumb.html`.

### Changes

- **Press point from the thumb.** The point now comes from the thumb's box, the `DIV id="thumb"` in the input's user-agent shadow tree. The allowlisted `DOM.describeNode` finds it, as `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- **Cropped thumbs.** A custom thumb can be larger than its range and cropped by an `overflow:hidden` box. The point could then land in the cropped part, which Chrome hit-tests to `<body>`, and click and hover failed with "covered by body". The point now comes from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box. The round 1 verifier found this (V346-1).
- **Shared part walk.** `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and the thumb lookup. `_parts` now yields only nodes below the node it is given. It used to test the given node first, so an input's own attributes could match a part. Code review round 1 found this (R346-1):
  - `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track. In real Chrome the value moved 9 of 10 times while abx printed ok.
  - `<input type=date role=spinbutton>` was pressed in its own box, where its first part should have been pressed.
- **Docs.** `DESIGN-abx.md`, `TELLS.md` C3 and `DECISIONS.md`. The fix commit's message also lists `skills/browser/SKILL.md`, which the diff summary does not show.

### Tests

- `abx/tests/test_range_click.py` uses a fake Chrome to check that the press lands inside the thumb's box. It covers the low end, the high end, a vertical range, and a custom thumb larger than its input. A range under a named dialog is still refused, and the refusal names the dialog.
- The cropped-thumb tests failed 24 of 40 on the branch's `page.py` before the fix, with `NotClickable: covered by body`.
- The own-attribute tests failed 21 of 21 on the unfixed `page.py` (`rvf1-coder/red.txt`). `abx/tests/test_type.py` also gains 18 lines.
- `stealth-check/t_abx.py` checks 219-221 run on `stealth-check/www/rangethumb.html`. They check that the value is unchanged with no input or change event, that the range has focus, and that one trusted mousedown lands inside the thumb box. The test reads the thumb box from the UA shadow tree.
- `probe.js` logs each mousedown's `isTrusted`.

The `stealth-check/` files and `probe.js` do not appear in the diff summary.

## P2

Loop 5 has merged six PRs. One item is still open: the fix for slow sites being handed off as hung (#235) is merged but unproven.

**Open item:** 9 focus and frontmost checks for #235 weren't exercised because the screen was locked. The report says the PR needs one unlocked `t_abx.py` run on main.

**Not computed yet:** the lane A2 trial measures (L5-P1). If they miss, lane A goes back to serial.

**Merged on main** (2026-12-19, +0800):
- 01:23: a test that checks SKILL.md's act-command list against the parser (#197, PR #367)
- 02:19: date typing fix with no field before it (#313, PR #368)
- 03:05: `--settle` waits for the page after the last key (#345, PR #369)
- 07:18: click presses a range input's thumb, so the value stays (#346, PR #373)
- 09:39: tabs lists the agent's own tab chain (#350, PR #375)
- 11:14: slow-loading pages aren't handed off as hung (#235, PR #333)

**Deferred to follow-up issues:**
- #313: three nits and the browser proof, in #370 and #371
- #345: two verifier nits, in #372
- #350: five nits, in #377
- #235: three nits, in #378

## P3

`cmd_tabs` fails with an unhelpful `error: KeyError: 'C'` (exit 1) when the current tab closes while the command runs.

### What happens

`cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer (`abx/abx/cli.py:596-597`). A tab can close between attach's target list and `cmd_tabs`'s target list, for example a login popup that closes itself. The agent then gets `error: KeyError: 'C'` and exit 1, which tells it nothing.

The window is a few milliseconds wide, so this is rare. The command reports no false success.

### Reproduction

The repro uses a fake browser whose second target list lacks the current tab C:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

Code review round 1 of PR #375 for #350 found this (RV350-1: severity nit, correctness). It was deferred at merge.

## P4

### Proof

The default lane and lane A2 ran integration at the same time with no port clash. None of the three integration files has a `SETUP ERROR` line. Nothing listened on 9335 or 9336 after the runs.

In the parallel run, A2 had 2 failures. Run alone, the same A2 command passed. The saved output does not record what the 2 failures were.

| Run | Ports | Result | Exit |
|---|---|---|---|
| Default, in parallel with A2 (`integration-default.txt`) | default | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |
| A2, in parallel (`integration-a2.txt`) | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2` | 213 PASS, 2 FAIL, 6 not exercised, 676 INFO | 1 |
| A2 alone (`integration-a2-rerun.txt`) | same as above | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |

### Ports after the runs

`lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exited 1, so nothing was listening. It gave the same result after the parallel runs (`ports-after.txt`) and after the rerun (`ports-after-rerun.txt`). These checks cover 9335 and 9336 only.

### Load

`sysctl -n vm.loadavg` gives 1, 5 and 15 minute load averages:

| File | Time (PST) | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 2026 07:54:12 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 2026 08:12:12 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 2026 08:12:28 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 2026 08:30:25 | 2.58 3.06 3.69 |

### Checks not exercised

The screen was locked, with `com.apple.loginwindow` frontmost (`screen-state.txt`). In each run, 6 focus, launch and prerender checks were not exercised.

### Other checks

- Unit tests passed: `cd abx && uv run pytest -q` reported 769 passed in 75.52s.
- On node v24.15.0, `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exited 0.
