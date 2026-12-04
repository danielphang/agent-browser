# #77 — TELLS.md D1 status

- **Goal**: TELLS.md row D1 states what is actually tested. The log-normal gap distribution (medians, CV between 0.3
  and 0.6) is unit-tested in `abx/tests/test_pace.py` (`test_sample_gap_lognormal`, `test_gap_medians`), so D1 must
  not say plain `TODO`; the per-window caps (10 s / 1 min / 10 min / 1 h / 24 h) are not tested and stay TODO,
  pointing at #12 which implements them.
- **Out of scope**: implementing or testing the window caps (#12); t_abx.py-backed TELLS rows (#15); any code or test change.
- **Done when / proof**: the D1 row names the two tests and reads "TESTED (unit: gap CV/medians); per-window caps TODO (#12)";
  those two tests exist on the branch and pass (saved pytest run), the full unit suite is green, and no test file changed.
- **Tier**: small, docs-only (no tests-first commit: prose cannot have a failing test).
