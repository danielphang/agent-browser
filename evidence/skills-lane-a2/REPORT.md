# Lane A2: a second browser lane with its own integration ports

Loop 5 can run a second browser lane (A2) beside lane A. Two integration runs ran at the same time on one machine
and both finished with no port clash. The A2 run failed two typing checks once; the same command passed when rerun
alone. The decision and its success measures are row L5-P1 in `evidence/INDEX.md`.

## What changed

- `stealth-check/t_abx.py` reads `ABX_IT_CDP_PORT` (default 9335) beside `ABX_IT_WEB_PORT` and `ABX_IT_BASE`.
  It refuses 9222/9333/9334, a CDP port inside its own web range (`WEB_PORT` to `WEB_PORT + 6`), and a scratch
  folder inside `~/.agent-chrome` or `chrome.DEFAULT_DATA_DIR`.
- `dev-skills/devel-loop-workflow/scripts/burn-down.js` runs lanes A, A2 and B in parallel under the shared cap.
  Each browser lane gets its own port ranges. The filer may route an issue to A2, and the verifier brief carries
  the flake rule.
- `dev-skills/devel-workflow/SKILL.md` and `dev-skills/devel-loop-workflow/SKILL.md` describe the two browser
  lanes, the lane split, the `laneA2` argument and the flake rule under Gates.

## Proof

| check | command | result | raw file |
|---|---|---|---|
| unit suite | `cd abx && uv run pytest -q` | 769 passed | `unit.txt` |
| script parses | `node --check …/burn-down.js` (node v24.15.0) | exit 0 | `node-check.txt` |
| guard: port 9222 | `ABX_IT_CDP_PORT=9222 … t_abx.py` | `AssertionError: refusing CDP port 9222`, exit 1; scratch runs 358 before and after | `guard.txt` |
| guard: CDP port in web range | `ABX_IT_CDP_PORT=8773 …` | refused, exit 1 | `guard.txt` |
| guard: scratch in real profile | `ABX_IT_BASE=~/.agent-chrome/x …` | refused, exit 1; folder not created | `guard.txt` |
| integration, default ports, parallel | `uv run --project abx python stealth-check/t_abx.py` | 215 PASS, 0 FAIL, 6 not exercised, exit 0 | `integration-default.txt` |
| integration, A2 ports, parallel | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2 …` | 213 PASS, 2 FAIL, 6 not exercised, exit 1 | `integration-a2.txt` |
| integration, A2 ports, alone | same command | 215 PASS, 0 FAIL, 6 not exercised, exit 0 | `integration-a2-rerun.txt` |
| nothing left listening | `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` | empty after both the parallel runs and the rerun | `ports-after.txt`, `ports-after-rerun.txt` |
| no port clash | `grep "SETUP ERROR"` over the three runs | 0 lines | integration files |

Load average (`sysctl -n vm.loadavg`, 1/5/15 min):

| when | load | file |
|---|---|---|
| before the parallel runs, 07:54:12 | 7.52 7.03 5.30 | `loadavg-before.txt` |
| 20 s into the parallel runs | 7.14 6.98 5.32 | `loadavg-during.txt` |
| after the parallel runs, 08:12:12 | 2.74 3.53 4.33 | `loadavg-after.txt` |
| before the A2 rerun, 08:12:28 | 2.36 3.40 4.27 | `loadavg-a2-rerun-before.txt` |
| after the A2 rerun, 08:30:25 | 2.58 3.06 3.69 | `loadavg-a2-rerun-after.txt` |

Each parallel run took about 18 minutes (07:54:12 to 08:11:59 and 08:12:12). The A2 rerun alone also took about
18 minutes (08:12:28 to 08:30:25).

## The A2 failure

Two typing checks failed in the parallel A2 run: the late-focus icon check (#164 V1) and the custom-select check
(#164 RV1). Each one logged a key-up for `e` on `latefield` or `latefield2` first. That key is the last key the
preceding `type … "late"` command sent. `keys_in` counts keys from 300 ms before a command starts
(`in_window`, `pad_ms=300`), so the likely cause is the previous command's trailing key-up landing inside the next
command's window. This cause is inferred from the logged keys and has not been reproduced. Both checks passed in
the default run and in the A2 rerun. The diff changes only ports and paths.

The new Gates rule asks for 3 repeats before a FAIL counts as a flake; this PR ran one rerun, as its task asked.
No comment was posted on #340.

## Not exercised

The screen was locked (`screen-state.txt`: `com.apple.loginwindow`), so 6 focus, launch and prerender checks per run are
not exercised.

## Decisions made without the user

- The two guard asserts sit right after argument parsing, before the run folder is created, instead of at the old
  line 70. At line 70 they ran after the scratch folders were already written, so a bad `ABX_IT_BASE` would have
  created folders inside a real profile before the refusal.
- The load-average save sits in the shared brief, next to the `screen-state.txt` line, so coders and verifiers in
  both browser lanes see it. The verifier brief also carries the 3-repeat flake rule.
- `stealth-check/t_profiles.py` launches its own Chromes on 9336 and 9337, which clashed with lane A2's first CDP port
  (9336). The coordinator moved lane A2 to CDP port 9350 (range 9350-9359) after these runs, and the briefs now say only
  lane A runs `t_profiles.py`. The proof runs above used 9336; the port number is the only difference.
