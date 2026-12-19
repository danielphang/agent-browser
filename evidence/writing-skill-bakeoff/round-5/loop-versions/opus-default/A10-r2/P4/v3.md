### Proof

The saved output does not show whether the two lanes ran without a port clash: run in parallel with the default-port run, the A2 run had 2 FAIL and exited 1, and the same A2 command passed only when I ran it alone.

#### Parallel runs

A2 used its own ports and base:

```
ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2
```

`integration-default.txt` (default ports):

```
SUMMARY: 215 PASS, 0 FAIL, 6 not exercised, 676 INFO; exit 0
```

`integration-a2.txt` (A2, in parallel):

```
SUMMARY: 213 PASS, 2 FAIL, 6 not exercised, 676 INFO; exit 1
```

`integration-a2-rerun.txt` (same A2 command, run alone):

```
SUMMARY: 215 PASS, 0 FAIL, 6 not exercised, 676 INFO; exit 0
```

The saved output does not identify the 2 failing checks in the parallel A2 run. It is unknown whether they came from a port clash or from machine load. The names and output of the 2 failing checks, or a port check taken during a parallel run, would settle it.

#### Setup errors

```
grep "SETUP ERROR" over the three integration files: 0 lines
```

#### Port checks

After the parallel runs (`ports-after.txt`) and again after the rerun (`ports-after-rerun.txt`):

```
$ lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN
lsof exit=1 (nothing listening)
```

The `lsof` check did not cover web port 8871 or the default `ABX_IT_WEB_PORT` value (not recorded in the saved output).

#### Load average

I read the load with `sysctl -n vm.loadavg` (1/5/15 min):

```
loadavg-before.txt           Fri Dec 18 07:54:12 PST 2026  { 7.52 7.03 5.30 }
loadavg-during.txt           (20 s into the parallel runs)  { 7.14 6.98 5.32 }
loadavg-after.txt            Fri Dec 18 08:12:12 PST 2026  { 2.74 3.53 4.33 }
loadavg-a2-rerun-before.txt  Fri Dec 18 08:12:28 PST 2026  { 2.36 3.40 4.27 }
loadavg-a2-rerun-after.txt   Fri Dec 18 08:30:25 PST 2026  { 2.58 3.06 3.69 }
```

#### Not exercised

The screen was locked (frontmost `com.apple.loginwindow`), so no run exercised the 6 focus, launch and prerender checks.

#### Other checks

```
$ cd abx && uv run pytest -q
769 passed in 75.52s (0:01:15)
```

```
$ node --version -> v24.15.0
$ node --check dev-skills/devel-loop-workflow/scripts/burn-down.js -> exit=0
```
