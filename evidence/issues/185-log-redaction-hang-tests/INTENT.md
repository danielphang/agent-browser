# #185 No unit test guards typed-text redaction in actions.jsonl or the exit-3 hand-off on a hung page

**Goal.** Two promises abx makes to agents hold on main but only `stealth-check/t_abx.py` (real Chrome, not in CI)
checks them: (1) what an agent types is logged in `~/.abx/runs/*/actions.jsonl` as its length only
(`cli.log_row`, `"text": "<N chars>"`), never the text; (2) a page that stops answering CDP (a JS dialog abx did
not open, or a hung page) ends the command with line 1 `error: page not responding (JS dialog open, or page hung)`
naming the agent's window and exit 3, which SKILL.md tells agents means "stop and ask the user". When this is
done, a unit test breaks if either promise regresses.

**Smallest change.** One added test file, no production code. Both tests drive `cli.main` (what `abx` runs) against
a fake Chrome on a local websocket: the browser answers `Target.getTargets` / `Target.attachToTarget`, the page's
session never answers, and the CDP timeout is shortened so the real client raises its real `TimeoutError`.
`abx snapshot` must exit 3 with the hand-off line; `abx type e12 "hunter2 pw"` must leave a log row whose text is
`<10 chars>` and that contains no `hunter2`.

**Out of scope.** Any change to `cli.py`, the log format, the message wording or SKILL.md; `type --secret` (#20);
why a live late alert did not block the next command (the issue's unexplained live attempt); integration tests.

**Done when / proof.**
- The new tests pass at the branch head (unit run saved).
- Red runs: each test fails when its guarded code is removed: `cli.py` lines 661-662 (redaction) for the log
  test, the `except TimeoutError` branch (lines 213-215) for the hand-off test. Saved as mutation red runs, code
  restored afterwards.
- Tests-untouched diff from the tests commit is empty; the tests commit only adds a file.

**Tier.** small (tests only, one new file, no CDP method, no browser behaviour change).
