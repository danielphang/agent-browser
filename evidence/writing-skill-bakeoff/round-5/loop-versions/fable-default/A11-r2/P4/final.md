### Proof

The two lanes ran in parallel with no port clash showing in the output, but the parallel A2 run was not clean. It had 2 FAIL and exit 1, while the same A2 command run alone had 215 PASS, 0 FAIL and exit 0. The cause of the 2 FAIL is unknown: the evidence below does not identify the two failing checks or why they failed.

A2 ran with `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

| Run | File | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default ports, in parallel with A2 | `integration-default.txt` | 215 | 0 | 6 | 676 | 0 |
| A2, in parallel with default | `integration-a2.txt` | 213 | 2 | 6 | 676 | 1 |
| A2, same command, run alone | `integration-a2-rerun.txt` | 215 | 0 | 6 | 676 | 0 |

- `grep "SETUP ERROR"` over the three integration files returned 0 lines.
- After the parallel runs, `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exited 1, meaning nothing was listening (`ports-after.txt`).
- The same command after the rerun also exited 1 (`ports-after-rerun.txt`).

The machine was under higher load when the parallel runs started than when the A2 rerun started: the 1-minute load average was 7.52 before the parallel runs and 2.36 before the rerun. This does not show that load caused the 2 FAIL: the evidence does not separate load from the two lanes interfering. Values are from `sysctl -n vm.loadavg` (1/5/15 min).

| File | When | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

- **Unit:** `cd abx && uv run pytest -q` gave 769 passed in 75.52s (`unit.txt`).
- **Script syntax:** `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exited 0 on node v24.15.0 (`node-check.txt`).

The screen was locked, with `com.apple.loginwindow` frontmost (`screen-state.txt`). Each run left six focus, launch and prerender checks not exercised.
