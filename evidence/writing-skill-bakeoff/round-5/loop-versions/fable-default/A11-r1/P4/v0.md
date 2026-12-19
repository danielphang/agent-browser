### Proof

The default lane and lane A2 ran their integration suites in parallel with no `SETUP ERROR` lines, and nothing was left listening on 9335 or 9336 afterwards. The default run passed. The parallel A2 run failed 2 checks, and the same A2 command passed all of them when run alone. The two failures are not diagnosed here.

Raw files are in `evidence/skills-lane-a2/`.

#### Integration runs

A2 ran with `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

| Run | File | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default ports, in parallel with A2 | `integration-default.txt` | 215 | 0 | 6 | 676 | 0 |
| A2, in parallel with default | `integration-a2.txt` | 213 | 2 | 6 | 676 | 1 |
| A2, alone | `integration-a2-rerun.txt` | 215 | 0 | 6 | 676 | 0 |

- **Port clash:** `grep "SETUP ERROR"` over the three integration files finds 0 lines.
- **Ports afterwards:** `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exited 1 (nothing listening) after the parallel runs (`ports-after.txt`) and after the rerun (`ports-after-rerun.txt`). The check does not cover web port 8871.
- **Not exercised:** in each run, 6 focus, launch and prerender checks were not exercised because the screen was locked. `screen-state.txt` shows frontmost `com.apple.loginwindow`.

#### Machine load

Values are from `sysctl -n vm.loadavg` (1/5/15 min).

| File | When | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

#### Other checks

- **Unit tests** (`unit.txt`): `cd abx && uv run pytest -q` gave 769 passed in 75.52s.
- **Script syntax** (`node-check.txt`): `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exited 0 on node v24.15.0.
