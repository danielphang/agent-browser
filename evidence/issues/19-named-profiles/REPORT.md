Closes #19

# #19 Named profiles: report

## What changed
- `abx/abx/cli.py`: global `--profile NAME` (it comes before the command) and `ABX_PROFILE_NAME`. `profile_settings()` looks the name up in
  `$ABX_HOME/profiles.json` (`{"name": {"dir": ..., "port": N}}`) and sets the dir, the port and the default agent name.
  It exits 2 before touching Chrome for an unknown name, a malformed entry, an `ABX_PORT`/`ABX_PROFILE` that contradicts
  the entry (ports compared as numbers), or the everyday Chrome data dir. `is_default_data_dir()` catches every spelling
  of that dir: any case, `..`, `//`, symlinks and the `/System/Volumes/Data` firmlink.
  After connecting, `Run.check_profile()` prints a `warning:` on line 2 when the Chrome on the port runs another
  `--user-data-dir`. `ABX_PORT` alone (a Chrome you started yourself) skips this check.
- `abx/abx/chrome.py`: `user_data_dir(port)` reads the listening Chrome's `--user-data-dir` with `lsof`/`ps`, outside the
  browser. No CDP method is added, so there is no new tell. Also adds `DEFAULT_DATA_DIR`.
- Tests: `abx/tests/test_profiles.py` (tests commit b8fcc25, plus 5 tests added in the fix wave). New live proof script
  `stealth-check/t_profiles.py`.
- Docs: README.md, skills/browser/SKILL.md, DESIGN-abx.md, DECISIONS.md ("Named profiles").

## Gates (`gates.txt`)
r1-coder pass · r1-verifier **fail** (V1: a case variant of the everyday dir was accepted; V2/V3 should-fix) ·
r2-coder pass (fix wave) · r2-verifier pass (nits V4-V6) · r1-review pass (nits RV1-RV5).

## Proof
| check | result | evidence file |
|---|---|---|
| red run on main before the change | pass | r1-coder/red.txt |
| red run of the 5 fix-wave tests before the fix | pass | r2-coder/red.txt |
| unit suite, 191 passed incl. CDP allowlist (verifier re-run) | pass | r2-verifier/unit.txt |
| unit suite, 191 passed (reviewer re-run) | pass | r1-review/unit.txt |
| tests after the tests commit: additions only, `t_abx.py` untouched | pass | r2-verifier/test-diff.txt |
| two named profiles side by side on throwaway Chromes 9336/9337, each agent in its own Chrome; stale entry warns on line 2 naming both dirs; `ABX_PORT` alone gives no warning; both default-dir spellings refused with nothing launched (16/16) | pass | r2-verifier/live-profiles.txt |
| V1 re-check: every spelling of the everyday dir refused, from env and from the registry; `~/.agent-chrome` and lookalike siblings accepted | pass | r2-verifier/repro-edges.txt |
| V2 re-check, live: hand-started Chrome on 9338 used with `ABX_PORT` alone gives no warning, real mismatches still warn | pass | r2-verifier/repro-hand-started-chrome.txt |
| V3 re-check: `ABX_PORT=09336` accepted, `9337` refused | pass | r2-verifier/repro-edges.txt |
| no automation tells on the probe in either profile or in the hand-started Chrome | pass | r2-verifier/tells.txt |
| `t_abx.py` integration regression: 49 PASS | pass | r2-verifier/integration.txt |
| diff adds no CDP method; docs updated | pass | r1-review/pr-files.txt |
| full unit suite on the branch rebased onto main | see file | rebased-tests.txt |

## Not proven / not exercised
- 3 focus checks in `t_abx.py` (frontmost app restored after launch, no focus steal, restore after new-tab click) did
  not run because the screen was locked (r2-verifier/frontmost-before.txt; integration.txt lines 4, 55, 57). This change
  does not touch focus code.
- No real-site acceptance run (no real sites in this loop; the change does not alter page behaviour).
- `ABX_PORT` alone on a Chrome running the everyday data dir: checked only with `user_data_dir` patched. A real
  everyday-dir Chrome was not started, and Chrome 136+ refuses the debugging port there anyway (V4/RV2).

## Deferred nits (no should-fix left)
- V4/RV2: `ABX_PORT` alone skips the default-dir check too. Option: still warn when `is_default_data_dir(actual)`.
- V5/RV1: a relative registry `dir` and a port out of range (e.g. -5) are accepted. Option: require `/` or `~` and
  1..65535. The same was already true of `ABX_PROFILE`.
- V6: `ABX_PORT=' 9336'` with spaces is refused as a contradiction (cosmetic).
- RV3: `t_profiles.py`/`t_abx.py` default `ABX_IT_BASE` to one session's scratchpad. Filed as a separate issue.
- RV4: `abx snapshot --profile work` is a usage error because the flag goes before the command. The docs show it there.
- RV5: `is_default_data_dir` computes `resolved(path)` twice.
- C3: the mismatch warning and the `ABX_PROFILE` contradiction check compare case-sensitively. This fails safe: you get
  a false warning, never a bypass.

## Decisions made without you
- A mismatch is a warning, not an error (as the issue says).
- An `ABX_PORT`/`ABX_PROFILE` that contradicts a named profile is an error (exit 2).
- The agent name defaults to the profile name.
- You edit the registry by hand. There is no `profiles` command.
- `ABX_PORT` alone means "whatever Chrome is on that port" and gives no warning (fix for V2, matches the README).
- The running profile is read with `ps`/`lsof`, not `Browser.getBrowserCommandLine`, which only answers when
  `--enable-automation` is set and is itself a tell (DECISIONS.md).
- Gatekeeper: the fix wave added 5 tests and 2 new values to an existing parametrize list in `test_profiles.py` after
  the tests commit. No assertion was removed or weakened (r2-verifier/test-diff.txt). I treated this as adding tests,
  not changing them, so it did not need a DECISIONS.md ruling.

Evidence root: `evidence/issues/19-named-profiles/` (branch issue/19-named-profiles).
