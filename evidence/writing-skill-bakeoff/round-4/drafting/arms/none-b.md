## P1

Fixes #346: a click on a native range input moved its value. `click_node` took its press point from the input's whole box, which is a point on the track, and Chrome moved the thumb there. On `rangethumb.html`, main changed the value in 23 of 25 clicks.

### Change (`abx/abx/page.py`)

- **Press the thumb.** The press point now comes from the thumb's box: the `DIV id="thumb"` in the input's user-agent shadow tree. It is found with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main. `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and the thumb lookup.
- **Keep the point inside the input.** A custom thumb that is larger than its range and cropped by an `overflow:hidden` box could get a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with `covered by body`. The point is now drawn from the part of the thumb's box that lies inside the input's box. If the two boxes don't overlap, it falls back to the thumb's box.
- **Never treat the input as its own part.** `_parts` tested the node it was given before that node's shadow tree:
  - `<input type=range id=thumb>` stood in for its own thumb. In real Chrome the value moved in 9 of 10 clicks, and abx printed ok.
  - `<input type=date role=spinbutton>` was pressed in its box instead of its first part.

  `_parts` now yields only nodes below the one it is given, which fixes both callers.

### Tests

- `abx/tests/test_range_click.py` (fake Chrome) checks that the press lands inside the thumb's box. Cases: low end, high end, vertical, a custom thumb larger than its input, and a cropped thumb under click and hover. A range under a named dialog is still refused, and the dialog is named. It also covers an input whose own attributes match a part.
- `abx/tests/test_type.py`: +18 lines.
- `stealth-check/t_abx.py` checks 219–221 on `stealth-check/www/rangethumb.html` check four things: the value is unchanged, no input/change event fires, the range is focused, and there is one trusted mousedown inside the thumb box. The thumb box is read test-side from the UA shadow tree. `probe.js` logs each mousedown's `isTrusted`.
- Red before each fix:
  - Cropped-thumb tests: 24 of 40 failed with `NotClickable: covered by body`.
  - Own-attribute tests: 21 of 21 failed (`rvf1-coder/red.txt`).

### Docs

`DECISIONS.md`, `DESIGN-abx.md`, `TELLS.md` (C3).

`evidence/` holds the coder, verifier and code-review rounds and the gatekeeper report, with gates and a rebased unit run.

## P2

Loop 5 status as of 2026-12-19 11:14 +0800: six PRs merged on main.

- #197: SKILL.md act-command list checked against the parser (PR #367)
- #313: date recipe fix (PR #368)
- #345: `--settle` (PR #369)
- #346: range click presses the thumb (PR #373)
- #350: `tabs` lists the agent's tab chain (PR #375)
- #235: a slow-loading page is no longer handed off as hung (PR #333)

Deferred nits went to #370, #371, #372, #377 and #378. #370/#371 also include the browser proof for #313.

**What I need from you:** one `t_abx.py` run on main with the screen unlocked. #235 merged with 9 focus and frontmost checks not exercised, because the screen was locked.

The lane A2 trial measures for loop 5 haven't been computed yet. If they miss, we revert to a serial lane A.

## P3

### `abx tabs` fails with `KeyError` if the current tab closes mid-command

Deferred from code review round 1 of PR #375 (#350), finding RV350-1. Severity: nit. Lens: correctness.

### Problem

At `abx/abx/cli.py:596-597`, `cmd_tabs` indexes `pages[self.tab.target_id]`. It does not first check that the current tab is still in the second `Target.getTargets` answer.

Suppose the tab closes between attach's target list and `cmd_tabs`'s target list, for example a login popup that closes itself. The agent then gets this, which tells it nothing:

```
error: KeyError: 'C'
```

with exit 1.

The window is a few milliseconds wide, so this is rare. It reports no false success.

### Reproduction

The repro uses a fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

Script and output: `evidence/issues/350-tabs-list/r1-review/repro-closed-current.py`, `repro-closed-current.txt`.

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

## P4

### Proof

**Parallel runs.** The default-port run and the A2 run (`ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`) ran in parallel:

| Run | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|
| Default (`integration-default.txt`) | 215 | 0 | 6 | 676 | 0 |
| A2, parallel (`integration-a2.txt`) | 213 | **2** | 6 | 676 | 1 |
| A2, rerun alone (`integration-a2-rerun.txt`) | 215 | 0 | 6 | 676 | 0 |

The A2 run failed 2 checks while it ran in parallel, and passed when rerun alone with the same command. The saved summaries do not record which checks failed.

**No port clash recorded:**

- `grep "SETUP ERROR"` over the three integration files: 0 lines.
- `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` after the parallel runs (`ports-after.txt`) and after the rerun (`ports-after-rerun.txt`): `lsof` exit 1 both times, so nothing was listening.
- Only the two CDP ports were checked. Web port 8871 was not.

**Load** (`sysctl -n vm.loadavg`, 1/5/15 min):

| Sample | Time (PST) | Load |
|---|---|---|
| Before parallel runs | Fri Dec 18 07:54:12 2026 | 7.52 7.03 5.30 |
| 20 s into parallel runs | — | 7.14 6.98 5.32 |
| After parallel runs | Fri Dec 18 08:12:12 2026 | 2.74 3.53 4.33 |
| Before A2 rerun | Fri Dec 18 08:12:28 2026 | 2.36 3.40 4.27 |
| After A2 rerun | Fri Dec 18 08:30:25 2026 | 2.58 3.06 3.69 |

**Not exercised.** The screen was locked: `screen-state.txt` shows frontmost `com.apple.loginwindow`. Per run, 6 focus, launch and prerender checks were not exercised.

**Other gates:**

- `cd abx && uv run pytest -q`: 769 passed in 75.52s (`unit.txt`).
- `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js`: exit 0, on node v24.15.0 (`node-check.txt`).
