# Postmortem — #64 (PR #99), burn-down loop 2

- **Outcome**: left open as draft at the loop cap; not merged.
- **Earliest stage at fault**: the orchestration of round 1. It went coder → reviewer and skipped the verifier, so
  no verifier verdict exists (the orchestrator's "last verifier gate" was `invalid` because there was none) and the
  `t_abx.py` test-file change was never ruled.
- **What its gate let through**: the reviewer's gate was `pass` with RV1 (`nit`) saying the verifier must record the
  ruling or it becomes blocking at the gatekeeper. Nothing ran the verifier after that, so the nit turned blocking.
- **Rule that would have stopped it**: before a reviewer round, the orchestrator checks that a verifier
  `verdict.json` exists for the same code and passes `gate.py`; if not, it runs the verifier first.
- **Next step**: burn-down order (1): on this branch, a verifier round that rules the `t_abx.py` change in
  `DECISIONS.md`, re-runs the issue proof, and optionally fixes RV2/RV3; then the merge rule.
- Evidence: `r1-gatekeeper/gates.txt`, `r1-review/verdict.json` (RV1), `r1-review/tests-diff.txt`.
