## P1

A click on a native range input now presses the input's thumb, so the value stays where it was (#346). On main, the press point came from the input's whole box, which is a point on the track. Chrome moved the thumb to that point, and the value changed in 23 of 25 clicks on rangethumb.html.

### Changes in `abx/abx/page.py`

- **Press point from the thumb.** The point comes from the thumb's box, the DIV `id="thumb"` in the input's user-agent shadow tree. The code finds it with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- **Shared part walk.** `_spinbuttons` becomes `_parts(node, name, value)`, which `first_part` and the thumb lookup share.
- **Cropped custom thumbs.** A custom thumb can be larger than its range and cropped by an `overflow:hidden` box. Such a thumb got a point in the cropped part, which Chrome hit-tests to `<body>`, so click and hover failed with "covered by body". The point now comes from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box. Round 1 verification found this (V346-1).
- **Input attributes no longer match as parts.** `_parts` used to test the node it was given before that node's shadow tree. This had two effects:
  - `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track. In real Chrome the value moved 9 of 10 times while abx printed ok.
  - A click on `<input type=date role=spinbutton>` pressed the input's box where it should have pressed its first part.

  `_parts` now yields only nodes below the one it is given, which fixes both callers. Round 1 code review found this (R346-1).

### Tests

- **`abx/tests/test_range_click.py`** uses a fake Chrome. It checks that the press lands inside the thumb's box at the low end, at the high end, on a vertical range, and with a custom thumb larger than its input. It also checks that a range under a named dialog is still refused, naming the dialog.
- **Cropped-thumb tests** cover click and hover. They failed 24 of 40 with `NotClickable: covered by body` on the branch's page.py before the crop fix.
- **Input-attribute tests** cover an input whose own attributes match a part. They were 21 of 21 red on the unfixed page.py.
- **`stealth-check/t_abx.py` checks 219-221** run on `stealth-check/www/rangethumb.html`. They check three things:
  - The value is unchanged, with no input or change event.
  - The range is focused.
  - There is one trusted mousedown inside the thumb box, read test-side from the UA shadow tree.

  `probe.js` logs each mousedown's `isTrusted`.

### Docs

The PR changes `DESIGN-abx.md`, `TELLS.md` (C3) and `DECISIONS.md`.

Two items appear in the commit messages and are missing from the diff summary outside `evidence/`:

- `skills/browser/SKILL.md`, which the fix commit lists under docs.
- The `stealth-check/` files that the first test commit names.

### Evidence

`evidence/` holds the coder, verifier and code review records for each round. It also holds the gatekeeper report, the gates and a rebased unit run.

## P2

Loop 5 has six PRs merged on main, as of 11:14 +0800 on Dec 19. You have one thing to do: the slow-site hand-off fix (#235) needs one `t_abx.py` run on main with the screen unlocked. Its 9 focus and frontmost checks were not exercised because the screen was locked.

Merged (times +0800):

- 01:23: a test checks SKILL.md's act-command list against the parser (#197, PR #367)
- 02:19: the date recipe works with no field before it, and the part lookup runs after the pacer's wait (#313, PR #368, lane B)
- 03:05: `--settle` waits for the page after the last key (#345, PR #369, lane A)
- 07:18: a click on a native range input presses its thumb, so the value stays (#346, PR #373)
- 09:39: the tabs command lists the agent's own tab chain and marks the current tab (#350, PR #375)
- 11:14: a page still loading from a slow site is no longer handed off as hung (#235, PR #333)

Nits deferred at merge went to follow-up issues:

- #313: three nits and the browser proof, in #370 and #371
- #345: two verifier nits, in #372
- #350: five nits, in #377
- #235: three nits, in #378

The lane A2 trial's success measures are not computed yet for loop 5. If they miss, lane A goes back to serial. The trial succeeds if all of these hold:

- Wall-hours per counted attempt are at least 30% below loop 4's.
- No "SETUP ERROR: port" lines appear.
- #340 gets at most 2 flake comments.
- Nothing is listening on 9335 or 9350 afterwards.

## P3

If the current tab closes while `cmd_tabs` runs, the agent gets `error: KeyError: 'C'` and exit 1. That message tells it nothing.

### Cause

`cmd_tabs` indexes `pages[self.tab.target_id]` at `abx/abx/cli.py:596-597`. It does not check that the current tab is still in the second `Target.getTargets` answer.

The tab can close between attach's target list and the one `cmd_tabs` fetches. One example is a login popup that closes itself.

The window is a few milliseconds wide, so this is rare. The bug reports no false success.

### Reproduction

The repro uses a fake browser whose second target list lacks the current tab C:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

This came from code review round 1 of PR #375 for #350, and was deferred at merge. The reviewer rated it a nit under the correctness lens (RV350-1). The evidence is in `evidence/issues/350-tabs-list/r1-review/`, in `verdict.json` and `repro-closed-current.txt`.

## P4

### Proof

The default lane and lane A2 ran integration at the same time with no port clash:

- None of the three integration logs has a `SETUP ERROR` line.
- After each A2 run, nothing was listening on 9335 or 9336.

The A2 run in parallel had 2 failures. The same A2 command run alone passed with 0 failures.

#### Integration runs

| Run | Ports and base | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default, in parallel with A2 (`integration-default.txt`) | default | 215 | 0 | 6 | 676 | 0 |
| A2, in parallel (`integration-a2.txt`) | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2` | 213 | 2 | 6 | 676 | 1 |
| A2, run alone (`integration-a2-rerun.txt`) | same A2 command | 215 | 0 | 6 | 676 | 0 |

The saved output does not say which 2 checks failed in the parallel A2 run.

The screen was locked: the frontmost app was `com.apple.loginwindow` (`screen-state.txt`). As a result, 6 focus, launch and prerender checks per run were not exercised.

#### Ports after the runs

Both checks ran `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN`. Both returned `lsof exit=1`, which means nothing was listening:

- After the parallel runs (`ports-after.txt`)
- After the A2 rerun (`ports-after-rerun.txt`)

This check covers ports 9335 and 9336. It does not cover 8871.

#### Overlap

Load averages show the parallel window. They come from `sysctl -n vm.loadavg` and give the 1, 5 and 15 minute averages.

| File | Time (PST, Fri Dec 18 2026) | Load |
|---|---|---|
| `loadavg-before.txt` | 07:54:12 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | 08:12:12 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | 08:12:28 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | 08:30:25 | 2.58 3.06 3.69 |

#### Other checks

- `cd abx && uv run pytest -q`: 769 passed in 75.52s (`unit.txt`).
- `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` returned exit=0 on node v24.15.0 (`node-check.txt`).
