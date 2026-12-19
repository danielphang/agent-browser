## P1

Fixes #346. A click on a native range input now presses the input's thumb, so the value stays put. Before this branch, `click_node` took its press point from the input's whole box, which is a point on the track, and Chrome moved the thumb there. On main, the value changed in 23 of 25 clicks on `rangethumb.html`.

### Changes in `abx/abx/page.py`

- **Press the thumb.** The press point now comes from the thumb's box: the `DIV id="thumb"` in the input's user-agent shadow tree. `DOM.describeNode` (allowlisted) finds it, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so the error names a cover the same way it does on main. `_spinbuttons` becomes `_parts(node, name, value)`, and `first_part` and the thumb lookup share it.
- **Keep the point inside the input.** A custom thumb larger than its range and cropped by an `overflow:hidden` box got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with "covered by body" (verifier finding V346-1). The point now comes from the part of the thumb's box that lies inside the input's box. With no overlap, it comes from the whole thumb box.
- **Search only below the input.** `_parts` tested the node it was given before that node's shadow tree, so `<input type=range id=thumb>` stood in for its own thumb. The click then pressed anywhere on the track: in real Chrome the value moved 9 of 10 times while abx printed ok. Because `first_part` shares the walk, it pressed `<input type=date role=spinbutton>` in its box and missed its first part (review finding R346-1). `_parts` now yields only nodes below the one it is given, which fixes both callers.

### Tests

- `abx/tests/test_range_click.py` uses a fake Chrome. The press lands inside the thumb's box at the low end, at the high end, on a vertical range, and on a custom thumb larger than its input. A range under a named dialog is still refused, and the error names the dialog.
- The cropped-thumb tests fail on the branch's earlier `page.py`: 24 of 40 fail with `NotClickable: covered by body`.
- The own-attribute tests fail 21 of 21 on the unfixed `page.py` (`rvf1-coder/red.txt`). `abx/tests/test_type.py` gains 18 lines.
- `stealth-check/t_abx.py` checks 219-221 run on `stealth-check/www/rangethumb.html`. They check that the value stays unchanged with no input or change event, that the range has focus, and that exactly one trusted mousedown lands inside the thumb box. The test reads the thumb box from the UA shadow tree. `probe.js` logs each mousedown's `isTrusted`.

### Docs

`DESIGN-abx.md`, `skills/browser/SKILL.md`, `TELLS.md` C3 and `DECISIONS.md`.

The `evidence/` commits hold the coder and verifier reports for each round, both code reviews, and the gatekeeper report with gates and a rebased unit run.

## P2

Yes, one thing needs you. The #235 fix (PR #333) merged, but 9 of its focus and frontmost checks didn't run because the screen was locked. Its report says it needs one `t_abx.py` run on main with the screen unlocked.

As of 11:14 (+0800) on 2026-12-19, loop 5 has merged six changes to main:

- 01:23: a test that checks SKILL.md's act-command list against the parser (#197, PR #367)
- 02:19: the date recipe works with no field before it, and the part lookup runs after the pacer's wait (#313, PR #368, lane B)
- 03:05: `--settle` waits for the page after the last key (#345, PR #369, lane A)
- 07:18: a click presses a native range input's thumb, so the value stays (#346, PR #373)
- 09:39: `tabs` lists the agent's own tab chain and marks the current tab (#350, PR #375)
- 11:14: a page still loading from a slow site no longer gets handed off as hung (#235, PR #333)

Some review notes went to follow-up issues at merge:

- #313: three nits and the browser proof, in #370 and #371
- #345: two verifier nits, in #372
- #350: five nits, in #377
- #235: three nits, in #378

The lane A2 trial results (L5-P1) aren't computed yet for loop 5. To pass, the trial needs all of these:

- wall-hours per counted attempt at least 30% below loop 4's
- zero `SETUP ERROR: port` lines
- at most 2 flake comments on #340
- nothing listening on 9335 or 9350 afterwards

If any measure misses, lane A goes back to serial.

## P3

`abx tabs` fails with an unhelpful `KeyError` when the current tab closes while the command runs. The output gives the agent no hint of what happened.

### Where

`cmd_tabs` in `abx/abx/cli.py:596-597` indexes `pages[self.tab.target_id]`. It doesn't check that the current tab still appears in the second `Target.getTargets` answer.

### When it happens

`attach` reads one target list, and `cmd_tabs` reads a second. If the current tab closes between the two reads, the command prints `error: KeyError: 'C'` and exits 1. A login popup that closes itself can cause this. The window is a few milliseconds wide, so this is rare. The command never reports a false success.

### Reproduce

The repro uses a fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Background

The code review of PR #375 (issue #350, round 1) found this as a correctness nit (finding RV350-1) and reproduced it. The fix was deferred at merge. The review suggested either this separate fix or folding it into the follow-up issue. Evidence: `evidence/issues/350-tabs-list/r1-review/verdict.json` and `repro-closed-current.txt`.

## P4

### Proof

The default lane and lane A2 ran their integration suites at the same time on one machine, and no run logged a port setup error. `grep "SETUP ERROR"` over the three integration output files returns 0 lines.

| Run | Ports and base | SUMMARY | Exit |
|---|---|---|---|
| Default, in parallel with A2 (`integration-default.txt`) | default | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |
| A2, in parallel with default (`integration-a2.txt`) | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2` | 213 PASS, 2 FAIL, 6 not exercised, 676 INFO | 1 |
| A2, same command run alone (`integration-a2-rerun.txt`) | same as above | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |

The parallel A2 run had 2 failures. The saved output doesn't say which checks failed or why. The same A2 command, run alone, passed.

No browser stayed listening after either round. `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1 (nothing listening) after the parallel runs (`ports-after.txt`) and after the rerun (`ports-after-rerun.txt`).

Load average from `sysctl -n vm.loadavg` (1, 5 and 15 minutes):

| File | Time | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

The screen was locked during the runs: the frontmost app was `com.apple.loginwindow` (`screen-state.txt`). Each run left 6 focus, launch and prerender checks not exercised.

The unit suite passes: `cd abx && uv run pytest -q` reports 769 passed in 75.52s (`unit.txt`). On node v24.15.0, `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 (`node-check.txt`).
