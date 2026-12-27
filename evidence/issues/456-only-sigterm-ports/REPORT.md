# t_abx.py runs named checks alone, cleans up on SIGTERM and checks all ten web ports first (#456)

## What changed

`stealth-check/t_abx.py` changes in three commits on top of the tests commit (65035faa): the fix commit (2bf56117),
the fix for an empty `--only` value (2392cfa4) and the fix for a second SIGTERM during the cleanup (fbe6986c).

- `--only check_a,check_b` runs those check functions alone, in that order. After each one's lines the run prints
  `INFO <function> — took N.N s`, and at the end it adds no `FAIL` lines for the `ALL_CHECKS` names they don't
  report. A name that is not a `check_` function in the script exits 2 with `SETUP ERROR` before anything starts. An
  empty value (`--only ''`) gets the same `SETUP ERROR`. Before its fix (2392cfa4), it started the full run.
- `main` turns SIGTERM into `sys.exit(143)`. A stopped run then leaves through the same `finally` as a finished one:
  it kills its Chrome by the profile path and stops its probe server. The `finally` sets SIGTERM to `SIG_IGN` as its
  first step (fbe6986c). A second SIGTERM that arrives during the cleanup is then ignored, and the cleanup runs to its
  end.
- `WEB_PORTS = range(WEB_PORT, WEB_PORT + 10)` holds the run's ten web ports. Before it starts anything, the run
  checks each one at 127.0.0.1 and at ::1 and exits 2 with `SETUP ERROR`, naming the ports in use. The CDP-port
  assert refuses a port in the range. Every check server takes `WEB_PORTS[n]`, so a server port past the range fails
  when the script loads.
- `main` records the frontmost app, which `run_checks` did before, so an `--only` run applies the locked-screen
  rule too.

The new `abx/tests/test_it_run.py` covers all three, the empty `--only` value and a second SIGTERM. `README.md` and
the script's docstring describe the three changes.

## Proof

### One check by name

At commit 1fffd083, on CDP port 9341 and web port 8781 with the screen locked (`r2-verifier/only-wait-popup.txt`):

```
PASS wait: tab the page opened during `wait --text` is adopted by the next command (#34) — page's tab opened=True; …
INFO check_wait_popup — took 13.2 s
SUMMARY: 1 PASS, 0 FAIL, 0 not exercised, 1 INFO; exit 0
```

Main's harness (5aee27ca) answers the same command with `t_abx.py: error: unrecognized arguments: --only
check_wait_popup` and exit 2.

An empty value at the same head stops before Chrome starts (`r2-verifier/only-empty.txt`):

```
exit=2 after 0.2 s
# harness output (run dir line dropped):
  SETUP ERROR: --only: not a check function in t_abx.py: 
```

At commit 2bf56117, before its fix, the same command started Chrome:
`CDP 9341 listening 1.1 s in: the run started Chrome; SIGTERM to uv run`.

### Cleanup on SIGTERM

At commit 2bf56117, on CDP port 9335 and web port 8771, each stop below came after the run's Chrome was up. Before it,
every run listed `listening 9335: Google …` and `listening 8771: python3.1 …`:

| run | after the stop | file |
|---|---|---|
| branch, signal to the python process | `uv run exit=143`, nothing listening, no process left | `r1-coder/sigterm-branch-python.txt` |
| branch, signal to `uv run` | `uv run exit=143`, nothing listening, no process left | `r1-coder/sigterm-branch-uv.txt` |
| main's harness, signal to the python process | `listening 9335: Google pid 49499`, `listening 8771: python3.1 pid 49475` | `r1-coder/sigterm-main-python.txt` |
| branch, full run ended by TaskStop on its background task | nothing listening, no process left | `r1-coder/taskstop.txt` |

TaskStop ends a background command on request. This loop's briefs say a background run also ends when its
agent returns; these runs do not show which signal that sends. A zsh word-splitting slip in the first coder's
port-taken loop (r1) started two full branch runs; `r1-coder/stray-runs.txt` keeps their output. The first ended by
`kill -TERM` and the second by TaskStop, and each log ends with the `run dir:` line that `main`'s cleanup prints.

At commit 1fffd083 a SIGTERM to the run's python again left nothing listening on 9341 or 8781-8791, and main's harness
again left `listening 9341: Google pid 88023` and `listening 8781: python3.1 pid 87983`
(`r2-verifier/sigterm-branch-python.txt`, `r2-verifier/sigterm-main-python.txt`). At commit 8fbe7299 a SIGTERM to
the whole process group, sent 158 s into a full run while a check server listened on [::1]:8783, ended with
`uv run exit=143 after 160 s` and nothing listening (`r1-verifier/sigterm-branch-group-checkserver.txt`).

A second SIGTERM during the cleanup ran on CDP port 9346 and web port 8781. The reviewer's script
(`r1-review/double_term.py`) runs `main` with a stand-in Chrome that ignores SIGTERM, so only the cleanup's `pkill -9`
stops it, and sends each later signal 0.3 s after the one before. Two signals at commit b1471d61, before the fix
(`rvf1-coder/double-sigterm-before.txt`):

```
signals=2 cdp listening before: True
exit=143
cdp 9346 listening after: True
harness output after the signal (read after the stand-in is gone): ''
--out files: none
```

Two signals at commit fbe6986c, after the fix (`rvf1-coder/double-sigterm-after.txt`); one and three signals gave
the same result:

```
signals=2 cdp listening before: True
exit=143
cdp 9346 listening after: False
processes with the scratch folder after: none
--out files: ['focus-samples.json', 'headers.jsonl', 'probe-abx.jsonl', 'results.json', 'transcript.txt']
```

The rvf1 verifier reran the reviewer's script at commit d7b763b7 with two signals at gaps of 0.0, 0.05, 0.3, 0.6 and
0.9 s and with three signals at 0.3 s. Each gave `cdp 9346 listening after: False` and all five `--out` files
(`rvf1-verifier/double-sigterm.txt`). With a real Chrome under `uv run` on CDP port 9341, two SIGTERMs to the whole
process group 0.3 s apart gave, at commit d7b763b7 (`rvf1-verifier/group-double-sigterm.txt`):

```
uv run exit=143 after 3.3 s
listening 2 s after exit: none
processes with the scratch folder after: none
--out files: ['focus-samples.json', 'headers.jsonl', 'probe-abx.jsonl', 'results.json', 'transcript.txt']
```

Two signals 0.6 s apart gave `uv run exit=143 after 3.2 s` and the same three lines after it. Main's harness (5aee27ca) under the same two signals 0.3 s apart left
`listening 2 s after exit: [9341]`, its Chrome processes still running, and `--out files: none`.

### Taken web ports

At commit 2bf56117, a full run on CDP port 9335 and web port 8771 (`r1-coder/port-taken.txt`):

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

Nothing listened on 9335 after either run. At commit 1fffd083 each of the ten web ports 8781-8790, held in turn at
127.0.0.1 and at ::1, stopped the run: each of the 20 runs printed `SETUP ERROR: web ports 8781-8790 must be free`,
exited 2 within 1 s and started no Chrome (`r2-verifier/port-taken-branch.txt`). Main's harness with 127.0.0.1:8790
held started Chrome on 9341 within 1 s (`r2-verifier/port-taken-main.txt`).

### Unit and integration tests

On main's harness the new test file gives `8 failed, 2 passed` (`r1-coder/red.txt`). The two that pass there are the
first-port case of the taken-port test (`[0-127.0.0.1]`) and the test that a taken port 10 above does not stop the
run. Each fix wave landed its test before its fix, and each test failed on the tree before the fix: the empty
`--only` test with `assert 1 == 2` (`r2-verifier/red-reason.txt`), and the two-SIGTERM test with
`assert (143, [36881]) == (143, [])`, its stand-in Chrome still on the CDP port (`rvf1-coder/red.txt`). The full
suite at commit fbe6986c gives `1221 passed` (`rvf1-coder/unit.txt`). The gatekeeper ran `git merge origin/main`
at commit 7d1e2942 (`Already up to date`: the branch already contains origin/main 5aee27ca), and the full suite
there gives `1221 passed in 58.25s`, `exit=0` (`rebased-tests.txt`).

The full integration run at commit d7b763b7, which has the same `t_abx.py` and abx code as fbe6986c and as the
merged head, reports the same counts as main's last runs
(`evidence/issues/149-wait-popup-flake/rvf1-verifier/integration.txt`), with the screen locked
(`rvf1-verifier/integration.txt`):

```
SUMMARY: 308 PASS, 0 FAIL, 23 not exercised, 1623 INFO; exit 0
```

Each of its 23 NOT-EXERCISED lines says `screen locked`. The full runs at commits 8fbe7299 and 1fffd083 gave the
same counts (`r1-verifier/integration.txt`, `r2-verifier/integration.txt`).

## Decisions made without you

Recorded in `DECISIONS.md`, in the first coder's entry for issue #456 (r1) and in the entry for its review fix wave:

- The seconds are printed for the functions `--only` runs. The full run gets no new timing: its checks sit inline in
  `run_checks`, and timing each one would touch the lines that the check-by-name change (#374, PR #480) rewrites.
- A run stopped with SIGTERM exits 143.
- The port guard connects to 127.0.0.1 and to ::1, because six of the ten check servers bind ::1.
- The unit tests call `main` inside the pytest process, and `main` leaves SIGTERM at `SIG_IGN` once it returns
  (`rvf1-coder/sigterm-leak-after.txt`). An autouse fixture in `test_it_run.py` puts back the SIGTERM handler that
  the process had before each test, and a pytest process that runs the file ends with SIGTERM at its default
  (`rvf1-coder/sigterm-after-pytest.txt`).

## Test lines changed after the tests commit

The fix commit changes 23 lines of `stealth-check/t_abx.py` (`r1-coder/tests-diff.txt`). The verifier (r1) ruled them
accepted in `DECISIONS.md` ("Ruling: the #456 changed lines in stealth-check/t_abx.py"), which closes finding C456-1.
The empty-`--only` fix changes one `t_abx.py` line that the fix commit added, and the verifier (r2) ruled it accepted
("Ruling: the #456 fix wave's changed line"). The second-SIGTERM fix wave adds one line to `t_abx.py` and 37 lines
to `test_it_run.py`, and removes none (`rvf1-coder/tests-diff.txt`). No line under `abx/tests` is removed or changed
after the tests commit. At the gatekeeper the branch has no merge commit, and the branch's own commits remove or
change 24 `t_abx.py` lines: the 23 that the r1 ruling covers and the one that the r2 ruling covers (`gates.txt`).

## Unproven or not exercised

- Focus and frontmost checks: the screen was locked for every run (`r1-coder/screen-state.txt`,
  `r2-verifier/screen-state.txt`, `rvf1-verifier/screen-state.txt`), so they report NOT-EXERCISED. The diff moves
  the harness's frontmost-app note from `run_checks` to `main`. It changes no abx code.
- A SIGTERM during an abx command leaves that command's python running after its `uv run` is killed. In 3 trials
  nothing listened 30 s later; whether such a process can relaunch Chrome after the cleanup is not shown
  (`r1-verifier/uv-orphan.txt`, `r1-verifier/sigterm-abxstart.txt`, nit V456-2).

## Deferred

None. The last verifier (rvf1-verifier) and the last reviewer (r2-review) have no `blocking` or `should-fix` finding
open, so no follow-up issue was filed.

## Nits

- `--only check_focus` and `--only check_back_into_hold` end in a TypeError traceback and exit 1, because those
  functions take arguments. The cleanup still runs and nothing is left listening (C456-2,
  `r2-review/only-arg-check.txt`).
- The test's driver reads the stand-in Chrome's `ready` line with no time limit, so a stand-in that cannot bind its
  port would hang the test. No run showed it (C456-3).
- A SIGTERM during an abx command leaves that command's python running after its `uv run` is killed (V456-2, listed
  under "Unproven or not exercised").
- The full run prints no per-check seconds; only `--only` runs do (V456-3, recorded in `DECISIONS.md`).
- For an empty name (`--only ''` or `--only ','`) the `SETUP ERROR` line ends after the colon and names nothing
  (CF456-1, `r2-verifier/only-empty.txt`).
- REPORT.md and the PR body said commit fbe6986c had no full integration run (VF456-1, RV2-1). The gatekeeper
  updated both to cite `rvf1-verifier/integration.txt`.

## Gatekeeper

`gate.py` on each verdict (`gates.txt`): the r1 coder's verdict fails on its unruled test lines (C456-1), which the
r1 verifier's ruling has since accepted. The r1 verifier and r1 reviewer verdicts pass with fixes, and the fix waves
(rf1, rvf1) closed their should-fix findings. Every later verdict passes: rf1-coder, r2-verifier, rvf1-coder,
rvf1-verifier and r2-review. Spot checks: `rvf1-verifier/integration.txt` ends
`SUMMARY: 308 PASS, 0 FAIL, 23 not exercised, 1623 INFO; exit 0` with 23 NOT-EXERCISED lines, all lock-forced;
`rvf1-verifier/group-double-sigterm.txt` (raw folder copy) gives `listening 2 s after exit: none` for both branch
runs and `listening 2 s after exit: [9341]` for main; `r2-review/unit.txt` ends `1221 passed`, `exit=0`.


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

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks"], "blocking": 0, "should_fix": 1, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 8fbe7299, -n 12: 1219 passed | pass | `r1-verifier/unit.txt` |
| abx/tests/test_it_run.py serially, 3 runs: 10 passed each | pass | `r1-verifier/unit-it-run-serial.txt` |
| red: the new tests against main's harness (git archive of tests commit 65035faa; its t_abx.py equals origin/main 5aee27ca): 8 failed, 2 passed | pass | `r1-verifier/red.txt` |
| integration t_abx.py at 8fbe7299, CDP 9335 / web 8771-8780, screen locked, load 7.81 at start: SUMMARY: 308 PASS, 0 FAIL, 23 not exercised, 1623 INFO; exit 0 (main's last runs: the same counts); all 23 NOT-EXERCISED lines say screen locked; nothing listening on 9335 or 8771-8781 after | pass | `r1-verifier/integration.txt` |
| issue proof: --only check_wait_popup at 8fbe7299 (CDP 9341, web 8781): one PASS line, `INFO check_wait_popup — took 13.7 s`, `SUMMARY: 1 PASS, 0 FAIL, 0 not exercised, 1 INFO; exit 0`, 5 abx commands in its transcript, nothing listening after | pass | `r1-verifier/only-wait-popup.txt` |
| issue proof: SIGTERM once Chrome listens, to the harness python (sigterm-branch-python.txt) and to uv run (sigterm-branch-uv.txt): uv run exit=143, nothing listening on 9341 or 8781-8791, no process with the scratch folder | pass | `r1-verifier/sigterm-branch-python.txt` |
| issue proof: SIGTERM to the whole process group 158 s in, while check_caps' server listened on [::1]:8783: exit 143, nothing listening 2 s and 20 s later | pass | `r1-verifier/sigterm-branch-group-checkserver.txt` |
| issue proof: each of the ten web ports 8781-8790 held in turn at 127.0.0.1 and at ::1 (20 runs): each `SETUP ERROR: web ports 8781-8790 must be free; in use: <that port>`, exit 2 within 1 s, CDP 9341 not listening, no Chrome, no transcript | pass | `r1-verifier/port-taken-branch.txt` |
| boundary: web+10 (8791) held: the branch run starts (Chrome on 9341), and SIGTERM then leaves only the holder listening | pass | `r1-verifier/port-above-range-branch.txt` |
| main-vs-branch, same reproductions on main's harness: --only check_wait_popup is `error: unrecognized arguments` (exit 2); SIGTERM once Chrome listens leaves Chrome on 9341 and the probe server on 8781; with 8790 held main starts Chrome anyway. The branch does better on all three; nothing main does better | pass | `r1-verifier/sigterm-main-python.txt` |
| tests-untouched: git diff 65035faa..8fbe7299 -- abx/tests stealth-check/t_abx.py: no abx/tests file changes; 23 removed or changed t_abx.py lines, no merge commit; ruled accepted in DECISIONS.md (Ruling: the #456 changed lines) | pass | `r1-verifier/tests-diff.txt` |
| focus and frontmost checks | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before every Chrome run; integration.txt's 23 NOT-EXERCISED lines are lock-forced |

Findings:
- **V456-1** (should-fix) `--only ''` (an agent passing `--only "$CHECKS"` with an empty variable) starts the full run, about 44 min, instead of a SETUP ERROR. An empty name inside a list (`check_wait_popup,`) is already refused. — only-empty.txt: args=[--only ], Chrome listening on 9341 2 s in, the run going through run_checks until the verifier's SIGTERM; only-edge-branch.txt: 'check_wait_popup,' gives SETUP ERROR, exit 2

Nits:
- **C456-2** Reproduced: `--only check_focus` and `--only check_back_into_hold` end in a TypeError traceback, exit 1, no SUMMARY line; the cleanup runs and nothing is left listening. — only-edge-branch.txt
- **V456-2** On SIGTERM during an abx command, subprocess.run SIGKILLs uv, and uv's child (the abx python) outlives it, reparented to pid 1. In 3 trials stopped the moment that child existed, nothing listened 30 s later; whether an orphan that reaches chrome.ensure after the cleanup can relaunch Chrome is not shown. — uv-orphan.txt (child pid 74496 has ppid 1 after kill -9 of its uv); sigterm-abxstart.txt (3 of 3: nothing listening 30 s later)
- **V456-3** The full run prints no per-check seconds; only --only runs do. The coder deferred it until PR #480 (check by name) lands, recorded in DECISIONS.md. The old runner scripts' `file.py:func` mode (a repro function in an evidence file) has no --only equivalent, so ad hoc repro runners may still be copied. — integration.txt has no `took` lines; evidence/issues/359-shop-journey/r1-coder/run_check.py docstring

### rf1-coder — coder (fix wave after r1-verifier; folder rf1-coder) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (fix wave after r1-verifier; folder rf1-coder)", "failed_checks": [], "not_exercised": ["integration t_abx.py full run", "focus and frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 2392cfa4's tree (test commit a3f6ccc8 + the t_abx.py fix), -n 12: 1220 passed (r1: 1219, plus the new test) | pass | `rf1-coder/unit.txt` |
| abx/tests/test_it_run.py serially on the same tree: 11 passed | pass | `rf1-coder/unit-it-run-serial.txt` |
| tests-untouched: git diff 65035faa 2392cfa4 -- abx/tests stealth-check/t_abx.py has the same 23 removed or changed lines as at df88cea8, already ruled in DECISIONS.md; the fix wave adds 7 lines to abx/tests and changes one t_abx.py line that the tests commit does not have (added by 2bf56117); no merge commit | pass | `rf1-coder/tests-diff.txt` |
| integration t_abx.py full run | not-exercised | the fix-wave brief says no full t_abx.py run here; the r2 verifier runs it |
| focus and frontmost checks | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before each reproduction run |

Nits:
- **CF456-1** For an empty name (`--only ''`, or `check_wait_popup,`) the SETUP ERROR line ends after the colon and names nothing, so the reader has to work out that the name was empty. — only-empty-after.txt: `SETUP ERROR: --only: not a check function in t_abx.py: ` followed by nothing; r1-verifier/only-edge-branch.txt shows the same for `check_wait_popup,`

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 1fffd083, -n 12: 1220 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| fix wave's new test test_only_with_an_empty_name_list_is_refused: red on a3f6ccc8's tree (t_abx.py before the fix), `assert 1 == 2` from main() running the full run; green at HEAD, test_it_run.py 11 passed | pass | `r2-verifier/red-green.txt` |
| V456-1 at HEAD: `--only ''` and `--only ','` each print `SETUP ERROR: --only: not a check function in t_abx.py`, exit 2 after 0.2 s, nothing listening on 9341 or 8781-8790, no process with the scratch folder; on 2bf56117 (before the fix) the same `--only ''` had Chrome on 9341 1.1 s in | pass | `r2-verifier/only-empty.txt` |
| issue proof at HEAD: --only check_wait_popup (CDP 9341, web 8781): one PASS line, `INFO check_wait_popup — took 13.2 s`, `SUMMARY: 1 PASS, 0 FAIL, 0 not exercised, 1 INFO; exit 0`, nothing listening after; main: `error: unrecognized arguments`, exit 2 | pass | `r2-verifier/only-wait-popup.txt` |
| issue proof at HEAD: SIGTERM to the harness python once Chrome listens on 9341: uv run exit=143, nothing listening on 9341 or 8781-8791 2 s after, no process with the scratch folder; main, same command: exit 143 and Chrome still on 9341, the probe server still on 8781 (stopped by the verifier afterwards) | pass | `r2-verifier/sigterm-branch-python.txt` |
| issue proof at HEAD: each of the ten web ports 8781-8790 held in turn at 127.0.0.1 and ::1 (20 runs): 20 `SETUP ERROR: web ports 8781-8790 must be free` lines, each run exit 2 within 1 s, CDP 9341 not listening, no Chrome, no transcript; main with 127.0.0.1:8790 held starts Chrome on 9341 within 1 s | pass | `r2-verifier/port-taken-branch.txt` |
| main-vs-branch regression run, same reproductions on main 5aee27ca (git archive): --only '' and --only check_wait_popup are argparse errors, exit 2; SIGTERM leaves Chrome and the probe server; a held 8790 does not stop main's run. The branch does as well or better on each; nothing main does better | pass | `r2-verifier/sigterm-main-python.txt` |
| integration t_abx.py at 1fffd083, CDP 9335 / web 8771-8780, screen locked, load 7.59 at start: `SUMMARY: 308 PASS, 0 FAIL, 23 not exercised, 1623 INFO; exit 0`, the same counts as r1 at 8fbe7299; all 23 NOT-EXERCISED lines say screen locked; nothing listening on 9335 or 8771-8781 after | pass | `r2-verifier/integration.txt` |
| tests-untouched: git diff 65035faa..HEAD -- abx/tests stealth-check/t_abx.py: the same 23 removed or changed t_abx.py lines as at df88cea8 (ruled by r1); the fix wave adds 7 test lines and changes one t_abx.py line added after the tests commit, ruled accepted in DECISIONS.md (Ruling: the #456 fix wave's changed line); no merge commit | pass | `r2-verifier/tests-diff.txt` |
| focus and frontmost checks | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before every Chrome run; integration.txt's 23 NOT-EXERCISED lines are lock-forced |

Nits:
- **CF456-1** Confirmed from the coder's report: for `--only ''` the SETUP ERROR line ends after the colon, and for `--only ','` it ends in `, `; neither names the empty value. — only-empty.txt: `SETUP ERROR: --only: not a check function in t_abx.py: ` and `... t_abx.py: , `

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 2, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| abx/tests/test_it_run.py at 2ec714b4, serial: 11 passed in 7.96 s, slowest 2.14 s | pass | `r1-review/test-it-run.txt` |
| tests-untouched: 65035faa..HEAD has no merge commit, 0 removed lines under abx/tests, 23 removed or changed t_abx.py lines (the set the r1 ruling in DECISIONS.md accepts) plus the one fix-wave line the r2 ruling accepts | pass | `r1-review/tests-diff.txt` |

Findings:
- **R456-1** (should-fix) A second SIGTERM that lands while main's finally runs raises SystemExit inside the cleanup and skips the rest of it: the `pkill -9` by profile path, the `--out` copies and the `run dir:` line. The handler stays installed for the whole finally, which includes a 1 s sleep. A process-group SIGTERM can deliver two (one from the kernel, one forwarded by `uv run`); the verifier's one group run came out clean. With a stand-in Chrome that ignores SIGTERM, one signal leaves nothing listening and copies all five --out files; two signals 0.3 s apart leave the stand-in listening on the CDP port, copy no --out files and print no `run dir:` line. A real Chrome usually exits on the first pkill's SIGTERM, so the lost --out files are the likely real cost. — r1-review/double-sigterm.txt: signals=1 -> `cdp 9345 listening after: False`, `--out files: ['focus-samples.json', 'headers.jsonl', 'probe-abx.jsonl', 'results.json', 'transcript.txt']`; signals=2 -> `cdp 9345 listening after: True`, `processes with the scratch folder after: 47164 ... --user-data-dir=...`, `harness output after the signal ...: ''`, `--out files: none` (script: r1-review/double_term.py)
- **R456-2** (should-fix) REPORT.md and the PR body still describe the r1 coder's state. They say the 23 changed t_abx.py lines 'need the r1 verifier's ruling (finding C456-1)', which DECISIONS.md now records as accepted; they give 1219 unit tests where the head gives 1220; they omit the fix wave for `--only ''` (V456-1) and the r1 and r2 verifier rows. A reader of the PR sees an open blocking finding that is closed. — REPORT.md:84 `They need the r1\nverifier's ruling (finding C456-1).`; REPORT.md:97 the only `###` round is `r1-coder`; r2-verifier/verdict.json `full unit suite at 1fffd083, -n 12: 1220 passed`

### rvf1-coder — coder (review fix wave 1; folder rvf1-coder) round 1

gate: `{"gate": "pass", "stage": "07-review-fix", "round": 1, "role": "coder (review fix wave 1; folder rvf1-coder)", "failed_checks": [], "not_exercised": ["integration t_abx.py full run", "focus and frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at fbe6986c, -n 12: 1221 passed (1220 at b1471d61, plus the new two-SIGTERM test) | pass | `rvf1-coder/unit.txt` |
| abx/tests/test_it_run.py serially at fbe6986c, 3 runs: 12 passed each, exit 0 | pass | `rvf1-coder/unit-it-run-serial.txt` |
| tests-untouched: git diff b1471d61 HEAD -- abx/tests stealth-check/t_abx.py removes no line and adds 37 lines to test_it_run.py and one to t_abx.py; against the tests commit 65035faa, test_it_run.py has 44 added and 0 removed lines, and t_abx.py's 23 removed or changed lines are the set the r1 ruling in DECISIONS.md accepts; no merge commit | pass | `rvf1-coder/tests-diff.txt` |
| integration t_abx.py full run | not-exercised | the review fix-wave brief says no full t_abx.py run here; the verifier after this wave runs it |
| focus and frontmost checks | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before the reproduction runs; no run here starts a real Chrome |

### rvf1-verifier — verifier (re-check after review fix wave 1; folder rvf1-verifier) round 1

gate: `{"gate": "pass", "stage": "07-review-fix-verify", "round": 1, "role": "verifier (re-check after review fix wave 1; folder rvf1-verifier)", "failed_checks": [], "not_exercised": ["focus and frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R456-1 fixed, the reviewer's script (r1-review/double_term.py, copied with the gap as a parameter), stand-in Chrome that ignores SIGTERM, CDP 9346, web 8781: at b1471d61 (git archive, before the fix) two signals 0.3 s apart leave `cdp 9346 listening after: True`, the stand-in alive, no `run dir:` line and `--out files: none`; one signal there is clean. At HEAD d7b763b7, two signals at gaps 0.0, 0.05, 0.3, 0.6 and 0.9 s and three signals at 0.3 s each give `cdp 9346 listening after: False`, `processes with the scratch folder after: none`, the `run dir:` line and all five --out files | pass | `rvf1-verifier/double-sigterm.txt` |
| R456-1 with a real Chrome through uv run: SIGTERM to the whole process group once Chrome listens on 9341, then again 0.3 s and (second run) 0.6 s later. The second killpg succeeded each time, so the group was still alive, and uv run exited 1.1 s after the first signal, the length of the cleanup with its 1 s sleep. Each run: `uv run exit=143`, nothing listening on 9341 or 8781-8790 2 s after, no process with the scratch folder, all five --out files, the `run dir:` line. Main's harness (5aee27ca, git archive), same command: exit 143 at the first signal, `listening 2 s after exit: [9341]`, the Chrome processes still running, `--out files: none` (stopped by the verifier afterwards) | pass | `rvf1-verifier/group-double-sigterm.txt` |
| R456-1's new test: red on 971ae7ac's tree (git archive: the test without the fix) with `assert (143, [36832]) == (143, [])`, the stand-in still on its CDP port; green at HEAD, test_it_run.py serially 3 runs, 12 passed each, exit 0 | pass | `rvf1-verifier/red-green.txt` |
| R456-2 fixed: report.py regenerated on the committed evidence (this round's folder held aside) gives tables identical to REPORT.md from `### r1-coder` on, with the r1-verifier, rf1-coder, r2-verifier, r1-review and rvf1-coder rows. The prose above them names the two DECISIONS.md rulings as accepted, the V456-1 and R456-1 fix waves and 1221 tests; `1219`/`1220`/`not yet ruled`/`awaiting` appear only in report.py's per-round tables quoting each round's own verdict. The PR #482 body is 35 lines, headings Why / What changed / Scope / Tradeoffs / Blast Radius / Verification in order, gives 1221 tests, the empty --only fix and the two-SIGTERM fix, and none of the stale phrases | pass | `rvf1-verifier/r456-2-report.txt` |
| full unit suite at HEAD d7b763b7, -n 12: 1221 passed in 58.29 s, exit 0 | pass | `rvf1-verifier/unit.txt` |
| integration t_abx.py at HEAD d7b763b7, CDP 9340 / web 8771-8780, screen locked, load 5.69 at start: `SUMMARY: 308 PASS, 0 FAIL, 23 not exercised, 1623 INFO; exit 0`, the same counts as r2 at 1fffd083 and r1 at 8fbe7299; all 23 NOT-EXERCISED lines say screen locked; the `run dir:` line printed; nothing listening on 9340 or 8771-8781 after | pass | `rvf1-verifier/integration.txt` |
| tests-untouched: no merge commit in 65035faa..HEAD; this fix wave (b1471d61..HEAD) adds 37 lines to abx/tests/test_it_run.py and one to stealth-check/t_abx.py and removes none, so it needs no ruling; since the tests commit, abx/tests has 44 added and 0 removed lines, and t_abx.py's 23 removed or changed lines are the set the r1 ruling accepts | pass | `rvf1-verifier/tests-diff.txt` |
| main-vs-branch regression run for the changed path: the same two-group-SIGTERM reproduction on main 5aee27ca leaves Chrome on 9341 and copies no --out file; the branch leaves nothing and copies all five. Nothing main does better | pass | `rvf1-verifier/group-double-sigterm.txt` |
| focus and frontmost checks | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before the integration run and before the group-SIGTERM runs; integration.txt's 23 NOT-EXERCISED lines are lock-forced |

Nits:
- **VF456-1** REPORT.md and the PR body say commit fbe6986c has no full integration run yet. This round ran one at d7b763b7 (fbe6986c plus evidence only): `SUMMARY: 308 PASS, 0 FAIL, 23 not exercised, 1623 INFO; exit 0`. The next agent that regenerates REPORT.md should update those two sentences and the PR bullet. — integration.txt: `SUMMARY: 308 PASS, 0 FAIL, 23 not exercised, 1623 INFO; exit 0`; REPORT.md:136 `No full run has been made at commit fbe6986c yet.`

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 9982fca3, -n 12: 1221 passed in 58.27 s, exit 0 | pass | `r2-review/unit.txt` |
| abx/tests/test_it_run.py at 9982fca3, serial: 12 passed in 9.84 s, slowest 2.14 s, exit 0 | pass | `r2-review/test-it-run.txt` |
| tests-untouched: no merge commit in 65035faa..HEAD; abx/tests has 0 removed lines since the tests commit; t_abx.py's 23 removed or changed lines are the set the r1 ruling in DECISIONS.md accepts (plus the added line the r2 ruling covers); the rvf1 fix wave since b1471d61 removes 0 lines and adds 38 | pass | `r2-review/tests-diff.txt` |

Nits:
- **RV2-1** The rvf1 verifier's nit VF456-1 is still open. REPORT.md and the PR body say commit fbe6986c has no full integration run, but rvf1-verifier/integration.txt is a full run at d7b763b7, which has the same abx and stealth-check code as fbe6986c and as HEAD 9982fca3. A reader undercounts the verification; nothing in the code is affected. — REPORT.md:136 `No full run has been made at commit fbe6986c yet.`; REPORT.md:166 `The full integration run at commit fbe6986c: not run in the second-SIGTERM fix wave`; PR body `Commit fbe6986c, which adds one line to the cleanup, has no full run yet.`; rvf1-verifier/integration.txt line 2 `# HEAD d7b763b7` and `SUMMARY: 308 PASS, 0 FAIL, 23 not exercised, 1623 INFO; exit 0`; `git diff --stat fbe6986c 9982fca3 -- abx stealth-check README.md` prints nothing
