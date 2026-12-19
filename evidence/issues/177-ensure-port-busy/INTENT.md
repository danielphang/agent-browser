# #177 intent (r1 coder)

**Goal.** `chrome.ensure` launches Chrome only when nothing listens on the port. Today any failure of the
1 s `/json/version` probe (a refused connection, a timeout, an HTTP error from another program) runs
`open -na "Google Chrome"`. A port held by another program costs 15 s per command and leaves a Chrome on the
agent profile without a debugging port, which then breaks every later command. A Chrome slow to answer gets
a stray window. After the fix:
- refused connection: launch, as today (unless a Chrome already runs the profile, below);
- something listens but has not answered within 1 s: keep polling, launch nothing;
- an answer that is not Chrome's `/json/version` (an HTTP error, HTML, JSON without the websocket URL, a
  reset, a non-HTTP banner): fail at once, naming the port and the pid and command that hold it;
- before launching, if `<profile>/SingletonLock` names a live process whose command line runs this profile:
  fail at once, naming that pid and the profile, since a launch would only open a window in it;
- these failures print as a plain `error: <reason>` line with exit 1, not `error: RuntimeError: …`.

**Out of scope.** Port range checks (#238). The lsof stall costs (#242). The launch flags and every CDP call
(no allowlist or tell change). Focus restore on the 15 s failure path: if the port never opened,
`restore_front` cannot find our Chrome's pid anyway (it asks `lsof` for the port's listener).

**Done when / proof.**
- Unit tests with a recording `subprocess.run` (in `abx/tests/test_launch.py`): a local server answering 404
  (and one answering 200 with HTML) gives the port-in-use error with no `open` call; a server that answers
  only after the first 1 s probe timed out gets no `open` call and its URL is returned; a SingletonLock
  naming a live process on the profile gives the profile error with no `open` call; a stale lock (dead pid,
  or a pid now running something else) still launches.
- The issue's reproduction: `python3 -m http.server 9367` holding the port, `abx snapshot` with a throwaway
  profile prints the port-in-use error in under 2 s and leaves no Chrome on that profile (`pgrep -f`).
- Full unit suite green; integration run (lane A) since the launch path changed.

**Tier.** small: one module (`chrome.py`) plus the one-line conversion in `cli.py`, easy to undo, no new
CDP method, no persisted state. Screen locked at start (loginwindow): focus checks are not-exercised.

**r1 deviation (recorded in DECISIONS.md).** A reset is not failed at once: every connection error but a refusal
waits, because macOS reports a full listen queue (a Chrome that stopped accepting) as a reset, a broken pipe or
EINVAL, never a timeout. Added test: `test_a_chrome_that_stopped_accepting_is_waited_for_and_not_launched_again`.
