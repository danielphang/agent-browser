## P1

Clicking a native range input now presses its thumb, so the value stays where it was (#346). On main, `click_node` took its press point from the input's whole box, which is a point on the track, and Chrome moved the thumb there. On `rangethumb.html`, main changed the value in 23 of 25 clicks.

### Changes in `abx/abx/page.py`

- The press point comes from the thumb's box. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part. Chrome hit-tested that point to `<body>`, and click and hover failed with "covered by body". The point now comes from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box. Round 1 verification found this (V346-1).
- `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`. `_parts` now yields only nodes below the one it is given. It used to test the given node before its shadow tree, which broke both callers. With `<input type=range id=thumb>`, the input stood in for its own thumb, and the click pressed anywhere on the track: the value moved 9 of 10 times in real Chrome while abx printed ok. With `<input type=date role=spinbutton>`, the press landed in the input's box and missed its first part. Code review found this (R346-1).

### Tests

- `abx/tests/test_range_click.py` uses a fake Chrome. The press lands inside the thumb's box at the low end, at the high end, on a vertical range, and with a custom thumb larger than its input. A range under a named dialog is still refused, and the refusal names the dialog.
- New tests cover click and hover on a cropped thumb. On the branch's `page.py` before the fix, 24 of 40 failed with `NotClickable: covered by body`.
- New tests cover an input whose own attributes match a part. On the unfixed `page.py`, 21 of 21 failed.
- `stealth-check/t_abx.py` checks 219-221 run on `stealth-check/www/rangethumb.html`. They check that the value is unchanged with no input or change event, that the range has focus, and that one trusted mousedown lands inside the thumb box. The test reads the thumb box from the UA shadow tree.
- `probe.js` logs each mousedown's `isTrusted`.

### Docs

`DESIGN-abx.md`, `skills/browser/SKILL.md`, `TELLS.md` C3 and `DECISIONS.md`.

### Files outside `evidence/`

`DECISIONS.md` (+52), `DESIGN-abx.md`, `TELLS.md`, `abx/abx/page.py`, `abx/tests/test_range_click.py` (+195), `abx/tests/test_type.py` (+18).

The evidence commits hold the coder, verifier and code review reports for each round, plus the gatekeeper report, gates and a rebased unit run.

## P2

Loop 5 has merged 6 PRs on main as of 11:14 +0800 on Dec 19. One item is open: the slow-site hand-off fix still needs one unlocked `t_abx.py` run on main.

### Open item

The fix that stops treating a slow-loading page as hung (#235, PR #333) merged unproven. Its 9 focus and frontmost checks did not run because the screen was locked. Its report says the PR needs one unlocked `t_abx.py` run on main.

### Merged (times +0800)

- 01:23: test that SKILL.md's act-command list matches the parser (#197, PR #367)
- 02:19: date typing fix when no field comes before it, with part lookup after the pacer's wait (#313, PR #368, lane B)
- 03:05: `--settle` waits for the page after the last key (#345, PR #369, lane A)
- 07:18: click presses a range input's thumb, so the value stays (#346, PR #373)
- 09:39: `tabs` lists the agent's own tab chain, current tab marked (#350, PR #375)
- 11:14: slow-loading page no longer handed off as hung (#235, PR #333)

### Deferred to follow-up issues

- Date typing: three nits and the browser proof (#370, #371)
- `--settle`: two verifier nits (#372)
- Tab list: five nits (#377)
- Slow-site hand-off: three nits (#378)

### Lane A2 trial

The success measures are not computed yet for loop 5. The trial passes if wall-hours per counted attempt are at least 30% below loop 4's, no "SETUP ERROR: port" lines appear, at most 2 flake comments are posted on #340, and nothing is listening on 9335 or 9350 afterwards. If any measure fails, lane A goes back to serial.

## P3

`cmd_tabs` crashes with `error: KeyError: 'C'` and exit 1 when the current tab closes between two target lists. The message tells the agent nothing about what happened.

### Where

`abx/abx/cli.py:596-597`. `cmd_tabs` indexes `pages[self.tab.target_id]` and does not check that the current tab is still in the second `Target.getTargets` answer. If the tab closes between attach's target list and `cmd_tabs`'s list, the lookup raises `KeyError`. A login popup that closes itself can trigger this.

The window is a few milliseconds wide, so this is rare. The command reports no false success.

### Reproduction

A fake browser whose second target list lacks the current tab C reproduces it.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

Files: `evidence/issues/350-tabs-list/r1-review/repro-closed-current.py` and `repro-closed-current.txt`.

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

Code review round 1 of PR #375 for #350 found this (finding RV350-1, severity nit, correctness lens). It was deferred at merge. Details are in `evidence/issues/350-tabs-list/r1-review/verdict.json`.

## P4

### Proof

The default lane and lane A2 ran their integration suites at the same time with no port setup error. Neither run left ports 9335 or 9336 listening. The parallel A2 run had 2 failures. Run alone, the same A2 command passed with 0 failures. These files do not say which checks failed.

#### Integration runs

| Run | Ports | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default, in parallel | default | 215 | 0 | 6 | 676 | 0 |
| A2, in parallel | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2` | 213 | 2 | 6 | 676 | 1 |
| A2, run alone | same A2 command | 215 | 0 | 6 | 676 | 0 |

Files: `integration-default.txt`, `integration-a2.txt`, `integration-a2-rerun.txt`.

#### No port clash

- `grep "SETUP ERROR"` over the three integration files returns 0 lines.
- `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1 (nothing listening) after the parallel runs (`ports-after.txt`) and after the A2 rerun (`ports-after-rerun.txt`). This check covers ports 9335 and 9336 only.

#### The runs overlapped

Load average from `sysctl -n vm.loadavg` (1, 5 and 15 min):

| File | Time | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

#### Not exercised

The screen was locked: the frontmost app was `com.apple.loginwindow` (`screen-state.txt`). In each run, 6 focus, launch and prerender checks did not run.

#### Other checks

- Unit tests: `cd abx && uv run pytest -q` gives 769 passed in 75.52s (`unit.txt`).
- On node v24.15.0, `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 (`node-check.txt`).
