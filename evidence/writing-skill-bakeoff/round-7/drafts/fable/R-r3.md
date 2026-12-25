## P1

A click on a native range input now presses the input's thumb, so the value stays (#346).

On main, `click_node` took its press point from the input's whole box, a point on the track, and Chrome moved the thumb there. The value changed in 23 of 25 clicks on `rangethumb.html`.

### What changes

- **The press point comes from the thumb's box.** The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree. `thumb` finds it with the allowlisted `DOM.describeNode`, as `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main (51929195).
- **The press point stays inside the input's box.** A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part, which Chrome hit-tests to `<body>`. Click and hover failed with 'covered by body' (r1-verifier V346-1). The point is now drawn from the part of the thumb's box inside the input's box. With no overlap, it is drawn from the thumb's box (f8c89109).
- **A range or date input's own attributes never count as its part.** `_parts` tested the node it was given before that node's shadow tree. So `<input type=range id=thumb>` stood in for its own thumb and the click pressed anywhere on the track. The value moved in 9 of 10 clicks in real Chrome while abx printed ok. `first_part` shares the walk, so `<input type=date role=spinbutton>` was pressed in its box when the press belongs on its first part. `_parts` now yields only nodes below the one it is given, which fixes both callers (R346-1, 2d6db984).
- **`_spinbuttons` becomes `_parts(node, name, value)`.** `first_part` and `thumb` share it.

### Tests

- With a fake Chrome, the press lands inside the thumb's box: low end, high end, vertical, and a custom thumb larger than its input. A range under a named dialog is still refused, and the refusal names the dialog (`abx/tests/test_range_click.py`).
- The cropped-thumb tests were red before their fix: 24 of 40 failed with `NotClickable: covered by body`.
- The own-attribute tests were red before their fix: 21 of 21 failed on the unfixed `page.py` (`rvf1-coder/red.txt`).
- Both later test commits add lines only.

### Files outside `evidence/`

| File | Lines |
| --- | --- |
| `DECISIONS.md` | 52 + |
| `DESIGN-abx.md` | 10 +- |
| `TELLS.md` | 2 +- |
| `abx/abx/page.py` | 43 +- |
| `abx/tests/test_range_click.py` | 195 + |
| `abx/tests/test_type.py` | 18 + |

The commit messages also name `stealth-check/t_abx.py` checks 219-221 on `stealth-check/www/rangethumb.html`, a `probe.js` change that logs each mousedown's `isTrusted`, and a `skills/browser/SKILL.md` doc change. The diff summary above does not list those files.

### Evidence

`evidence/` holds the coder and verifier records for each round and fix wave, two rounds of code review, and the gatekeeper report with gates and a rebased unit run.

## P2

Loop 5 has six fixes and features merged on main, as of 2026-12-19 11:14 +0800. I need one thing from you: an unlocked screen for one `t_abx.py` run on main.

**Why the unlocked run.** The slow-site fix is merged but unproven (#235). The screen was locked, so 9 focus and frontmost checks were not exercised. The report says this PR needs one unlocked `t_abx.py` run on main. That is the only request in my notes.

**Merged, oldest first**

- A test checks SKILL.md's act-command list against the parser (#197, PR #367).
- The date recipe works without a field before it, and the part lookup runs after the pacer's wait (#313, PR #368).
- `--settle` waits for the page after the last key (#345, PR #369).
- A click on a native range input presses the thumb, so the value stays (#346, PR #373).
- `tabs` lists the agent's own tab chain, with the current tab marked (#350, PR #375).
- A page still loading from a slow site is no longer handed off as hung (#235, PR #333).

**Deferred at merge**

- Date recipe (#313): three nits and the browser proof, now #370 and #371.
- `--settle` (#345): two verifier nits, now #372.
- Tab list (#350): five nits, now #377.
- Slow site (#235): three nits, now #378.

**Lane A2 trial (L5-P1).** The success measures are not computed yet for loop 5. The trial succeeds if all of these hold:

- Wall-hours per counted attempt are at least 30% below loop 4's.
- There are zero "SETUP ERROR: port" lines.
- #340 has at most 2 flake comments.
- Nothing is listening on 9335 or 9350 afterwards.

Otherwise lane A reverts to serial.

## P3

When the current tab closes just before `cmd_tabs` builds its list, the agent gets `error: KeyError: 'C'` and exit 1. That message tells the agent nothing.

### Cause

`cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer (`abx/abx/cli.py:596-597`). The tab can close between attach's target list and `cmd_tabs`'s. A login popup that closes itself is one case.

### Impact

The failure is rare, because the window is a few milliseconds wide. It reports no false success. The reviewer rated it a nit.

### Reproduce

The repro uses a fake browser whose second target list lacks the current tab C. The reviewer reproduced it.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

The reviewer also offered a second option: fold this into the follow-up issue.

### Origin

Code review round 1 of the tab-list PR found this and it was deferred at merge (finding RV350-1, lens correctness, PR #375, issue #350). The finding is in `evidence/issues/350-tabs-list/r1-review/verdict.json`. The repro output is in `repro-closed-current.txt`.

## P4

### Proof

The two lanes ran in parallel with no setup error and left no listener on their ports. The A2 run failed 2 checks in that parallel run. The same A2 command, run alone, passed with 0 failures. The saved output does not name the 2 failing checks or give their cause.

All raw files are in `evidence/skills-lane-a2/`.

#### Integration runs

The A2 lane ran with `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

| Run | File | PASS | FAIL | Not exercised | INFO | Exit |
| --- | --- | --- | --- | --- | --- | --- |
| Default ports, in parallel with A2 | `integration-default.txt` | 215 | 0 | 6 | 676 | 0 |
| A2 ports, in parallel with default | `integration-a2.txt` | 213 | 2 | 6 | 676 | 1 |
| A2 ports, same command, run alone | `integration-a2-rerun.txt` | 215 | 0 | 6 | 676 | 0 |

The screen was locked during the runs (`screen-state.txt`: frontmost `com.apple.loginwindow`). Each run therefore left 6 focus, launch and prerender checks not exercised.

#### Port checks

- `grep "SETUP ERROR"` over the three integration files returns 0 lines.
- Nothing was listening on 9335 or 9336 after the parallel runs. `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1 (`ports-after.txt`).
- The same command exits 1 after the A2 rerun (`ports-after-rerun.txt`).

#### Load average

`sysctl -n vm.loadavg` gives the 1, 5 and 15 minute averages.

| File | When | 1 min | 5 min | 15 min |
| --- | --- | --- | --- | --- |
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 | 7.03 | 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 | 6.98 | 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 | 3.53 | 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 | 3.40 | 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 | 3.06 | 3.69 |

#### Other checks

- The unit tests pass: `cd abx && uv run pytest -q` reports 769 passed in 75.52s (0:01:15) (`unit.txt`).
- The burn-down script parses: `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 on node v24.15.0 (`node-check.txt`).
