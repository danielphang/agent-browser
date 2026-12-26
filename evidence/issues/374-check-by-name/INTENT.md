# t_abx.py checks pass their own names (#374)

**Goal.** Each `check()` call in `stealth-check/t_abx.py` passes its check's name as text. No call reads
`ALL_CHECKS` by position, so a merge of main that adds names to `ALL_CHECKS` cannot move a branch's check onto
another check's name. `ALL_CHECKS` stays the list of expected names, and the end-of-run guard for unreported names
(#270) keeps working.

**Out of scope.** What any check asserts (conditions, details, design tags and order stay as on main). No check name
changes. No change to abx itself, the probe pages or the unit tests that already exist. Gating names that are missing
from `ALL_CHECKS` today stay as they are.

**Done when / proof.**
- A new unit test fails on main and passes on the branch: nothing in t_abx.py subscripts `ALL_CHECKS`, and every
  `ALL_CHECKS` name is written outside the list.
- An equivalence script shows that each function in t_abx.py matches main's once each `ALL_CHECKS[k]` becomes its
  name, and lists the hand-edited loop sites with old index and new name side by side.
- A merge simulation: two branches cut from the same commit each append a name to `ALL_CHECKS` and add one `check()`
  call. Merged, no `check()` line changes and each new name is read by one call. The same simulation on main shows
  the old failure, one name read twice and the other read by nothing.
- One integration run on the branch reports every `ALL_CHECKS` name exactly once and no `not reported` FAIL.

**Tier.** Small: one test-harness file, undone by one revert. Every changed t_abx.py line is a changed test line, so
the round's verifier rules on them in `DECISIONS.md` (devel-workflow Severity e).
