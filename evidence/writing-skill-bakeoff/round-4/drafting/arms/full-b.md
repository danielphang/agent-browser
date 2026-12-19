## P1

Fixes #346. A click on a native range input now presses the input's thumb, so the value stays where it was.

### What changed

- `click_node` took its press point from the input's whole box, which is a point on the track, and Chrome moved the thumb there. On main, the value changed in 23 of 25 clicks on `rangethumb.html`.
- The press point now comes from the thumb's box: the `DIV id="thumb"` in the input's user-agent shadow tree. The allowlisted `DOM.describeNode` finds it, the same way `first_part` finds date parts.
- Every guard and hit test still judges the input, so a cover is named as on main.
- `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`.

### Fixes from verification and review

- **Cropped thumb** (verifier finding V346-1). A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with "covered by body". The point now comes from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box.
- **Input's own attributes** (review finding R346-1). `_parts` tested the node it was given before that node's shadow tree. As a result, `<input type=range id=thumb>` stood in for its own thumb and the click pressed anywhere on the track. In real Chrome the value moved 9 of 10 times while abx printed ok. `first_part` shares the walk, so `<input type=date role=spinbutton>` was pressed in its box instead of its first part. `_parts` now yields only nodes below the one it is given, which fixes both callers.

### Tests

- `abx/tests/test_range_click.py` uses a fake Chrome. The press lands inside the thumb's box at the low end, at the high end, on a vertical range, and with a custom thumb larger than its input. A range under a named dialog is still refused, and the error names the dialog.
- The cropped-thumb tests were red on the branch's `page.py` before their fix: 24 of 40 failed with `NotClickable: covered by body`.
- The own-attribute tests were red on the unfixed `page.py`: 21 of 21 failed (`rvf1-coder/red.txt`).
- `stealth-check/t_abx.py` checks 219-221 run on `stealth-check/www/rangethumb.html`. They check that the value is unchanged with no input or change event, that the range has focus, and that one trusted mousedown lands inside the thumb box. The test reads the thumb box from the UA shadow tree. `probe.js` logs each mousedown's `isTrusted`.

### Files

Code and tests: `abx/abx/page.py`, `abx/tests/test_range_click.py`, `abx/tests/test_type.py`. Docs: `DESIGN-abx.md`, `TELLS.md` (C3), `DECISIONS.md`.

The commit messages also name `skills/browser/SKILL.md`, `stealth-check/t_abx.py`, `stealth-check/www/rangethumb.html` and `probe.js`, but the diff summary outside `evidence/` doesn't list them.

`evidence/` holds the coder, verifier and code review reports for each round, plus the gatekeeper report, gates and rebased unit run.

## P2

Loop 5 has merged six PRs as of 11:14 (+0800) on 2026-12-19. One item may need you: the slow-site hang fix (#235) still needs one unlocked `t_abx.py` run on main.

**Merged on main (+0800):**

- 01:23: test that checks SKILL.md's act-command list against the parser (#197, PR #367)
- 02:19: date recipe fix for type (#313, PR #368, lane B)
- 03:05: `--settle` for type, which waits for the page after the last key (#345, PR #369, lane A)
- 07:18: click presses a range input's thumb, so the value stays (#346, PR #373)
- 09:39: tabs lists the agent's own tab chain, with the current tab marked (#350, PR #375)
- 11:14: a page still loading from a slow site is no longer handed off as hung (#235, PR #333)

**Not yet proven:** for #235, 9 focus and frontmost checks weren't exercised because the screen was locked. The report says the PR needs one unlocked `t_abx.py` run on main.

**Deferred to follow-up issues:**

- #313: three nits and the browser proof, in #370 and #371
- #345: two verifier nits, in #372
- #350: five nits, in #377
- #235: three nits, in #378

**Lane A2 trial (L5-P1):** the success measures aren't computed yet for loop 5. To pass, the trial needs:

- wall-hours per counted attempt at least 30% below loop 4's
- zero "SETUP ERROR: port" lines
- at most 2 flake comments on #340
- nothing listening on 9335 or 9350 afterwards

If it misses, lane A goes back to serial.

## P3

`abx tabs` fails with a bare `error: KeyError: 'C'` (exit 1) if the current tab closes while the command runs. Make it fail with a plain message.

### Where

`abx/abx/cli.py:596-597`, in `cmd_tabs`.

### What happens

`cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer. If the tab closes between attach's target list and `cmd_tabs`'s target list, the agent gets `error: KeyError: 'C'` and exit 1, which tells it nothing. A login popup that closes itself can do this.

The window is a few milliseconds wide, so this is rare. The command reports no false success.

### Reproduction

The script uses a fake browser whose second target list lacks the current tab C:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

Code review round 1 of PR #375 (issue #350) found this as finding RV350-1: severity nit, correctness lens. The fix was deferred at merge. Evidence: `evidence/issues/350-tabs-list/r1-review/verdict.json` and `repro-closed-current.txt`.

## P4

### Proof

The default lane and lane A2 ran in parallel with no port setup error, and no listener stayed on port 9335 or 9336 afterwards. The parallel A2 run had 2 failures. Run alone, A2 passed in full. The saved output doesn't say which checks failed.

**Integration runs**

| Run | Ports and base | Result |
|---|---|---|
| Default (`integration-default.txt`) | default, in parallel with A2 | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO; exit 0 |
| A2 (`integration-a2.txt`) | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`, in parallel | 213 PASS, 2 FAIL, 6 not exercised, 676 INFO; exit 1 |
| A2 rerun (`integration-a2-rerun.txt`) | same A2 command, run alone | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO; exit 0 |

**Port checks**

- `grep "SETUP ERROR"` over the three integration files finds 0 lines.
- `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1 (nothing listening) after the parallel runs (`ports-after.txt`) and after the rerun (`ports-after-rerun.txt`). This check covers TCP ports 9335 and 9336 only. It doesn't cover web port 8871.

**Load average** (`sysctl -n vm.loadavg`, 1, 5 and 15 minutes)

| File | Time | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

**Not exercised:** the screen was locked (frontmost app `com.apple.loginwindow`, `screen-state.txt`). Each run left 6 focus, launch and prerender checks not exercised.

**Other checks**

- Unit tests: `cd abx && uv run pytest -q` reports 769 passed in 75.52s (`unit.txt`).
- Script syntax: on Node `v24.15.0`, `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 (`node-check.txt`).
