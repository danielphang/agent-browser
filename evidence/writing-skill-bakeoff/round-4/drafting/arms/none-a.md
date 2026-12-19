## P1
Fixes a click on a native range input moving its value (#346).

### Problem
`click_node` took its press point from the range input's whole box, which is a point on the track. Chrome moved the thumb to that point, so on main a click changed the value in 23 of 25 clicks on `rangethumb.html`.

### Fix (`abx/abx/page.py`)
- **Press the thumb.** The press point now comes from the thumb's box: the `DIV id="thumb"` in the input's user-agent shadow tree. It is found with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as it is on main.
- **Shared helper.** `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and the thumb lookup.
- **Cropped thumbs (verifier V346-1).** A custom thumb larger than its range, cropped by an `overflow:hidden` box, could get a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with `covered by body`. The point is now drawn from the part of the thumb's box that lies inside the input's box. If there is no overlap, the thumb's box is used.
- **An input's own attributes (review R346-1).** `_parts` tested the node it was given before that node's shadow tree, which caused two bugs:
  - `<input type=range id=thumb>` stood in for its own thumb, so the click pressed anywhere on the track. In real Chrome the value moved 9 of 10 times while abx printed `ok`.
  - `<input type=date role=spinbutton>` was pressed in its own box instead of its first part.

  `_parts` now yields only nodes below the one it is given, which fixes both callers.

### Tests
- `abx/tests/test_range_click.py` uses a fake Chrome. It checks that the press lands inside the thumb's box at the low end, at the high end, on a vertical range, and with a custom thumb larger than its input. It also checks that a range under a named dialog is still refused, with the dialog named.
- Cropped-thumb tests for click and hover: 24 of 40 failed with `NotClickable: covered by body` before the fix.
- Tests for an input whose own attributes match a part, including `abx/tests/test_type.py`: 21 of 21 failed on the unfixed `page.py`.
- `stealth-check/t_abx.py` checks 219–221 on `stealth-check/www/rangethumb.html` cover three things:
  - The value is unchanged, with no `input` or `change` event.
  - The range is focused.
  - There is one trusted `mousedown` inside the thumb box.

### Docs
`DESIGN-abx.md`, `TELLS.md` (C3), `DECISIONS.md`.

## P2
As of 11:14 today (+0800), six PRs from loop 5 are merged on main:

- #197: SKILL.md act-command list checked against the parser (PR #367)
- #313: date recipe fix (PR #368, lane B)
- #345: `--settle` (PR #369, lane A)
- #346: range input click keeps its value (PR #373)
- #350: `tabs` lists the agent's own tab chain (PR #375)
- #235: a slow-loading page is no longer handed off as hung (PR #333)

The leftover nits went to follow-up issues: #370, #371, #372, #377, #378. #313's browser proof is in #370/#371.

**One open item for you:** #235 isn't fully proven. Its 9 focus and frontmost checks didn't run because the screen was locked. The report says it needs one `t_abx.py` run on main with the screen unlocked.

The lane A2 trial results (L5-P1) aren't computed for loop 5 yet. If A2 misses its targets, we go back to a serial lane A.

## P3
### Summary
`tabs` crashes with an unhelpful `KeyError` if the current tab closes while the command is running.

### Details
In `abx/abx/cli.py:596-597`, `cmd_tabs` indexes `pages[self.tab.target_id]`. It does not check that the current tab is still in the second `Target.getTargets` answer.

A tab can close between attach's target list and `cmd_tabs`'s list, for example a login popup that closes itself. When that happens, the agent gets this, which tells it nothing:

```
error: KeyError: 'C'
```

The command exits with code 1.

The window is a few milliseconds wide, so this is rare. It does not report a false success.

### Reproduction
The repro uses a fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix
When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin
Finding RV350-1 (severity: nit, lens: correctness) from code review round 1 of PR #375 (issue #350). It was deferred at merge. Evidence is in `evidence/issues/350-tabs-list/r1-review/`.

## P4
### Proof

#### Parallel runs
The default lane and lane A2 ran their integration suites at the same time:

| Run | Ports / base | Result | Exit |
|---|---|---|---|
| Default (`integration-default.txt`) | default | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |
| A2 (`integration-a2.txt`) | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2` | 213 PASS, **2 FAIL**, 6 not exercised, 676 INFO | 1 |
| A2 rerun, alone (`integration-a2-rerun.txt`) | same A2 command | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |

The A2 run failed 2 checks when run in parallel with the default lane. The same command passed all checks when run alone. The saved output does not say which checks failed or why.

#### No port clash
- `grep "SETUP ERROR"` over the three integration files returns 0 lines.
- After the parallel runs, nothing is listening on ports 9335 or 9336. The command was `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` (exit 1; see `ports-after.txt`).
- After the A2 rerun, the same check finds nothing listening (`ports-after-rerun.txt`).

#### Timing and load
Load average from `sysctl -n vm.loadavg`, at 1, 5 and 15 minutes:

| File | Time | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

#### Not exercised
The screen was locked during the runs (frontmost app: `com.apple.loginwindow`). Because of that, each run left 6 focus, launch and prerender checks not exercised (`screen-state.txt`).

#### Other checks
- `cd abx && uv run pytest -q`: 769 passed in 75.52s.
- `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js`: exit 0, on node v24.15.0.
