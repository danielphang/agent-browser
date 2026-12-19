# #271: t_abx.py finds the test Chrome's browser process, never a helper on the same profile

**Goal.** `chrome_main_pid()` in `stealth-check/t_abx.py` returns the pid of the test Chrome's browser process while
helper processes (renderer, GPU) with the same `--user-data-dir` run beside it. Today its `pgrep -f` pattern,
`MacOS/Google Chrome .*--user-data-dir=<profile>`, also matches `MacOS/Google Chrome Helper (Renderer) ... --user-data-dir=<profile>`
and returns the first pid it lists. When a helper holds the lower pid, "launch: exact Chrome flags" reads the helper's
argv and fails, and the focus monitor and the harness's own front-restore compare the front app with the helper.

**Smallest change.** Make the pattern require a flag right after the browser binary:
`MacOS/Google Chrome --.*user-data-dir=<profile>`. Helper binaries are named `Google Chrome Helper (...)`, so a
helper's argv never holds `MacOS/Google Chrome --`. The pattern still matches whatever order the flags come in.

**Out of scope.** abx itself (`abx/abx/*.py`). The cleanup `pkill -f user-data-dir=<profile>`, which is meant to kill
the helpers too. `t_focus2.py` and `t_launch.py`, whose patterns already require `--user-data-dir` right after the
binary.

**Done when / proof.**
- Tests first: a unit test in `abx/tests/test_it_focus.py` starts a process with a renderer helper's command line,
  then one with the browser's, both with the harness's `--user-data-dir`, and asserts `chrome_main_pid()` returns the
  browser's pid. Red before the change: `r1-coder/red.txt`.
- Real Chrome: a throwaway Chrome on port 9350 with renderers running. The old pattern matches the browser and its
  helpers; `chrome_main_pid()` returns one pid, the process listening on the CDP port, with no `--type=` in its argv
  (`r1-coder/real-chrome-pids.txt`).
- The branch's t_abx.py run (lane A2): "launch: exact Chrome flags" passes with no `--type=` flag
  (`r1-coder/integration.txt`).
- Unit suite green (`r1-coder/unit.txt`); tests diff after the tests commit (`r1-coder/tests-untouched.txt`).

**Tier.** Small: one line of the integration harness, easy to undo. The fix changes one existing
`stealth-check/t_abx.py` line after the tests commit, so it needs the r1 verifier's test-change ruling.
