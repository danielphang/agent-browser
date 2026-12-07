# Postmortem — #179 (PR #253), burn-down loop 4

- **Outcome**: left open as draft at the verify-loop cap (r3); not merged. #179 labelled `needs-user`.
- **What is left**: one `blocking` finding, V2-open (Severity c, the issue's Done-when as written). `abx open` exits 0
  on the issue's own shadow-root stand-in, a same-origin `/px-cdn/frame.html` in a closed shadow root, as on main;
  `snapshot` exits 3 (`r3-verifier/cli-table.txt` rows 3-6). Every other finding (V1, V2 snapshot half, V3, R2-1) is
  fixed and the branch is no worse than main on 24 pages x 2 commands (`r3-verifier/cli-main-vs-branch.txt`).
  No reviewer round ran, so merge rule (2) is not met either.
- **Earliest stage at fault**: step 0 (intake). `INTENT.md` narrowed the issue's Done-when (in-process closed-root
  frames on acts put out of scope, because an act would need an AX read on every look, TELLS B14, or a method off the
  allowlist), but that narrowing was never recorded as a ruling in `DECISIONS.md` or put to the user.
- **What its gate let through**: the r1 coder's gate was `pass` because it judged against `INTENT.md`. Every verifier
  (r1, r2, r3) judged against the issue as written and failed the same item, and each fix wave (rf1, rf2) left it for
  "the orchestrator's ruling". Three rounds spent on a check no code change in scope could pass.
- **Rule that would have stopped it**: a step-0 narrowing of the issue's Done-when is a decision. Record it in
  `DECISIONS.md` (what, why, evidence) before code, or label the issue `needs-user` before code, so verifiers judge
  against a ruling and no fix wave is spent on it.
- **Next step**: the user answers the question at the top of `REPORT.md`. Yes → record the ruling in `DECISIONS.md`,
  one reviewer round on the final diff, `git merge origin/main`, unit suite, merge rule. No → tier high, a design note
  for acts seeing in-process closed-root frames without an AX read per look.
- Evidence: `gates.txt`, `r3-verifier/verdict.json` (V2-open), `rf2-coder/signals.txt`, `INTENT.md`.
