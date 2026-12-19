# #172 intent (coder r1, burn-down loop 4)

**Goal.** `profile_settings` (abx/abx/cli.py) checks and normalizes the profile settings once, at the boundary, so
the rest of abx sees one port number and one absolute profile dir. A non-numeric `ABX_PORT` (`92x2`, empty) is a
usage error: `error: ABX_PORT=92x2 is not a port number`, exit 2, Chrome untouched, not a traceback and exit 1. A
relative `ABX_PROFILE` or profiles.json `dir` is taken from the directory abx runs in, and that absolute path is the
one the everyday-Chrome guard checks and the one `open -na` passes to Chrome (whose cwd is `/`).

**Out of scope.** Port range checks (a 6-digit port still reaches Chrome as today); `ABX_HOME`, which abx alone
reads from its own cwd; empty-string env values beyond `ABX_PORT`; `check_profile`'s `resolved()` calls (they also
equate symlinks and the /System/Volumes/Data firmlink, not only relative paths, so the issue's "they then go" does
not hold); new CDP methods (none); real websites; port 9222, `~/.agent-chrome` and the everyday Chrome.

**Done when / proof.**
- Unit, `abx/tests/test_profiles.py`, no Chrome, red at the tests commit and green on the fix: `ABX_PORT='92x2'` and
  `''` raise `Fail` code 2 (also with a profile name, and `'9²22'`, which `str.isdigit` accepts and `int` rejects);
  `ABX_PROFILE='rel'` from cwd X gives `Run.profile == X/rel`; a cwd-relative spelling of the default data dir
  gets exit 2; `cli.main(["snapshot"])` with `ABX_PORT=92x2` prints exactly `error: ABX_PORT=92x2 is not a port
  number` and exits 2 without touching Chrome.
- Real CLI: `ABX_HOME=<scratch> ABX_PORT=92x2 abx snapshot` prints that line, exit 2 (main: traceback, exit 1).
- Real Chrome (throwaway, port 9335, branch only): `abx snapshot` with a relative `ABX_PROFILE` from a scratch cwd
  launches Chrome whose `ps` command line holds the absolute `--user-data-dir=<scratch>/<rel>`. Main is not run with
  a relative profile: from cwd `/` its relative path could reach the everyday data dir.
- Full unit suite green; one integration run (lane A).

**Tier.** small: one function in one module, a usage-error path and a path normalization, easy to revert. No CDP
method, no real site, so no acceptance run.

## Design
- Data shape: `profile_settings(env, name, home) -> (absolute Path, int port, str agent)`.
- One owner for "is ABX_PORT a number": a single `str.isdecimal()` check at the top of `profile_settings`, before
  the name branch. The named branch's `not env["ABX_PORT"].isdigit() or` goes; its contradiction check then only
  compares numbers. `isdecimal` because every decimal string parses with `int`, while `isdigit` also accepts
  superscript digits that `int` rejects.
- One owner for "which dir": `Path(profile).expanduser().absolute()` where the dir is built today. `absolute()`, not
  `resolve()`: it leaves every absolute path exactly as today (same argv for t_abx.py and t_profiles.py, same
  `Run.profile` in the existing tests) and only anchors a relative one to abx's cwd.
- Docs: README.md and DESIGN-abx.md name the non-numeric ABX_PORT usage error and the cwd rule for a relative dir.
