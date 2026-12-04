# Postmortem — #71 (PR #95), verify loop cap reached with F1 blocking

**Outcome.** Left open as a draft. Unit suite and the tests-diff rule hold; the issue's Done-when 2 fails because the
C2 shape check false-fails an abx click (farbtn) on the branch (`r2-verifier/`, `r3-verifier/integration-branch.txt`).

**Earliest stage at fault.** The r1 fix wave (`rf1-coder`, commit 5c35f2a), following r1-verifier V1's suggested fix
("split the path at gaps above e.g. 100 ms"). It defined a pause by time alone. A delivery stall inside one movement
(160 ms in r2, 261 ms in r3, with the pointer still moving 395–476 px across it) meets the same test.

**What its gate let through.** `rf1-coder` gated `pass`: its single integration run (`rf1-coder/integration.txt`)
happened to have no mid-move stall, and its new unit tests only covered real pauses (seconds long), not a short stall
with the pointer moving. Nothing tested the negative case "a stall inside one movement is not a pause".

**Loop accounting.** Round 3 was a verify round with no fix wave before it (`r3-verifier/code-since-fixwave.txt` is
empty), so the third round re-confirmed F1 instead of trying to fix it. The cap was spent on two verifies of the same
code.

**Rules that would have stopped it.**
1. A fix that splits or cuts data on a threshold needs a unit test for the case just inside the threshold that must
   *not* be cut (here: a 150–260 ms stall with the pointer moving), saved red/green.
2. The orchestrator does not start a verify round when no code changed since the last failing verify; it dispatches a
   (fresh) coder on the open blocking finding first.

**Next attempt (carry-over).** One fresh-coder round on F1 only: treat a gap as a pause only when distance across the
gap / gap length is below a small speed; add the stall unit test from `r2-verifier/stall_repro.py`; keep
`test_only_the_approach_after_the_last_pause_is_judged` flagged. Then a narrowed re-verify (F1 + regression run) and
one reviewer round. Also fix V2's wording (nit).
