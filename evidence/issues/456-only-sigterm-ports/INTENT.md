# #456 intent

**Goal.** `stealth-check/t_abx.py` gets three fixes:

1. `--only check_a,check_b` runs those check functions alone, in that order, and prints the seconds each took. It
   reports only what those functions check: no end-of-run `FAIL … not reported` lines for the other names. A name
   that is not a `check_` function in the script is a `SETUP ERROR` (exit 2) before anything starts.
2. A run stopped with SIGTERM runs the same cleanup as a normal exit: it stops its Chrome and its probe server, so
   nothing is left listening on the CDP port or the web ports.
3. Before it starts anything, the run checks all ten of its web ports (`ABX_IT_WEB_PORT` and the nine above it) and
   exits 2 with `SETUP ERROR` naming each taken port. The CDP-port guard and the docstring say ten, not six.

**Out of scope.** The check lists and `check()` calls (#374, PR #480), how `run_checks` orders its checks, timing for
the full run's checks, and abx itself. The ad hoc `run_check.py` copies already under `evidence/` stay as they are.

**Done when / proof.**
- Unit tests in `abx/tests/test_it_run.py`, red on main's harness, green on the branch.
- `t_abx.py --only check_wait_popup` on lane A ports prints that check's line, its seconds and a SUMMARY, and nothing
  else (saved run).
- A run stopped with SIGTERM while its Chrome is up leaves nothing listening on its CDP port or any of its ten web
  ports, and no process with its profile path (saved run, before and after).
- A run with one of its ten web ports taken exits 2 with `SETUP ERROR` and starts no Chrome (saved run).
- The full integration run on the branch reports as main does.

**Tier.** small: one script, easy to undo, no abx or CDP change.
