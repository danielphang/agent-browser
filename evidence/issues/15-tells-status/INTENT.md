# #15 Reconcile TELLS.md status column with what t_abx.py actually tests

**Goal.** Every TELLS.md row whose status says TODO (or names no test) but is in fact checked by a *gating* check in
`stealth-check/t_abx.py` says TESTED and quotes the exact t_abx.py check name. Rows that t_abx.py does not gate on stay
TODO, with a note of what does exist (an INFO-only line, a unit test) so the next reader is not misled.

**Out of scope.** No change to abx code or to t_abx.py (adding checks is the follow-up issues' job). No rows from the
older stealth-check harness (A3, A5, ...) are re-graded. No real websites.

**Done when / proof.**
- `r1-coder/row-map.txt`: a table, one line per changed row: tell, old status, new status, quoted t_abx.py check names.
- `r1-coder/check-names.txt`: a script (`check_names.py`) extracts every quoted check name from TELLS.md rows marked
  TESTED in this change, confirms each is a string in t_abx.py `ALL_CHECKS` (exit 0 = all found), and confirms each is a
  `PASS` line in the latest full integration run on the same t_abx.py and abx code
  (`evidence/issues/19-named-profiles/r2-verifier/integration.txt`, t_abx.py unchanged since #16).
- Rows the issue text names but t_abx.py does not gate on (C3 is INFO-only, C13 and C14 have no harness check) stay
  TODO and are returned as new issues, not marked TESTED.
- Unit suite still green (`r1-coder/unit.txt`); docs-only, so no red test run.

**Tier.** small (one doc file, no code). Docs-only: tests step skipped per the brief.
