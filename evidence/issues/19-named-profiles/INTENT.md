# #19 Named profiles: `abx` profile registry

- **Goal**: one name picks a whole Chrome profile. `$ABX_HOME/profiles.json` maps a name to `{"dir": ..., "port": N}`;
  `ABX_PROFILE_NAME=work` or `abx --profile work <command>` uses that dir and port, and the agent name defaults to the
  profile name (so its window state is not shared with another Chrome). After connecting, abx reads the running
  Chrome's `--user-data-dir` (from `ps`, not CDP) and prints `warning: ...` when it is not the requested profile.
  The default Chrome data dir (`~/Library/Application Support/Google/Chrome`, or anything inside it) is refused
  with a usage error (exit 2, Chrome untouched), from the registry or from `ABX_PROFILE`.
- **Out of scope**: a command to create/list profiles (the file is edited by hand); changing launch flags; switching a
  running Chrome's profile; per-profile pacing (pacing stays per domain, shared: same user, same IP).
- **Done when / proof**:
  - unit tests (`abx/tests/test_profiles.py`): registry lookup via env and flag (flag wins), agent default, ABX_AGENT
    override, unknown name / missing registry / conflicting ABX_PORT or ABX_PROFILE / default Chrome dir -> exit 2
    before Chrome is touched, `ps` command-line parsing (paths with spaces, no flag = default dir), mismatch warning
    printed / not printed (symlinked path counts as a match). Red run on main, green after.
  - live proof (`stealth-check/t_profiles.py`, throwaway profiles on ports 9336/9337, local probe page): two named
    profiles side by side, each `abx --profile <name> open` lands in the Chrome whose `ps` shows that profile's
    user-data-dir, separate agent state files; a registry entry pointing at the other profile's port prints the
    mismatch warning. Lane rule: integration is lane A only, so if this coder is not lane A the live run is
    `not-exercised` and the script is left for the verifier.
- **Tier**: standard (cli + chrome modules, a new persisted config file, no new CDP method, no stealth change: `ps` is
  outside the browser).
