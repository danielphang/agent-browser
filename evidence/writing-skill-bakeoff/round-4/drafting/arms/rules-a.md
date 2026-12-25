## P1

A click on a native range input now presses the input's thumb, so the value stays (#346).

### Problem

`click_node` took its press point from the input's whole box. That point lands on the track, and Chrome moved the thumb there. On main, the value changed in 23 of 25 clicks on `rangethumb.html`.

### Changes in `abx/abx/page.py`

- **Press the thumb.** The press point now comes from the thumb's box: the `DIV id="thumb"` in the input's user-agent shadow tree. abx finds it with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main. `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and the thumb lookup.
- **Keep the point inside the input's box.** A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with "covered by body". The point now comes from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box. This fixes a round 1 verifier finding (V346-1).
- **Skip the input's own attributes.** `_parts` tested the node it was given before that node's shadow tree. So `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track. In real Chrome the value moved 9 of 10 times while abx printed ok. `first_part` shares the walk, so it pressed `<input type=date role=spinbutton>` in its box when the press belongs on its first part. `_parts` now yields only nodes below the one it is given, which fixes both callers. This fixes a round 1 code review finding (R346-1).

### Tests

- `abx/tests/test_range_click.py` uses a fake Chrome. The press lands inside the thumb's box at the low end, at the high end, on a vertical range, and for a custom thumb larger than its input. A range under a named dialog is still refused, naming the dialog.
- The cropped-thumb tests cover click and hover. On the branch's `page.py` before that fix, 24 of 40 failed with `NotClickable: covered by body`.
- The own-attribute tests were 21 of 21 red on the unfixed `page.py` (`rvf1-coder/red.txt`).
- `stealth-check/t_abx.py` checks 219-221 on `stealth-check/www/rangethumb.html`: the value is unchanged with no input or change event, the range is focused, and one trusted mousedown lands inside the thumb box. The test reads the thumb box from the UA shadow tree. `probe.js` logs each mousedown's `isTrusted`.

### Docs

`DESIGN-abx.md`, `skills/browser/SKILL.md`, `TELLS.md` C3 and `DECISIONS.md`.

### Diff outside `evidence/`

```
 DECISIONS.md                  |  52 +
 DESIGN-abx.md                 |  10 +-
 TELLS.md                      |   2 +-
 abx/abx/page.py               |  43 +-
 abx/tests/test_range_click.py | 195 +
 abx/tests/test_type.py        |  18 +
```

`evidence/` holds the coder and verifier reports for each round, two code reviews, and the gatekeeper report with gates and a rebased unit run.

## P2

Loop 5 has merged six PRs to main. One item may need you: the slow-site fix (#235) needs one `t_abx.py` run on main with the screen unlocked.

That fix is merged but unproven. Nine focus and frontmost checks did not run because the screen was locked.

**Merged so far** (times +0800, notes as of 2026-12-19 11:14):
- 01:23 A test checks SKILL.md's act-command list against the parser (#197, PR #367).
- 02:19 The date recipe works without a field before it, and part lookup runs after the pacer's wait (#313, PR #368).
- 03:05 `type --settle` waits for the page after the last key (#345, PR #369).
- 07:18 A click on a native range input presses its thumb, so the value stays (#346, PR #373).
- 09:39 `tabs` lists the agent's own tab chain and marks the current tab (#350, PR #375).
- 11:14 A page still loading from a slow site is not handed off as hung (#235, PR #333).

**Deferred to follow-up issues:**
- Date recipe: three nits and the browser proof (#370, #371).
- `--settle`: two verifier nits (#372).
- Tab list: five nits (#377).
- Slow-site fix: three nits (#378).

**Lane A2 trial:** the success measures are not computed yet for loop 5. The trial passes with all four of these:
- Wall-hours per counted attempt at least 30% below loop 4's.
- Zero "SETUP ERROR: port" lines.
- At most 2 flake comments on #340.
- Nothing listening on 9335 or 9350 afterwards.

If any one fails, lane A goes back to serial.

## P3

`abx tabs` fails with a bare `KeyError` when the current tab closes during the command.

### What happens

`cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer (`abx/abx/cli.py:596-597`). If the tab closes between attach's target list and `cmd_tabs`'s list, the agent gets `error: KeyError: 'C'` and exit 1. A login popup that closes itself can do this. The message tells the agent nothing.

### Impact

The window is a few milliseconds wide, so this is rare. It reports no false success.

### Reproduce

A fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

Code review round 1 of PR #375 for the tab-list issue (#350) found this and rated it a nit (RV350-1, correctness lens). It was deferred at merge. Evidence: `evidence/issues/350-tabs-list/r1-review/verdict.json` and `repro-closed-current.txt`.

## P4

### Proof

The default lane and lane A2 ran their integration suites at the same time with no port clash. No run logged a `SETUP ERROR` line, and nothing was left listening on 9335 or 9336 afterwards. The parallel A2 run had 2 failures. The same A2 command, run alone, passed.

#### Integration runs

A2 used `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

| Run | File | Summary | Exit |
|---|---|---|---|
| Default ports, parallel with A2 | `integration-default.txt` | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |
| A2, parallel with default | `integration-a2.txt` | 213 PASS, 2 FAIL, 6 not exercised, 676 INFO | 1 |
| A2, run alone | `integration-a2-rerun.txt` | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |

The summary lines do not name the 2 failed checks in the parallel A2 run.

#### Port checks

- `grep "SETUP ERROR"` over the three integration files: 0 lines.
- `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` after the parallel runs (`ports-after.txt`): exit 1, nothing listening.
- The same check after the A2 rerun (`ports-after-rerun.txt`): exit 1, nothing listening.

#### Load average

From `sysctl -n vm.loadavg` (1, 5 and 15 min):

| File | When | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

#### Not exercised

The screen was locked (frontmost `com.apple.loginwindow`, `screen-state.txt`). Each run left 6 focus, launch and prerender checks not exercised.

#### Other checks

- Unit tests: `cd abx && uv run pytest -q` gave 769 passed in 75.52s (`unit.txt`).
- Script syntax: on node v24.15.0, `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exited 0 (`node-check.txt`).
