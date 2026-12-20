# #173 intent (coder r1, burn-down loop 4)

**Goal.** A slow network mount can no longer make every abx command hang. `chrome.chrome_pid` (abx/abx/chrome.py)
asks `lsof` for the pid listening on the debugging port with `-b`, so lsof skips the `stat`/`lstat`/`readlink`
calls that block on an unanswering mount (the issue saw `can't stat() smbfs file system /Volumes/.timemachine/...`
and lsof stuck past 120 s). If lsof still takes longer than 2 s, `chrome_pid` gives up and returns None, which both
callers already handle: `user_data_dir` skips the profile-mismatch warning and `restore_front` does not restore.

**Out of scope.** Caching the pid across calls within one command (each `chrome_pid` call during a stall costs up to
2 s, so an act that restores focus pays twice); other subprocess calls (`ps`, `lsappinfo`, `open`, `osascript`),
which do not walk the mount table; new CDP methods (none); real websites; port 9222, `~/.agent-chrome` and the
everyday Chrome.

**Done when / proof.**
- Unit, `abx/tests/test_focus.py`, red at the tests commit and green on the fix: with a fake `lsof` first on PATH
  that sleeps 20 s, `chrome_pid(port)` returns None in under 3 s; with a fake `lsof` that records its argv and
  prints a pid, `chrome_pid` returns that pid and lsof received `-b`.
- Real CLI against a throwaway Chrome (port 9351, scratch profile): with that sleeping fake `lsof` first on PATH,
  `abx snapshot` prints `ok` in about 3 s (main code at the tests commit: about 20 s). Without the fake, the real
  `lsof -b` still finds that Chrome's pid, so `check_profile` still warns on a profile mismatch.
- Full unit suite green; one integration run (lane A), since `restore_front` uses `chrome_pid`.

**Tier.** small: one function in one module, easy to revert. No CDP method, no tell (lsof runs on the Mac, pages
cannot see it), no real site, so no acceptance run.

## Design
- Data shape unchanged: `chrome_pid(port) -> int | None`.
- `subprocess.run(["lsof", "-b", "-nP", "-t", ...], timeout=2)`; `TimeoutExpired` returns None. The issue's `-w`
  is left out: `man lsof` says `-t` already selects it (r1-coder/lsof-man-b.txt). On POSIX,
  `subprocess.run` kills lsof and waits only for that pid, so a forked lsof child still stuck in the kernel does not
  hold the call open.
