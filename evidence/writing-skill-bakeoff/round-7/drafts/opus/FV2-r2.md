## P1

Clicking a native range input now presses its thumb, so the value stays where it was (#346). On main, `click_node` took its press point from the input's whole box, which is a point on the track. Chrome moved the thumb to that point, and the value changed in 23 of 25 clicks on `rangethumb.html`.

### Changes in `abx/abx/page.py`

- The press point comes from the thumb's box. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree. The code finds it with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts.
- Every guard and hit test still judges the input, so a covering element is still named, as on main.
- A custom thumb larger than its range can be cropped by an `overflow:hidden` box. The point now comes from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box. Before this, click and hover on such a thumb failed with `covered by body`, as the round 1 verifier found (V346-1).
- The shared part lookup `_spinbuttons` becomes `_parts(node, name, value)`, used by `first_part` and `thumb`. It now yields only nodes below the one it is given. Before this, an input's own attributes could stand in for its part, as code review found (R346-1):
  - With `<input type=range id=thumb>`, the click pressed anywhere on the track. In real Chrome the value moved 9 of 10 times, and abx printed ok.
  - With `<input type=date role=spinbutton>`, the click pressed the input's box. The click now presses the input's first part.

### Tests

- The range-click tests in `abx/tests/test_range_click.py` use a fake Chrome. They check that the press lands inside the thumb's box:
  - at the low end
  - at the high end
  - on a vertical range
  - with a custom thumb larger than its input

  They also check that abx still refuses a range under a named dialog and names that dialog.
- The cropped-thumb tests were red on the branch's earlier `page.py`: 24 of 40 failed with `NotClickable: covered by body`.
- The own-attribute tests were red on the unfixed `page.py`: 21 of 21 failed (`rvf1-coder/red.txt`). `abx/tests/test_type.py` also changed.
- Browser checks 219-221 in `stealth-check/t_abx.py` run on `stealth-check/www/rangethumb.html`. They check that:
  - the value is unchanged, with no input or change event
  - the range is focused
  - one trusted mousedown lands inside the thumb box

  The test reads the thumb box from the UA shadow tree. `probe.js` logs each mousedown's `isTrusted`.

### Docs

The diff updates `DESIGN-abx.md`, `TELLS.md` (C3) and `DECISIONS.md`. The fix commit message also names `skills/browser/SKILL.md`, and the test commit names the `stealth-check/` files. Neither appears in the diff summary outside `evidence/`.

### Evidence

The evidence folder (`evidence/`) holds the coder and verifier records for each round, two code review rounds, the gatekeeper report, the gates and a rebased unit run.

## P2

Loop 5 has merged 6 PRs on main. The last one landed at 11:14 (+0800) on 2026-12-19.

One merged fix still needs proof. That fix stops abx from handing off a page as hung while it is still loading from a slow site (#235, PR #333). The screen was locked, so 9 focus and frontmost checks were not exercised. Its report says it needs one unlocked `t_abx.py` run on main.

Merged:
- A test that checks SKILL.md's act-command list against the parser (#197, PR #367)
- The date recipe works without a field before it, and part lookup runs after the pacer's wait (#313, PR #368, lane B)
- `--settle` waits for the page after the last key (#345, PR #369, lane A)
- A click presses a native range input's thumb, so the value stays (#346, PR #373)
- `tabs` lists the agent's own tab chain, with the current tab marked (#350, PR #375)
- The slow-site fix above (#235, PR #333)

Review leftovers deferred at merge, each to its own issue:
- From the date recipe fix (#313): three nits and the browser proof (#370, #371)
- From the `--settle` change (#345): two verifier nits (#372)
- From the tab chain list (#350): five nits (#377)
- From the slow-site fix (#235): three nits (#378)

The lane A2 trial results for loop 5 are not computed yet (L5-P1). The trial succeeds if all of these hold:
- Wall-hours per counted attempt are at least 30% below loop 4's.
- No "SETUP ERROR: port" lines appear.
- At most 2 flake comments are posted (on issue #340).
- Nothing is listening on 9335 or 9350 afterwards.

If any of them miss, lane A goes back to serial.

## P3

The tabs command's handler, `cmd_tabs`, fails with `error: KeyError: 'C'` and exit 1 when the current tab closes too early. The tab has to close between the target list taken at attach and the one `cmd_tabs` takes. That message tells the agent nothing.

### Where

`abx/abx/cli.py:596-597`. `cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer.

### When it happens

The current tab has to close between the two target lists. A login popup that closes itself would do this. The window is a few milliseconds wide, so this is rare. The command reports no false success.

### Reproduce

The repro script uses a fake browser. Its second target list lacks the current tab `C`.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`. As an alternative, the reviewer suggested folding this into the follow-up issue.

### Source

This came from code review round 1 of the tab-list PR (#375, issue #350), as a nit-severity correctness finding (RV350-1). It was deferred at merge. The finding and repro are in `evidence/issues/350-tabs-list/r1-review/`, in `verdict.json` and `repro-closed-current.txt`.

## P4

### Proof

The default lane and lane A2 ran their integration suites at the same time. No run logged a setup error, and nothing was left listening on 9335 or 9336 afterwards. The parallel A2 run had 2 failures. The same A2 command passed when it ran alone. The saved output does not say which 2 checks failed or why.

#### Integration runs

| Run | Ports and base | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default, parallel with A2 (`integration-default.txt`) | default | 215 | 0 | 6 | 676 | 0 |
| A2, parallel with default (`integration-a2.txt`) | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2` | 213 | 2 | 6 | 676 | 1 |
| A2 alone (`integration-a2-rerun.txt`) | same as the parallel A2 run | 215 | 0 | 6 | 676 | 0 |

`grep "SETUP ERROR"` over the three integration files found 0 lines.

#### Ports afterwards

After the parallel runs and again after the A2 rerun, this command exited 1, meaning nothing was listening:

```
lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN
```

The check covers ports 9335 and 9336. It does not cover the A2 web port, 8871.

#### Load average

These values come from `sysctl -n vm.loadavg` and cover 1, 5 and 15 minutes.

| File | Time | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

#### Not exercised

The screen was locked, and the frontmost app was `com.apple.loginwindow` (`screen-state.txt`). Each run skipped 6 focus, launch and prerender checks.

#### Other checks

- Unit tests: `cd abx && uv run pytest -q` reported 769 passed in 75.52s (`unit.txt`).
- Script syntax: on node v24.15.0, `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exited 0 (`node-check.txt`).
