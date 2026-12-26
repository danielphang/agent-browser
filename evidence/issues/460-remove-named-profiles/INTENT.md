# Remove named profiles; ABX_PORT alone keeps the wrong-profile warning (#460)

**Goal.** abx names its Chrome two ways: `ABX_PROFILE` and `ABX_PORT`. The named route goes: the `--profile NAME`
flag, the `ABX_PROFILE_NAME` variable and the `$ABX_HOME/profiles.json` lookup they read, with their code, unit
tests, `stealth-check/t_profiles.py`, the skill sentence and the README rows. With the route goes the exemption that
let `ABX_PORT` alone skip the wrong-profile warning: abx then compares the running Chrome's profile with the default
`~/.agent-chrome` and warns on a mismatch. `DECISIONS.md` records the removal with the issue's reason.

**Out of scope.** A refusal to launch (the issue asks for none). The port range check (#238) and the `~name` crash
(#239), apart from saying which half of each the removal leaves open. The dated pages under `docs/` and the loop
walkthrough, which describe the project as it was. The lane instructions in `dev-skills/devel-loop-workflow` that
name `t_profiles.py` (workflow files change only through the Learning review).

**Done when / proof.**

- `abx --profile x snapshot` is an argparse usage error (exit 2, before any run starts), and
  `ABX_PROFILE_NAME=x abx snapshot` ignores the variable: abx uses `~/.agent-chrome`, port 9222 and agent `main`
  even with a `profiles.json` that names `x`. New unit tests, red on main. A search of `abx/abx/` finds no
  `profiles.json`, `ABX_PROFILE_NAME` or `any_profile`.
- Unit test: `ABX_PORT=<n>` alone, with the Chrome on that port running another profile, prints the warning line.
  It fails on main, where the line is missing.
- The kept checks keep a test each: the refusal of the everyday Chrome's data dir, the numeric check on `ABX_PORT`,
  and the warning line, now with `ABX_PROFILE` and `ABX_PORT`.
- On a throwaway Chrome (CDP 9340, scratch profile), `ABX_PORT=9340 abx snapshot` prints the warning on the branch
  and no warning on main (saved, both runs).
- `skills/browser/SKILL.md` and `README.md` no longer mention named profiles. The unit suite and
  `stealth-check/t_abx.py` pass.
- The PR says which part of the port range issue (#238) and the `~name` crash issue (#239) the removal
  leaves, and keeps both open.

**Tier.** Standard: `cli.py`, its tests, one integration script, docs; no CDP method, no new tell; a revert undoes
it. The coder writes the failing tests first and commits them alone.
