## P1

A click on a native range input now presses the input's thumb, so the value stays (#346).

On main, `click_node` took its press point from the input's whole box. That point lies on the track, and Chrome moved the thumb there. Main changed the value in 23 of 25 clicks on `rangethumb.html`.

### What changes in `abx/abx/page.py`

- The press point comes from the thumb's box. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, as `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- The press point stays inside the input's box. A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with 'covered by body' (verifier finding V346-1). The point is now drawn from the part of the thumb's box inside the input's box. With no overlap, it is drawn from the thumb's box.
- An input's own attributes no longer match as its part. `_parts` tested the node it was given before that node's shadow tree. So `<input type=range id=thumb>` stood in for its own thumb and the click pressed anywhere on the track: the value moved 9 of 10 in real Chrome while abx printed ok (review finding R346-1). `first_part` shares the walk, so `<input type=date role=spinbutton>` was pressed in its box and its first part got no press. `_parts` now yields only nodes below the one it is given, which fixes both callers.
- `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`.

### Tests

- `abx/tests/test_range_click.py` (+195) uses a fake Chrome. The press lands inside the thumb's box at the low end, at the high end, on a vertical range, and on a custom thumb larger than its input. A range under a named dialog is still refused, and the refusal names the dialog.
- The cropped-thumb tests were red before their fix: 24 of 40 failed with `NotClickable: covered by body`.
- The own-attribute tests were red on the unfixed `page.py`: 21 of 21 (`rvf1-coder/red.txt`).
- `abx/tests/test_type.py` gains 18 lines.

### Docs

`DECISIONS.md` (+52), `DESIGN-abx.md` and `TELLS.md` (C3) are updated.

### Check before merging

The commit messages also name `stealth-check/t_abx.py` checks 219-221 on `stealth-check/www/rangethumb.html`, an `isTrusted` log in `probe.js`, and `skills/browser/SKILL.md`. The diff summary outside `evidence/` lists none of these files.

### Evidence

The branch also carries the evidence commits: coder and verifier rounds, two code review rounds, and the gatekeeper report with gates and a rebased unit run.

## P2

Loop 5 has six PRs merged on main, as of 11:14 +0800 on 2026-12-19. I need one thing from you: a `t_abx.py` run on main with the screen unlocked.

That run is for the slow-loading-page fix (#235, PR #333), which is merged but unproven. The screen was locked, so 9 focus and frontmost checks were not exercised. The report says this PR needs one unlocked run.

### Merged, oldest first

- A test checks SKILL.md's act-command list against the parser (#197, PR #367).
- The date recipe for `type` works without a field before it, and the part lookup runs after the pacer's wait (#313, PR #368).
- `type --settle` waits for the page after the last key (#345, PR #369).
- A click on a native range input presses its thumb, so the value stays (#346, PR #373).
- `tabs` lists the agent's own tab chain, with the current tab marked (#350, PR #375).
- A page still loading from a slow site is no longer handed off as hung (#235, PR #333).

### Deferred at merge

- The date recipe's three nits and its browser proof went to follow-ups #370 and #371.
- The two verifier nits on `--settle` went to follow-up #372.
- The tabs list's five nits went to follow-up #377.
- The slow-loading-page fix's three nits went to follow-up #378.

### Lane A2 trial (L5-P1)

The trial has no result yet: its success measures are not computed for loop 5. It succeeds if wall-hours per counted attempt are at least 30% below loop 4's, there are zero "SETUP ERROR: port" lines, thread #340 has at most 2 flake comments, and nothing is listening on 9335 or 9350 afterwards. Otherwise lane A reverts to serial.

## P3

`cmd_tabs` fails with `error: KeyError: 'C'` and exit 1 when the current tab closes between attach's target list and its own. The message tells the agent nothing about what happened.

### Cause

`cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer (`abx/abx/cli.py:596-597`). If the tab closes between attach's target list and `cmd_tabs`'s list, the lookup raises `KeyError`. A login popup that closes itself is one such case.

### Impact

The window is a few milliseconds wide, so this is rare. The command reports no false success. The reviewer rated it a nit.

### Reproduce

The repro uses a fake browser whose second target list lacks the current tab `C`.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

The reviewer reproduced it. The saved output is in `evidence/issues/350-tabs-list/r1-review/repro-closed-current.txt`.

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

The code review of the tabs-list PR found this in round 1, and it was deferred at merge (finding RV350-1, lens: correctness, PR #375, issue #350). The full finding is in `evidence/issues/350-tabs-list/r1-review/verdict.json`.

## P4

### Proof

The default lane and lane A2 ran in parallel and neither printed a `SETUP ERROR` line. The A2 run failed 2 checks in parallel and passed all of them when run alone. All raw files are in `evidence/skills-lane-a2/`.

#### Integration runs

Lane A2 ran with `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`. The default lane used the default ports.

| Run | PASS | FAIL | Not exercised | INFO | Exit | File |
|---|---|---|---|---|---|---|
| Default ports, in parallel with A2 | 215 | 0 | 6 | 676 | 0 | `integration-default.txt` |
| A2, in parallel with default | 213 | 2 | 6 | 676 | 1 | `integration-a2.txt` |
| A2, same command, run alone | 215 | 0 | 6 | 676 | 0 | `integration-a2-rerun.txt` |

The summary line does not name the 2 failing checks.

`grep "SETUP ERROR"` over the three integration files returns 0 lines.

Each run left 6 focus, launch and prerender checks not exercised. The screen was locked: `screen-state.txt` shows frontmost `com.apple.loginwindow`.

#### Ports after the runs

Nothing was listening on 9335 or 9336 after the parallel runs or after the rerun. `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1 both times (`ports-after.txt`, `ports-after-rerun.txt`).

#### Machine load

Load averages come from `sysctl -n vm.loadavg` (1, 5 and 15 minutes).

| When | Time | 1 min | 5 min | 15 min | File |
|---|---|---|---|---|---|
| Before the parallel runs | Fri Dec 18 07:54:12 PST 2026 | 7.52 | 7.03 | 5.30 | `loadavg-before.txt` |
| 20 s into the parallel runs | | 7.14 | 6.98 | 5.32 | `loadavg-during.txt` |
| After the parallel runs | Fri Dec 18 08:12:12 PST 2026 | 2.74 | 3.53 | 4.33 | `loadavg-after.txt` |
| Before the A2 rerun | Fri Dec 18 08:12:28 PST 2026 | 2.36 | 3.40 | 4.27 | `loadavg-a2-rerun-before.txt` |
| After the A2 rerun | Fri Dec 18 08:30:25 PST 2026 | 2.58 | 3.06 | 3.69 | `loadavg-a2-rerun-after.txt` |

#### Unit tests and script check

- `cd abx && uv run pytest -q` gives 769 passed in 75.52s (`unit.txt`).
- `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 on node v24.15.0 (`node-check.txt`).
