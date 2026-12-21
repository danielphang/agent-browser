## P1

Clicking a native range input now presses its thumb, so the value stays where it was (#346). On main, `click_node` took its press point from the input's whole box, which is a point on the track. Chrome moved the thumb to that point and changed the value in 23 of 25 clicks on `rangethumb.html`.

### Changes in `abx/abx/page.py`

- **Press the thumb.** The press point comes from the thumb's box: the `DIV id="thumb"` in the input's user-agent shadow tree. The allowlisted `DOM.describeNode` finds it, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- **Share the shadow-tree walk.** `_spinbuttons` becomes `_parts(node, name, value)`, which `first_part` and the thumb lookup both use.
- **Keep the point inside the input.** A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with "covered by body". The point now comes from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box. The round 1 verifier found this (V346-1).
- **Look only below the input.** `_parts` tested the node it was given before that node's shadow tree. So `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track. In real Chrome the value moved in 9 of 10 clicks while abx printed ok. The same walk pressed `<input type=date role=spinbutton>` in its own box, where its first part should get the press. `_parts` now yields only nodes below the one it is given, which fixes both callers. Code review round 1 found this (R346-1).

### Tests

- `abx/tests/test_range_click.py`, with a fake Chrome: the press lands inside the thumb's box at the low end, the high end, on a vertical range, and for a custom thumb larger than its input. A range under a named dialog is still refused, naming the dialog.
- The cropped-thumb tests failed 24 of 40 on the branch's `page.py` before their fix, with `NotClickable: covered by body`.
- The own-attribute tests failed 21 of 21 on the unfixed `page.py` (`rvf1-coder/red.txt`).
- `abx/tests/test_type.py` gains 18 lines.
- `stealth-check/t_abx.py` checks 219-221 on `stealth-check/www/rangethumb.html`:
  - the value is unchanged, with no input or change event;
  - the range is focused;
  - one trusted mousedown lands inside the thumb box, read test-side from the UA shadow tree.
- `probe.js` logs each mousedown's `isTrusted`.

### Docs

The code commits list `DESIGN-abx.md`, `skills/browser/SKILL.md`, `TELLS.md` C3 and `DECISIONS.md`.

### Files changed outside `evidence/`

```
 DECISIONS.md                  |  52 +
 DESIGN-abx.md                 |  10 +-
 TELLS.md                      |   2 +-
 abx/abx/page.py               |  43 +-
 abx/tests/test_range_click.py | 195 +
 abx/tests/test_type.py        |  18 +
```

This summary lists no change to `skills/browser/SKILL.md` or `stealth-check/`.

### Evidence

`evidence/` holds the coder and verifier records for round 1 and each fix wave. It also holds both code reviews and the gatekeeper report with gates and a rebased unit run.

## P2

Loop 5 has merged six PRs on main. My notes run to 2026-12-19 11:14 +0800.

One item is open. The report for the slow-site hand-off fix (#235) says it needs one unlocked `t_abx.py` run on main. The screen was locked, so 9 focus and frontmost checks were not exercised.

The lane A2 trial results (L5-P1) are not computed yet for loop 5.

**Merged (times +0800):**
- 01:23: SKILL.md's act-command list is checked against the parser (#197, PR #367)
- 02:19: date recipe fix for a missing field before it, with the part lookup moved after the pacer's wait (#313, PR #368, lane B)
- 03:05: `--settle` waits for the page after the last key (#345, PR #369, lane A)
- 07:18: a click on a native range input presses its thumb, so the value stays (#346, PR #373)
- 09:39: tabs lists the agent's own tab chain and marks the current tab (#350, PR #375)
- 11:14: a page still loading from a slow site is no longer handed off as hung (#235, PR #333)

**Deferred to follow-up issues:**
- #313: three nits and the browser proof → #370, #371
- #345: two verifier nits → #372
- #350: five nits → #377
- #235: three nits → #378

**A2 trial success measures, all needed to keep it:**
- wall-hours per counted attempt at least 30% below loop 4's
- zero "SETUP ERROR: port" lines
- at most 2 flake comments on #340
- nothing listening on 9335 or 9350 afterwards

If any measure misses, lane A goes back to serial.

## P3

The tabs command fails with an opaque `error: KeyError: 'C'` and exit 1 when the current tab closes mid-command. The message tells the agent nothing. The command reports no false success.

### Cause

`cmd_tabs` in `abx/abx/cli.py:596-597` indexes `pages[self.tab.target_id]`. It does not check that the current tab is still in the second `Target.getTargets` answer. The error occurs if the tab closes between attach's target list and `cmd_tabs`'s, for example with a login popup that closes itself. The window is a few milliseconds wide, so this is rare.

### Reproduction

A fake browser's second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

Code review round 1 of PR #375 (issue #350) found this, and it was deferred at merge. The finding is RV350-1: severity nit, correctness lens, reproduced. Details are in `evidence/issues/350-tabs-list/r1-review/verdict.json` and `repro-closed-current.txt`.

## P4

### Proof

The default and A2 integration runs ran at the same time with no port setup error. Afterwards, nothing was listening on 9335 or 9336. The parallel A2 run had 2 failures. The same A2 command, run alone, passed.

#### Integration runs

| Run | Ports and base | Result |
|---|---|---|
| Default (`integration-default.txt`) | default ports, in parallel with A2 | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO; exit 0 |
| A2 (`integration-a2.txt`) | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`, in parallel | 213 PASS, 2 FAIL, 6 not exercised, 676 INFO; exit 1 |
| A2 rerun (`integration-a2-rerun.txt`) | same A2 command, run alone | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO; exit 0 |

The saved output does not name the 2 failed checks.

#### No port clash

- `grep "SETUP ERROR"` over the three integration files finds 0 lines.
- `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1 after the parallel runs (`ports-after.txt`) and after the rerun (`ports-after-rerun.txt`), so nothing was listening.

#### Load average

From `sysctl -n vm.loadavg` (1, 5 and 15 min):

| File | Time | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

#### Not exercised

The screen was locked, with `com.apple.loginwindow` frontmost (`screen-state.txt`). Each run left 6 focus, launch and prerender checks not exercised.

#### Other checks

- Unit tests: `cd abx && uv run pytest -q` gives 769 passed in 75.52s.
- Script syntax: on node v24.15.0, `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0.
