**Superseded (burn-down loop 3):** the r1 verifier ran and ruled the t_abx.py change in DECISIONS.md; PR #84 merged. See REPORT.md.

# Postmortem — issue #81 (PR #84), burn-down loop 2

**Result:** left open as a draft at the loop cap; not abandoned (the code looks correct; the missing piece is process).

- **Earliest stage at fault:** orchestration after the coder round — the verify stage (Issue mode step 5) never ran;
  the issue went coder → reviewer → gatekeeper. Evidence: folder contains only `r1-coder/` and `r1-review/`;
  `r1-gatekeeper/gates.txt` ("verifier verdicts found: 0").
- **What the gates let through:** the reviewer gate passed with nit R3 ("needs the verifier's ruling; unruled at the
  gatekeeper it becomes blocking") — correct, but nothing scheduled the verifier before the cap.
- **Blocking at the cap:** Severity (e) — `stealth-check/t_abx.py` changed after tests commit c05f23d with no
  ruling in `DECISIONS.md` (`r1-coder/test-diff.txt`).
- **Rule that would have stopped it:** a reviewer or gatekeeper round must not be scheduled for an issue that has no
  verifier `verdict.json`; and when the tests-diff touches `stealth-check/t_abx.py`, the verifier round is mandatory
  even for tier *small*.
- **To finish:** one verifier round (ruling in DECISIONS.md + integration + main-vs-branch regression), then the merge rule.
