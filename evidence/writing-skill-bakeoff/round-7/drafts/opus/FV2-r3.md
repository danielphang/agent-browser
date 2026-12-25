## P1

Clicking a native range input now presses its thumb, so the value stays (#346). Before this change, `click_node` took its press point from the input's whole box, which is a point on the track. Chrome moved the thumb to that point, and main changed the value in 23 of 25 clicks on `rangethumb.html`.

### Changes

- The press point comes from the thumb's box. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree. The click finds it with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- The press point stays inside the input's box. A custom thumb larger than its range, cropped by an `overflow:hidden` box, used to get a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with "covered by body". The point now comes from the part of the thumb's box inside the input's box. When the two boxes don't overlap, it comes from the thumb's box. The round 1 verifier found this (V346-1).
- `_parts` yields only nodes below the one it is given. It used to test the given node before that node's shadow tree, so `<input type=range id=thumb>` stood in for its own thumb. The click then pressed anywhere on the track. In real Chrome, the value moved 9 times in 10 while abx printed ok. `first_part` shares the walk, so `<input type=date role=spinbutton>` was pressed in its box. It should be pressed in its first part. The change fixes both callers. The round 1 code review found this (R346-1).
- `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and the thumb lookup.
- Docs: `DECISIONS.md`, `DESIGN-abx.md` and `TELLS.md` C3.

### Tests

- `abx/tests/test_range_click.py` uses a fake Chrome. The press lands inside the thumb's box at the low end, at the high end, on a vertical range and for a custom thumb larger than its input. A range under a named dialog is still refused with the dialog named.
- The cropped-thumb tests for click and hover failed 24 of 40 on the branch's earlier `page.py` with `NotClickable: covered by body`.
- The tests for an input whose own attributes match a part failed 21 of 21 on the unfixed `page.py`. `abx/tests/test_type.py` gains 18 lines.
- `stealth-check/t_abx.py` checks 219-221 run on `stealth-check/www/rangethumb.html`. They check that the value is unchanged with no input or change event, that the range is focused, and that one trusted mousedown lands inside the thumb box. The test reads the thumb box from the user-agent shadow tree. `probe.js` logs each mousedown's `isTrusted`.

## P2

Loop 5 has merged six PRs to main, as of 11:14 +0800 on 19 Dec. One proof is still open. The fix that stops slow-loading pages being handed off as hung (#235) has 9 focus and frontmost checks that were not exercised, because the screen was locked. Its report says it needs one `t_abx.py` run on main with the screen unlocked.

Merged (times +0800):
- 01:23: a test checks SKILL.md's act-command list against the parser (#197, PR #367)
- 02:19: the date recipe works without a field before it, and part lookup runs after the pacer's wait (#313, PR #368, lane B)
- 03:05: `--settle` waits for the page after the last key (#345, PR #369, lane A)
- 07:18: a click on a native range input presses its thumb, so the value stays (#346, PR #373)
- 09:39: `tabs` lists the agent's own tab chain with the current tab marked (#350, PR #375)
- 11:14: a page still loading from a slow site is no longer handed off as hung (#235, PR #333)

Deferred at merge into follow-up issues:
- Date recipe fix (#313): three nits and the browser proof (follow-ups #370, #371)
- `--settle` (#345): two verifier nits (follow-up #372)
- Tab chain listing (#350): five nits (follow-up #377)
- Slow-site handoff fix (#235): three nits (follow-up #378)

The lane A2 trial results (L5-P1) are not computed yet for loop 5. The trial succeeds if all of these hold:
- Wall-hours per counted attempt are at least 30% below loop 4's.
- No `SETUP ERROR: port` lines appear.
- At most 2 flake comments are posted (on #340).
- Nothing is listening on 9335 or 9350 afterwards.

If any of them fails, lane A goes back to serial.

## P3

`cmd_tabs` fails with `error: KeyError: 'C'` and exit 1 when the current tab closes between attach's target list and `cmd_tabs`'s own target list. The message tells the agent nothing.

### Cause

`cmd_tabs` indexes `pages[self.tab.target_id]` at `abx/abx/cli.py:596-597`. It does not check that the current tab is still in the second `Target.getTargets` answer. A login popup that closes itself is one such tab. The window is a few milliseconds wide, so this is rare. The failure reports no false success.

### Reproduction

A fake browser returns a second target list that lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

The script and its output are in `evidence/issues/350-tabs-list/r1-review/`.

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`. The reviewer also suggested folding it into the follow-up issue.

### Origin

Code review round 1 of the tab-chain listing work found this, rated it a correctness nit and deferred it at merge (PR #375, issue #350, finding RV350-1, `evidence/issues/350-tabs-list/r1-review/verdict.json`).

## P4

### Proof

The default lane and lane A2 ran their integration suites at the same time. None of the three integration runs logged a `SETUP ERROR` line, and afterwards nothing was listening on 9335 or 9336. The A2 run in parallel had 2 failures. The same A2 command, run alone, passed with 0 failures. The saved output does not record what the 2 failures were.

| Run | File | Result |
|---|---|---|
| Default ports, in parallel with A2 | `integration-default.txt` | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO; exit 0 |
| A2, in parallel with default | `integration-a2.txt` | 213 PASS, 2 FAIL, 6 not exercised, 676 INFO; exit 1 |
| A2, run alone | `integration-a2-rerun.txt` | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO; exit 0 |

The A2 runs used `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

`grep "SETUP ERROR"` over the three integration files returned 0 lines.

`lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exited 1, so nothing was listening. This held after the parallel runs (`ports-after.txt`) and after the A2 rerun (`ports-after-rerun.txt`).

The screen was locked (frontmost app `com.apple.loginwindow`, `screen-state.txt`). In each run, 6 focus, launch and prerender checks were not exercised.

Load averages from `sysctl -n vm.loadavg` (1, 5 and 15 min):

| File | Time | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

Other checks:
- `cd abx && uv run pytest -q`: 769 passed in 75.52s (`unit.txt`).
- `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exited 0 on node v24.15.0 (`node-check.txt`).
