### Proof

**The A2 run in parallel with the default lane failed 2 checks.** It ended with 2 FAIL and exit 1, while the default lane beside it passed with 0 FAIL. The same A2 command run alone passed with 0 FAIL. The saved output does not show whether the 2 FAILs come from a port clash. The FAIL lines in `integration-a2.txt` would settle it.

#### Integration runs

The A2 run used `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

`integration-default.txt` (default ports, run in parallel with the A2 run):

```
SUMMARY: 215 PASS, 0 FAIL, 6 not exercised, 676 INFO; exit 0
```

`integration-a2.txt` (A2 ports, in parallel):

```
SUMMARY: 213 PASS, 2 FAIL, 6 not exercised, 676 INFO; exit 1
```

`integration-a2-rerun.txt` (same A2 command, run alone):

```
SUMMARY: 215 PASS, 0 FAIL, 6 not exercised, 676 INFO; exit 0
```

`screen-state.txt` records frontmost `com.apple.loginwindow` (screen locked) and 6 focus, launch and prerender checks per run not exercised. It gives no time and no cause for the unexercised checks.

#### Port checks

- `grep "SETUP ERROR"` over the three integration files returned 0 lines.
- After the parallel runs, `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` gave (`ports-after.txt`):

  ```
  lsof exit=1 (nothing listening)
  ```

- After the A2 rerun, the same command gave (`ports-after-rerun.txt`):

  ```
  lsof exit=1 (nothing listening)
  ```

`lsof` checked only ports 9335 and 9336. It did not check the web ports: 8871 for A2, and the default lane's web port.

#### Load average

Load average from `sysctl -n vm.loadavg` (1/5/15 min):

| File | When | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

The 1-minute load 20 s into the parallel runs (7.14) is lower than before them (7.52), so these figures do not show that the lanes overlapped. The overlap rests only on the "in parallel" note in the integration files.

#### Other checks

- Unit tests (`unit.txt`):

  ```
  $ cd abx && uv run pytest -q
  769 passed in 75.52s (0:01:15)
  ```

- Node check (`node-check.txt`):

  ```
  $ node --version -> v24.15.0
  $ node --check dev-skills/devel-loop-workflow/scripts/burn-down.js -> exit=0
  ```
