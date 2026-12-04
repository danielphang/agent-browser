Closes #24

# Issue #24: abx is macOS-only — document it and fail clearly elsewhere

## What changed
- `abx/abx/cli.py`: 3-line guard at the top of `main()` (after argument parsing). On a non-darwin platform it prints `error: abx supports macOS only (this is <platform>); see issue #24` and exits 1, before any state, lock, log or Chrome is touched. Before this, other OSes crashed mid-command with `FileNotFoundError: lsappinfo`.
- `README.md` (requirements), `skills/browser/SKILL.md` (setup: stop and tell the user), `DESIGN-abx.md` (header): now say macOS only, and why.
- New test `abx/tests/test_platform.py` (linux, win32): exit 1, line 1 is the error, `chrome.ensure` never called. No existing test changed. No CDP method added, so DECISIONS.md and TELLS.md are unchanged.

## Proof
| check | result | evidence file |
|---|---|---|
| new test fails before the fix (coder) | fail as expected (Chrome reached on an unsupported OS) | r1-coder/red.txt |
| new test fails before the fix (verifier re-ran it on the tests-commit tree) | 2 failed, as expected | r1-verifier/red-recheck.txt |
| full unit suite (coder / verifier / reviewer) | 111 passed | r1-coder/unit.txt, r1-verifier/unit.txt, r1-review/unit.txt |
| no existing test changed; only test_platform.py added | pass | r1-verifier/test-diff.txt, r1-review/static-checks.txt |
| simulated linux/freebsd14/cygwin run through cli.main | line 1 is the error, exit 1, nothing written to ABX_HOME; `--help` and usage errors (exit 2) still work | r1-verifier/non-macos-sim.txt |
| README claim "on Windows it fails earlier, importing fcntl" | reproduced (ModuleNotFoundError at cli.py:5) | r1-verifier/windows-fcntl-sim.txt |
| macOS still works end to end on a throwaway Chrome (port 9347), local probe pages | open/text/snapshot all ok, webdriver=false, cdpEver=false | r1-verifier/darwin-e2e.txt |
| PR CI (macos-latest unit job) | pass | r1-verifier/ci.txt |
| no new CDP call in the diff | pass | r1-review/static-checks.txt |
| docs diff | pass | r1-coder/doc-diff.txt |
| gates for every verdict | coder pass, verifier pass (1 nit), reviewer pass (2 nits) | gates.txt |
| full unit suite after rebasing on main | 111 passed | rebased-tests.txt |

## Unproven / not exercised
- Behaviour on a real Linux or Windows host: none was available. It was simulated only, by setting `sys.platform` and by blocking the `fcntl` import.
- Integration test `stealth-check/t_abx.py`: not run, because another lane is using its ports. macOS behaviour did not change, and the verifier's darwin end-to-end run covers it.
- Focus restore during the darwin run: the screen was locked, so focus/blur log lines mean nothing there. The change does not touch the focus code.

## Deferred items (nits only, no should-fix)
- R1 / reviewer: the `win32` case in test_platform.py tests a path real Windows never reaches, because `import fcntl` fails first. It still passes. Optional fix: swap it for `freebsd14`.
- V1 / R2 / verifier+reviewer: SKILL.md says to stop on `error: abx supports macOS only`. On Windows the agent gets an fcntl traceback instead. The sentence before it ("abx runs on macOS only") already covers that case.

## Decisions made without you
- Added the fail-fast guard as well as the docs, although the issue only asked for docs. It costs 3 lines and replaces a confusing traceback with a one-line `error:`. It exits 1 (the `error:` line convention), not 2 (usage error).
- Left Windows to fail at `import fcntl` rather than adding import-time handling for an OS that is not supported.
- The gatekeeper merged with the nits above unfixed.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SCTd1ZDCFZrWSTTpdRWBxU
