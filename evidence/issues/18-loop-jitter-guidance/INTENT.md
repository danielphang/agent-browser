# Issue #18 — Skill guidance for scheduled/looped runs (TELLS D8)

- **Goal**: an agent that reads only `skills/browser/SKILL.md` knows how to run or set up a recurring check without
  the D8 tells (`beh.timing.periodic`, `pat.no_sleep`): start times jittered by minutes (never the same minute each
  hour), back off when nothing changes, no overnight polling unless the user asked, stop once the goal is met.
  README's `/loop 30m` example no longer teaches a fixed-minute schedule.
- **Out of scope**: abx code. The issue's "consider abx refusing (or warning) when acts on a domain look periodic"
  needs cross-run per-domain history and a design decision (thresholds, warn vs refuse); it is proposed as a new
  issue, not done here. No new CDP methods.
- **Done when / proof**: the doc diff (`r1-coder/doc-diff.txt`) shows a "Recurring checks" section in SKILL.md
  covering jitter, back-off, overnight pause and stopping; README's schedule example uses a self-paced `/loop` and
  points at that section; TELLS D8 status updated. Mechanical checks: grep of the shipped SKILL.md for each required
  rule (`r1-coder/grep-rules.txt`), unit suite still green (`r1-coder/unit.txt`), no test file changed.
- **Tier**: small, docs-only (no failing test is possible for prose; proof is the diff plus the grep check).
