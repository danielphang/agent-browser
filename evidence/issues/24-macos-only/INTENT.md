# #24 Linux/Windows support -> document "macOS only" (and fail clearly elsewhere)

- **Goal**: the issue itself defers real Linux/Windows support ("low priority until someone needs it; document
  'macOS only' until then"). So: make "macOS only" explicit where a user or agent would look (README requirements,
  the shipped skill's setup section, DESIGN-abx.md), and make abx say so on other platforms instead of crashing
  with a `FileNotFoundError: lsappinfo` traceback half-way through a command.
- **Out of scope**: any actual Linux/Windows port (xdotool/wmctrl focus restore, launching Chrome without `open -na`,
  `lsof` replacement, Windows `fcntl`). No CDP change, no browser behaviour change on macOS.
- **Done when / proof**:
  - unit test `test_main_refuses_non_macos` (abx/tests/test_platform.py): with `sys.platform` set to `linux`/`win32`,
    `cli.main([...])` exits 1 with line 1 `error: abx supports macOS only ...` and never calls `chrome.ensure`;
    red before the change (r1-coder/red.txt), green after (r1-coder/unit.txt).
  - full unit suite green; no pre-existing test changed (r1-coder/test-diff.txt).
  - doc diff shows the macOS-only note in README.md, skills/browser/SKILL.md, DESIGN-abx.md (r1-coder/doc-diff.txt).
- **Tier**: small (one module plus docs, trivially revertible). Integration run not needed: no browser behaviour
  changes on macOS (the guard is a `sys.platform` check before anything else runs).
- **Note**: on real Windows `import fcntl` at the top of cli.py fails before `main()` runs; the guard covers Linux
  (and any non-darwin POSIX). The docs cover Windows. Not proven on a real Linux/Windows host (none available).
