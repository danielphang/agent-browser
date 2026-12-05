# Issue #81 — t_abx.py: lock-forced focus checks are NOT-EXERCISED, not FAIL + exit 1

**Goal.** When the screen is locked (frontmost app before launch = `com.apple.loginwindow`), the integration test
`stealth-check/t_abx.py` reports its front-app/focus checks with a third status, `NOT-EXERCISED`, instead of `FAIL`.
That status never counts as a pass and does not by itself make the run exit 1. The run ends with a summary line that
counts PASS, FAIL, NOT-EXERCISED and INFO, so "integration green on a locked screen" needs no hand interpretation.

**Why.** Today every locked-screen run prints 3 `FAIL … NOT EXERCISED: screen locked` lines and exits 1
(e.g. evidence/issues/19-named-profiles/r2-verifier/integration.txt), so each verifier has to argue that exit 1 is
really green. Source: independent workflow review P3 (evidence/INDEX.md, Automated decisions).

**Out of scope.** Which checks count as focus/front-app checks (the existing name filter stays as is); abx itself;
the devel-workflow skill text that describes the old `FAIL … NOT EXERCISED` lines (a skill change goes through the
reviewed "Learning" path — proposed in the PR, not applied here).

**Done when / proof.**
1. Unit tests (new, `abx/tests/test_it_status.py`, importing the harness with a fake argv and a tmp scratch dir):
   locked + focus check -> `NOT-EXERCISED` (whether the vacuous measurement passed or failed), never PASS;
   locked + non-focus failing check -> still `FAIL`; unlocked -> PASS/FAIL unchanged; exit code 0 for
   PASS + NOT-EXERCISED + INFO, 1 when any FAIL; the summary line names the not-exercised count.
2. Integration run of `t_abx.py` on this machine (lane A): if locked, exits 0 with "3 not exercised" when all other
   checks pass; if unlocked, same PASS/FAIL as before (0 not exercised).
3. Real FAIL still exits 1: covered by the unit test (a FAIL among NOT-EXERCISED results -> exit 1).

**Tier.** small (one test-harness file + its docs; easy to revert). Note for the verifier: the change is to
`stealth-check/t_abx.py` itself, which the test-change rule treats as a test file — the lines changed there after the
tests commit are the implementation of this issue and need the verifier's ruling in DECISIONS.md.
