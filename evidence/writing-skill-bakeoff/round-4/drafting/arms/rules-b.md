## P1

A click on a native range input now presses the input's thumb, so the value stays put (#346).

### Problem

`click_node` took its press point from the input's whole box, which is a point on the track. Chrome moved the thumb to that point. On main, the value changed in 23 of 25 clicks on `rangethumb.html`.

### Change

- **Press point.** The point now comes from the thumb's box. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree. `page.py` finds it with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts.
- **Guards.** Every guard and hit test still judges the input, so a cover is named as on main.
- **Cropped thumb.** A custom thumb larger than its range, cropped by an `overflow:hidden` box, used to get a point in the cropped part. Chrome hit-tested that point to `<body>`, and click and hover failed with "covered by body". The point is now drawn from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box. The verifier found this in round 1 (V346-1).
- **Own attributes.** `_parts` tested the node it was given before that node's shadow tree. So `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track. In real Chrome the value moved in 9 of 10 clicks while abx printed ok. `first_part` shares the walk, so `<input type=date role=spinbutton>` was pressed in its own box when it should have been pressed in its first part. `_parts` now yields only nodes below the one it is given, which fixes both callers. Code review found this in round 1 (R346-1).
- **Refactor.** `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and the thumb lookup.

### Tests

- `abx/tests/test_range_click.py` uses a fake Chrome. It checks that the press lands inside the thumb's box at the low end, at the high end, on a vertical range, and with a custom thumb larger than its input. It also checks that a range under a named dialog is still refused, with the dialog named.
- The cropped-thumb tests failed on the branch before their fix: 24 of 40 with `NotClickable: covered by body`.
- The own-attribute tests failed on the unfixed `page.py`: 21 of 21 (`rvf1-coder/red.txt`).
- `abx/tests/test_type.py` gains 18 lines.
- `stealth-check/t_abx.py` checks 219–221 run on `stealth-check/www/rangethumb.html`. They check that the value is unchanged with no input or change event, that the range has focus, and that exactly one trusted mousedown lands inside the thumb box. The test reads the thumb box from the UA shadow tree. `probe.js` logs each mousedown's `isTrusted`.

### Docs

`DESIGN-abx.md`, `TELLS.md` (C3) and `DECISIONS.md` are updated. The commit message also names `skills/browser/SKILL.md`.

### Check before merging

The diff summary outside `evidence/` lists six files. It shows no change to `skills/browser/SKILL.md` or to anything under `stealth-check/`, although the commit messages name them.

| File | Lines |
|---|---|
| `DECISIONS.md` | 52 + |
| `DESIGN-abx.md` | 10 +- |
| `TELLS.md` | 2 +- |
| `abx/abx/page.py` | 43 +- |
| `abx/tests/test_range_click.py` | 195 + |
| `abx/tests/test_type.py` | 18 + |

`evidence/` holds the coder, verifier and code-review records for each round, plus the gatekeeper report, the gates and the rebased unit run.

## P2

Loop 5 has six merges on main as of 11:14 (+0800) on 2026-12-19. One item needs an unlocked screen.

**Needs an unlocked screen:** the fix that stops a slow-loading page from being handed off as hung (#235, PR #333). Its 9 focus and frontmost checks didn't run because the screen was locked. The report says it needs one `t_abx.py` run on main with the screen unlocked.

**Merged (time +0800):**
- 01:23: a test that checks SKILL.md's act-command list against the parser (#197, PR #367)
- 02:19: a fix for the date recipe when no field comes before it (#313, PR #368, lane B)
- 03:05: `--settle`, which waits for the page after the last key (#345, PR #369, lane A)
- 07:18: a click on a range input now presses its thumb, so the value stays (#346, PR #373)
- 09:39: tab listing shows the agent's own tab chain and marks the current tab (#350, PR #375)
- 11:14: the slow-site fix above (#235, PR #333)

**Deferred to follow-up issues:**
- Date recipe: three nits and the browser proof (#370, #371)
- `--settle`: two verifier nits (#372)
- Tab listing: five nits (#377)
- Slow-site fix: three nits (#378)

**Lane A2 trial (L5-P1):** I haven't computed the loop 5 numbers yet. The trial passes if all of these hold:
- wall-hours per counted attempt are at least 30% below loop 4's
- zero "SETUP ERROR: port" lines
- at most 2 flake comments on #340
- nothing is listening on 9335 or 9350 afterwards

If any of these fails, lane A goes back to serial.

## P3

`cmd_tabs` exits with a bare `KeyError` when the current tab closes while the tab list is being read. The message tells the agent nothing.

### Where

`abx/abx/cli.py:596-597`

### What happens

`cmd_tabs` indexes `pages[self.tab.target_id]`. It does not check that the current tab is still in the second `Target.getTargets` answer. A tab can close between attach's target list and the list in `cmd_tabs`, for example a login popup that closes itself. When that happens, the agent gets this output with exit 1:

```
error: KeyError: 'C'
```

The window is a few milliseconds wide, so this is rare. It reports no false success.

### Reproduce

The repro uses a fake browser whose second target list lacks the current tab C.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

Script: `evidence/issues/350-tabs-list/r1-review/repro-closed-current.py`

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

Code review found this in round 1 of the tab-listing PR (finding RV350-1, PR #375, issue #350). It was rated a correctness nit and deferred at merge. Verdict: `evidence/issues/350-tabs-list/r1-review/verdict.json`.

## P4

### Proof

The default lane and lane A2 ran at the same time and logged no port setup error. The A2 run had 2 failures while the two lanes ran together. Run alone, A2 passed all 215 checks.

#### Integration runs

| Run | Ports | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default, in parallel with A2 | default | 215 | 0 | 6 | 676 | 0 |
| A2, in parallel with default | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2` | 213 | 2 | 6 | 676 | 1 |
| A2 rerun, alone | same A2 command | 215 | 0 | 6 | 676 | 0 |

The A2 summary line does not say which two checks failed. See `integration-a2.txt`.

#### Port clash

- `grep "SETUP ERROR"` over the three integration files returns 0 lines.
- After the parallel runs, `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1, so nothing is listening (`ports-after.txt`).
- After the A2 rerun, the same command exits 1 (`ports-after-rerun.txt`).

These `lsof` checks cover the two CDP ports 9335 and 9336. They do not cover the web ports.

#### Overlap

`sysctl -n vm.loadavg` readings (1, 5 and 15 min) bracket the runs:

| File | Time (PST, Fri Dec 18 2026) | Load |
|---|---|---|
| `loadavg-before.txt` | 07:54:12 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | 08:12:12 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | 08:12:28 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | 08:30:25 | 2.58 3.06 3.69 |

#### Not exercised

The screen was locked: `com.apple.loginwindow` was frontmost (`screen-state.txt`). In each run, 6 focus, launch and prerender checks were not exercised.

#### Other checks

- Unit tests: `cd abx && uv run pytest -q` gives 769 passed in 75.52s (`unit.txt`).
- Script syntax: with node v24.15.0, `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 (`node-check.txt`).
