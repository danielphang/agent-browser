# #456: t_abx.py runs named checks alone, cleans up on SIGTERM and checks all ten web ports first

## What changed

`stealth-check/t_abx.py` changes in the fix commit (2bf56117), on top of the tests commit (65035faa):

- `--only check_a,check_b` runs those check functions alone, in that order. After each one's lines the run prints
  `INFO <function> — took N.N s`, and at the end it adds no `FAIL` lines for the `ALL_CHECKS` names they don't
  report. A name that is not a `check_` function in the script exits 2 with `SETUP ERROR` before anything starts.
- `main` turns SIGTERM into `sys.exit(143)`. A stopped run then leaves through the same `finally` as a finished one:
  it kills its Chrome by the profile path and stops its probe server.
- `WEB_PORTS = range(WEB_PORT, WEB_PORT + 10)` holds the run's ten web ports. Before it starts anything, the run
  checks each one at 127.0.0.1 and at ::1 and exits 2 with `SETUP ERROR`, naming the ports in use. The CDP-port
  assert refuses a port in the range. Every check server takes `WEB_PORTS[n]`, so a server port past the range fails
  when the script loads.
- `main` records the frontmost app, which `run_checks` did before, so an `--only` run applies the locked-screen
  rule too.

The new `abx/tests/test_it_run.py` covers all three. `README.md` and the script's docstring describe them.

## Proof

One check by name (`r1-coder/only-wait-popup.txt`), on lane A ports with the screen locked:

```
PASS wait: tab the page opened during `wait --text` is adopted by the next command (#34) — page's tab opened=True; …
INFO check_wait_popup — took 14.2 s
SUMMARY: 1 PASS, 0 FAIL, 0 not exercised, 1 INFO; exit 0
```

Each stop below came after the run's Chrome was up. Before it, every run listed `listening 9335: Google …` and
`listening 8771: python3.1 …`:

| run | after the stop | file |
|---|---|---|
| branch, signal to the python process | `uv run exit=143`, nothing listening, no process left | `r1-coder/sigterm-branch-python.txt` |
| branch, signal to `uv run` | `uv run exit=143`, nothing listening, no process left | `r1-coder/sigterm-branch-uv.txt` |
| main's harness, signal to the python process | `listening 9335: Google pid 49499`, `listening 8771: python3.1 pid 49475` | `r1-coder/sigterm-main-python.txt` |
| branch, full run ended by TaskStop on its background task | nothing listening, no process left | `r1-coder/taskstop.txt` |

TaskStop ends a background command on request. This loop's briefs say a background run also ends when its
agent returns; these runs do not show which signal that sends. A zsh word-splitting slip in my first
port-taken loop started two full branch runs; `r1-coder/stray-runs.txt` keeps their output. The first ended by
`kill -TERM` and the second by TaskStop, and each log ends with the `run dir:` line that `main`'s cleanup prints.

A taken web port (`r1-coder/port-taken.txt`), full run on lane A ports:

```
# a listener holds [127.0.0.1]:8780: Python pid 56877 127.0.0.1:8780
SETUP ERROR: web ports 8771-8780 must be free; in use: 8780
exit=2 after 0 s
--- transcript files (an abx command ran): 0
# a listener holds [::1]:8774: Python pid 56901 [::1]:8774
SETUP ERROR: web ports 8771-8780 must be free; in use: 8774
exit=2 after 0 s
--- transcript files (an abx command ran): 0
```

Nothing listened on 9335 after either run.

Unit tests: on main's harness the new file gives `8 failed, 2 passed` (`r1-coder/red.txt`); the two that pass there
are the 8771 case of the taken-port test and the test that a taken port 10 above does not stop the run. The full
suite on the branch gives `1219 passed` (`r1-coder/unit.txt`).

The full integration run on the branch reports the same counts as main's last runs (`evidence/issues/149-wait-popup-flake/rvf1-verifier/integration.txt`), with the screen locked (`r1-coder/integration.txt`):

```
SUMMARY: 308 PASS, 0 FAIL, 23 not exercised, 1623 INFO; exit 0
```

Each of its 23 NOT-EXERCISED lines says `screen locked`.

## Decisions made without you

Recorded in `DECISIONS.md` under the #456 r1 coder entry:

- The seconds are printed for the functions `--only` runs. The full run gets no new timing: its checks sit inline in
  `run_checks`, and timing each one would touch the lines that the check-by-name change (#374, PR #480) rewrites.
- A run stopped with SIGTERM exits 143.
- The port guard connects to 127.0.0.1 and to ::1, because six of the ten check servers bind ::1.

## Test lines changed after the tests commit

The fix commit changes 23 lines of `stealth-check/t_abx.py` (`r1-coder/tests-diff.txt`). They need the r1
verifier's ruling (finding C456-1). No file under `abx/tests` changed after the tests commit.

## Unproven or not exercised

- Focus and frontmost checks: the screen was locked for every run (`r1-coder/screen-state.txt`), so they report
  NOT-EXERCISED. The diff moves the harness's frontmost-app note from `run_checks` to `main`.
- `--only` calls each function with no arguments. `check_focus` and `check_back_into_hold` take arguments, so naming
  one raises a TypeError after the probe server starts; `main`'s cleanup still runs. This is read from the code, not
  run.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "fail", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": ["tests-untouched: `git diff 65035faa -- abx/tests stealth-check/t_abx.py` changes no file under abx/tests; the fix commit changes 23 lines of t_abx.py, not yet ruled in DECISIONS.md (finding C456-1)"], "not_exercised": ["focus and frontmost checks"], "blocking": 1, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the fix's code (2bf56117): 1219 passed | pass | `r1-coder/unit.txt` |
| integration t_abx.py at 2bf56117, lane A ports 9335/8771, screen locked: SUMMARY: 308 PASS, 0 FAIL, 23 not exercised, 1623 INFO; exit 0, the same counts as main's last runs (evidence/issues/149-wait-popup-flake/rvf1-verifier/integration.txt); all 23 NOT-EXERCISED lines are lock-forced | pass | `r1-coder/integration.txt` |
| issue proof: `--only check_wait_popup` at 2bf56117, lane A ports: that check's PASS line, `INFO check_wait_popup — took 14.2 s`, `SUMMARY: 1 PASS, 0 FAIL, 0 not exercised, 1 INFO; exit 0`, no other check line | pass | `r1-coder/only-wait-popup.txt` |
| issue proof: SIGTERM to the run's python process once its Chrome listened on 9335: `uv run exit=143`, nothing listening on 9335 or 8771-8780, no process with the run's scratch folder | pass | `r1-coder/sigterm-branch-python.txt` |
| issue proof: SIGTERM to the `uv run` in front of the run: uv forwards it, `uv run exit=143`, nothing listening, no process left | pass | `r1-coder/sigterm-branch-uv.txt` |
| issue proof: a full branch run ended by TaskStop on its background task: Chrome on 9335 and the server on 8771 before, nothing after | pass | `r1-coder/taskstop.txt` |
| issue proof: a full run with 127.0.0.1:8780 held, then with [::1]:8774 held: each `SETUP ERROR: web ports 8771-8780 must be free; in use: <port>`, exit 2 after 0 s, nothing on 9335, no transcript | pass | `r1-coder/port-taken.txt` |
| red: the new tests on main's harness (tests commit 65035faa): 8 failed, 2 passed; --only unrecognized, ports 8774(::1)/8780 not refused, CDP port +9 not refused, SIGTERM leaves both ports listening (-15) | pass | `r1-coder/red.txt` |
| main-vs-branch, SIGTERM: main's harness at 65035faa left `listening 9335: Google pid 49499` and `listening 8771: python3.1 pid 49475`; the branch left nothing (sigterm-branch-python.txt) | pass | `r1-coder/sigterm-main-python.txt` |
| tests-untouched: `git diff 65035faa -- abx/tests stealth-check/t_abx.py` changes no file under abx/tests; the fix commit changes 23 lines of t_abx.py, not yet ruled in DECISIONS.md (finding C456-1) | fail | `r1-coder/tests-diff.txt` |
| focus and frontmost checks | not-exercised | screen locked (screen-state.txt: com.apple.loginwindow before the first proof run and before the full run); NOT-EXERCISED lines in integration.txt; the diff moves the harness's frontmost-app note from run_checks to main |

Findings:
- **C456-1** (blocking) Changed test lines awaiting the verifier's ruling (Severity e). The issue's work is in t_abx.py itself, so the fix commit changes 23 of its lines: docstring lines (six -> nine above; SIGTERM), the CDP-port assert (WEB_PORT + 6 -> WEB_PORTS), port_open (connects to ::1 too), main's single-port guard and its last line, the three frontmost-app lines moved from run_checks to main, the PRE_FRONT comment, and `*_PORT = WEB_PORT + n` -> `WEB_PORTS[n]` for n = 1..9. No check() call or check condition changed. — tests-diff.txt

Nits:
- **C456-2** `--only` refuses a name that is no check_ function, but accepts check_focus and check_back_into_hold, which take arguments; calling one raises TypeError after the probe server starts, and main's cleanup still runs (read from the code, not run). — stealth-check/t_abx.py run_only and main
- **C456-3** The test reads the driver's stdout for `ready` with no time limit. If the stand-in Chrome could not bind its port (a race with another process after the free-port check), the driver would wait forever and so would the test. Not seen in any run here. — abx/tests/test_it_run.py: `iter(p.stdout.readline, "")` and the driver's `while not t.port_open(t.CDP_PORT)` loop
