# Issue #29 — README: '/schedule' cannot drive the local agent Chrome

- **Goal**: README's "Does it hold the goal?" section no longer tells users to use `/schedule` across conversations.
  It names what actually keeps running against the local agent Chrome: a `/loop` left running in an open session, or
  a local scheduler (cron/launchd) that starts a local `claude -p` run on this Mac — and says why `/schedule` does
  not work (it starts a cloud agent, which cannot reach port 9222 on the user's machine). The shipped
  `skills/browser/SKILL.md` "Recurring checks" section gets the same one-clause warning, since an agent reads only
  that file when asked to set up a recurring check.
- **Out of scope**: abx code, tests, any other README section.
- **Done when / proof**: the doc diff (`r1-coder/doc-diff.txt`); `grep -n '/schedule'` over README.md and SKILL.md
  shows only the "not `/schedule`" warnings (`r1-coder/grep-schedule.txt`); the `claude` CLI really has `-p/--print`
  (`r1-coder/claude-help-print.txt`); unit suite still green; no test file changed.
- **Tier**: small, docs-only (no failing test is possible for prose; per the brief, tests-first is skipped).
