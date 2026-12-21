## P1

Clicking a native range input now presses its thumb, so the value stays put (#346). On main, abx took the press point from the input's whole box. That point fell on the track, and Chrome moved the thumb there. The value changed in 23 of 25 clicks on rangethumb.html.

### Changes in `abx/abx/page.py`

- **Press point from the thumb.** `click_node` takes its press point from the thumb's box. The thumb is the DIV `id="thumb"` in the input's user-agent shadow tree. abx finds it with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so abx names a cover as it does on main.
- **Press point inside the input's box.** A custom thumb can be larger than its range and cropped by an `overflow:hidden` box. Such a thumb got a point in the cropped part, and Chrome hit-tested that point to `<body>`. Click and hover then failed with "covered by body". The point now comes from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box. The round 1 verifier found this (V346-1).
- **Part lookup skips the input itself.** `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and the thumb lookup. `_parts` used to test the node it was given before that node's shadow tree, which broke two cases:
  - `<input type=range id=thumb>` stood in for its own thumb, so the click pressed anywhere on the track. In real Chrome the value moved 9 of 10 times while abx printed ok.
  - `<input type=date role=spinbutton>` was pressed in its own box. The press belongs in its first part.

  `_parts` now yields only nodes below the one it is given, which fixes both callers. Code review found this (R346-1).

### Tests

- `abx/tests/test_range_click.py` (new, fake Chrome) checks that the press lands inside the thumb's box at the low end, at the high end, on a vertical range, and with a custom thumb larger than its input. It also checks that a range under a named dialog is still refused and that the dialog is named.
- Tests for the cropped thumb, which cover both click and hover, failed 24 of 40 before their fix with `NotClickable: covered by body`.
- Tests for an input whose own attributes match a part failed 21 of 21 on the unfixed `page.py` (`rvf1-coder/red.txt`).
- `abx/tests/test_type.py` gains 18 lines.
- `stealth-check/t_abx.py` checks 219-221 run on `stealth-check/www/rangethumb.html`. They check three things: the value is unchanged and no input or change event fired, the range has focus, and exactly one trusted mousedown landed inside the thumb box. The test reads the thumb box from the UA shadow tree. `probe.js` logs each mousedown's `isTrusted`.

### Docs

`DESIGN-abx.md`, `TELLS.md` (C3) and `DECISIONS.md`.

The commit messages also name `skills/browser/SKILL.md`, `stealth-check/t_abx.py`, `stealth-check/www/rangethumb.html` and `probe.js`. The diff summary of files outside `evidence/` does not list them.

### Evidence

`evidence/` holds the coder and verifier records for round 1, fix wave 1 and review fix wave 1. It also holds both code review rounds, the gatekeeper report, the gates and a rebased unit run.

## P2

As of Dec 19, 11:14 (+0800), loop 5 has merged six PRs to main:

- A test that checks SKILL.md's act-command list against the parser (#197, PR #367)
- A date-typing fix for a date with no field before it, which also looks up parts after the pacer's wait (#313, PR #368, lane B)
- `--settle`, which waits for the page after the last key (#345, PR #369, lane A)
- A click fix that presses a native range input's thumb, so the value stays (#346, PR #373)
- A tabs listing of the agent's own tab chain, with the current tab marked (#350, PR #375)
- A fix so a page still loading from a slow site is no longer handed off as hung (#235, PR #333)

Nits deferred at merge now sit in follow-up issues:
- #313: three nits and the browser proof (#370, #371)
- #345: two verifier nits (#372)
- #350: five nits (#377)
- #235: three nits (#378)

**What I need from you:** the slow-site fix (#235) is unproven. Its 9 focus and frontmost checks did not run because the screen was locked. The report says it needs one `t_abx.py` run on main with the screen unlocked. Can you unlock the screen for that run?

The lane A2 trial results (L5-P1) are not computed yet for loop 5. The trial succeeds only if all of these hold:
- Wall-hours per counted attempt at least 30% below loop 4's
- Zero `SETUP ERROR: port` lines
- At most 2 flake comments on #340
- Nothing listening on 9335 or 9350 afterwards

If any measure misses, lane A goes back to serial.

## P3

The tabs command fails with an unhelpful `error: KeyError: 'C'` and exit 1 when the current tab closes between attach and the command's own target list.

### What happens

`cmd_tabs` (`abx/abx/cli.py:596-597`) indexes `pages[self.tab.target_id]`. It does not check that the current tab is still in the second `Target.getTargets` answer. If the tab closes between attach's target list and `cmd_tabs`'s list, the agent gets:

```
error: KeyError: 'C'
```

The exit code is 1, and the message tells the agent nothing. A login popup that closes itself is one way to hit this. The window is a few milliseconds wide, so this is rare. It reports no false success.

### Reproduce

The repro script uses a fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

Code review round 1 of PR #375 (issue #350) found this. It was rated a nit under the correctness lens and deferred at merge. The finding is RV350-1 in `evidence/issues/350-tabs-list/r1-review/verdict.json`, and the repro output is in `repro-closed-current.txt` next to it.

## P4

### Proof

The default-port and A2 integration runs ran at the same time, and none of the three integration logs has a `SETUP ERROR` line. The A2 run in parallel had 2 failures. Run alone, the same A2 command passed. The saved output does not say what the 2 failures were.

#### Integration runs

| Run | Ports | SUMMARY | Exit |
|---|---|---|---|
| Default (`integration-default.txt`), in parallel with A2 | default | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |
| A2 (`integration-a2.txt`), in parallel with default | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2` | 213 PASS, 2 FAIL, 6 not exercised, 676 INFO | 1 |
| A2 rerun (`integration-a2-rerun.txt`), alone | same A2 command | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |

- `grep "SETUP ERROR"` over the three integration files returns 0 lines.
- After the parallel runs, `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1, so nothing was listening (`ports-after.txt`).
- After the rerun, the same command exits 1, so nothing was listening (`ports-after-rerun.txt`).

#### Load average

These readings come from `sysctl -n vm.loadavg` (1, 5 and 15 minutes):

| File | Time | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

#### Not exercised

The screen was locked, with `com.apple.loginwindow` frontmost (`screen-state.txt`). In each run, 6 focus, launch and prerender checks were not exercised.

#### Other checks

- `cd abx && uv run pytest -q`: 769 passed in 75.52s (`unit.txt`).
- `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 on node v24.15.0 (`node-check.txt`).
