# #270: t_abx.py fails every ALL_CHECKS name that the run never reported

**Goal.** When code in `stealth-check/t_abx.py` stops calling a check (a `check_*` call dropped from `run_checks`,
an early return, a renamed check), the run exits 1 and prints a FAIL line for each `ALL_CHECKS` name it never
reported. Today the run prints fewer PASS lines and still exits 0, and `abx/tests/test_it_coverage.py` passes
because it reads the source, not the run.

**Smallest change.** At the end of `run_checks`, add one FAIL row for each `ALL_CHECKS` name that no row in `RESULTS`
carries. Match names exactly. The issue suggests prefix matching, but `ALL_CHECKS` holds prefix pairs (`back` is a
prefix of five `back: …` names, `screenshot` of one, `delayed render: wait --text` of its timeout check), so a reported
`back: …` row would hide an unreported `back`. Exact matching needs `ALL_CHECKS[70]` reported under its own name: the
` --max N` suffix moves into the detail. A never-run check fails even on a locked screen. The lock explains a focus
check that ran and could not measure, not one that never ran.

**Out of scope.** abx itself (`abx/abx/*.py`). Checks that are not in `ALL_CHECKS` (INFO lines, `nav headers (raw)`).
`test_it_coverage.py`, which stays as it is.

**Done when / proof.**
- Tests first: unit tests in `abx/tests/test_it_status.py` drive the harness module. A run that skips some names
  gains a FAIL row naming each one and exits 1. A run that reports every name gains no row. On a locked screen, an
  unreported focus check is a FAIL, not NOT-EXERCISED. Red before the change: `r1-coder/red.txt`.
- The branch's own t_abx.py run reports every name and adds no FAIL (`r1-coder/integration.txt`).
- Issue proof: in a scratch tree with `check_upload()` and `check_focus(launch_end)` removed from `run_checks`,
  t_abx.py exits 1 with a FAIL line naming each unreported upload and focus check (`r1-coder/scratch-removed-calls.txt`).
- Unit suite green (`r1-coder/unit.txt`); tests diff after the tests commit (`r1-coder/tests-untouched.txt`).

**Tier.** Small: the integration harness only, easy to undo. Two existing t_abx.py lines change after the tests
commit (`check()` hands its row to a new `record()`, and the `ALL_CHECKS[70]` name), so they need the r1 verifier's
test-change ruling.
