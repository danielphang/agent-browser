# #313 intent (burn-down loop 5, lane B, r1 coder)

**Goal.** Close the five nits #283 deferred:

- **RV1 (SKILL.md).** The recipe for a date field under its own stretched calendar button also works when no text
  field comes before the date: start from the nearest field that takes a click, press `Tab` until `snapshot` shows a
  part of this date `(focused)`. With no field before it, start from the one after it and use `Shift+Tab`.
- **R2-1 (SKILL.md).** "type every part in the order the field shows them" ends with "then check the value with
  `snapshot --all`", because the sentence does not hold for month or datetime-local fields (#311).
- **R2/V2 (test_allowlist.py).** The `DOM.describeNode` comment names #283's use (a date or time input's parts,
  depth -1, pierce) next to #9's.
- **R3 (cli.py).** `cmd_type` looks the date's first part up inside `go()`, after the pacer's wait, and names it
  `part`. A page that rebuilds the field's parts while the act waits no longer turns a good ref into `stale ref`.
- **R4 (test_type.py).** The #283 block comment states the contract (the press lands in the first shown part)
  instead of narrating what main does.

**Out of scope.** Typing into month or datetime-local fields (#311); a date field with every part hidden (#312);
renaming TELLS B13 (its row already names the #283 use); any new CDP method.

**Done when / proof.**
- New unit test: a date field whose parts the page rebuilds while the act waits is still pressed in its first part
  and typed. Red on the tests commit (`stale ref, run snapshot`), green after the fix (`r1-coder/red.txt`,
  `r1-coder/unit.txt`).
- Full unit suite green (`cd abx && uv run pytest -q`).
- `git diff <tests-commit> -- abx/tests stealth-check/t_abx.py` empty after the tests commit. The tests commit
  changes two comment lines (R2/V2, R4); the verifier rules on them in DECISIONS.md.
- SKILL.md diff for RV1 and R2-1. The issue asks for the RV1 recipe to be measured on edge.html and trip.html in a
  throwaway Chrome. This lane (B) starts no Chrome, so that run is `not-exercised` here.

**Tier.** Small: one module (`cli.py`, four lines), test comments, one SKILL.md bullet.
