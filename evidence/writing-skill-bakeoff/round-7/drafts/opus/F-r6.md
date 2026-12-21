## P1

A click on a native range input now presses the input's thumb, so the value stays where it was (#346).

### Problem

`click_node` took its press point from the input's whole box. That point lands on the track, and Chrome moved the thumb there. On `rangethumb.html`, main changed the value in 23 of 25 clicks.

### Changes in `abx/abx/page.py`

- **Press point.** The point now comes from the thumb's box. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree. The code finds it with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as it is on main.
- **Shared helper.** `_spinbuttons` becomes `_parts(node, name, value)`, and `first_part` and `thumb` both use it.
- **Cropped custom thumb.** A custom thumb larger than its range can be cropped by an `overflow:hidden` box. It used to get a point in the cropped part, which Chrome hit-tests to `<body>`, and click and hover failed with "covered by body". The point now comes from the part of the thumb's box that lies inside the input's box. With no overlap, it comes from the thumb's whole box. The round 1 verifier found this (V346-1).
- **Input attributes matching a part.** `_parts` tested the node it was given before that node's shadow tree, which broke both callers:
  - `<input type=range id=thumb>` stood in for its own thumb, so the click pressed anywhere on the track. In real Chrome the value moved 9 of 10 times while abx printed ok.
  - `<input type=date role=spinbutton>` was pressed in its own box, missing its first part.
  
  `_parts` now yields only nodes below the one it is given, which fixes both. Code review round 1 found this (R346-1).

### Tests

- `abx/tests/test_range_click.py` uses a fake Chrome. It checks that the press lands inside the thumb's box at the low end, at the high end, on a vertical range, and with a custom thumb larger than its input. It also checks that a range under a named dialog is still refused, naming the dialog.
- The cropped-thumb tests failed 24 of 40 against the branch's earlier `page.py`, with `NotClickable: covered by body`.
- The input-attribute tests, including additions to `abx/tests/test_type.py`, failed 21 of 21 against the unfixed `page.py`.
- `stealth-check/t_abx.py` checks 219-221 run on `stealth-check/www/rangethumb.html`. They check that the value is unchanged and that no input or change event fired. They also check that the range is focused and got one trusted mousedown inside the thumb box. `probe.js` now logs each mousedown's `isTrusted`.

### Docs

`DESIGN-abx.md`, `skills/browser/SKILL.md`, `TELLS.md` C3 and `DECISIONS.md`.

The verifier rounds, both code review rounds, the gatekeeper report, the gates and the rebased unit run are under `evidence/`.

## P2

As of 11:14 +0800 on Dec 19, loop 5 has merged 6 PRs to main. One item still needs a run: the slow-site fix (#235) needs one `t_abx.py` run on main with the screen unlocked. Its 9 focus and frontmost checks weren't exercised because the screen was locked.

Merged (+0800):
- 01:23: a test that checks SKILL.md's act-command list against the parser (#197, PR #367)
- 02:19: the date recipe works with no field before it, and the part lookup runs after the pacer's wait (#313, PR #368)
- 03:05: `--settle` waits for the page after the last key (#345, PR #369)
- 07:18: a click presses a range input's thumb, so the value stays (#346, PR #373)
- 09:39: tabs lists the agent's own tab chain and marks the current tab (#350, PR #375)
- 11:14: a page still loading from a slow site isn't handed off as hung (#235, PR #333)

Deferred to follow-up issues:
- #313: three nits and the browser proof, in #370 and #371
- #345: two verifier nits, in #372
- #350: five nits, in #377
- #235: three nits, in #378

The lane A2 trial's success measures aren't computed for loop 5 yet. The trial succeeds if all of these hold:
- Wall-hours per counted attempt are at least 30% below loop 4's.
- No "SETUP ERROR: port" lines appear.
- #340 gets at most 2 flake comments.
- Nothing is listening on 9335 or 9350 afterwards.

If any of these misses, lane A goes back to serial.

## P3

The tabs command crashes with a bare `KeyError` when the current tab closes mid-command. It prints `error: KeyError: 'C'` and exits 1, which tells the agent nothing.

### Cause

`cmd_tabs` indexes `pages[self.tab.target_id]` and doesn't check that the current tab is still in the second `Target.getTargets` answer (`abx/abx/cli.py:596-597`). The error appears when the tab closes between attach's target list and `cmd_tabs`'s list. A login popup that closes itself is one example.

### Impact

The window is a few milliseconds wide, so this is rare. The command reports no false success.

### Reproduction

The script uses a fake browser whose second target list lacks the current tab `C`.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

Saved output: `evidence/issues/350-tabs-list/r1-review/repro-closed-current.txt`.

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

Round 1 code review of PR #375 for #350 found this and rated it a nit (correctness). It was deferred at merge. Finding RV350-1, in `evidence/issues/350-tabs-list/r1-review/verdict.json`.

## P4

### Proof

The default lane and lane A2 ran their integration suites at the same time. Neither run logged a port setup error, and no listeners were left on ports 9335 or 9336 afterwards. The A2 run failed 2 checks during the parallel run and passed all of them when rerun alone. The saved files don't say which 2 checks failed or why.

#### Integration runs

| Run | Ports | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default, in parallel | default | 215 | 0 | 6 | 676 | 0 |
| A2, in parallel | `ABX_IT_CDP_PORT=9336` `ABX_IT_WEB_PORT=8871` | 213 | 2 | 6 | 676 | 1 |
| A2, rerun alone | same A2 command | 215 | 0 | 6 | 676 | 0 |

The A2 runs also set `ABX_IT_BASE=$TMPDIR/abx-it-a2`. Raw output is in `integration-default.txt`, `integration-a2.txt` and `integration-a2-rerun.txt`.

#### Port clash checks

- `grep "SETUP ERROR"` over the three integration files returns 0 lines.
- `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1 after the parallel runs (`ports-after.txt`) and after the rerun (`ports-after-rerun.txt`). Exit 1 means nothing was listening.

#### Timing and load

The `sysctl -n vm.loadavg` readings (1, 5 and 15 min) place both parallel runs between 07:54:12 and 08:12:12 PST on Fri Dec 18 2026, and the rerun between 08:12:28 and 08:30:25.

| File | Time | Load |
|---|---|---|
| `loadavg-before.txt` | 07:54:12 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | 08:12:12 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | 08:12:28 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | 08:30:25 | 2.58 3.06 3.69 |

#### Not exercised

The screen was locked: the frontmost app was `com.apple.loginwindow` (`screen-state.txt`). In each run, 6 focus, launch and prerender checks were not exercised.

#### Other checks

- `cd abx && uv run pytest -q`: 769 passed in 75.52s (`unit.txt`).
- `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 on node v24.15.0 (`node-check.txt`).
