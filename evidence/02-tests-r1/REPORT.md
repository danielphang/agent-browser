# 02 tests — round 1
Stage: test-writing · round 1 · role: test-writer agent (fresh) · 2026-12-03 · verdict: PASS (red for the right reason)
Written by the orchestrator from the agent's hand-back (the harness blocked the subagent from writing this .md).
Inputs: WORKFLOW.md, DESIGN-abx.md v2.1, TELLS.md, stealth-check/.
| check | result | evidence file |
|---|---|---|
| unit tests red | ImportError for human/pace/page/cdp, exit 2 | `pytest-red.txt` |
| tests collect | with stub modules: 104 fail (NotImplementedError / empty scan), 2 vacuous guards pass | `pytest-stubs.txt` |
| tests consistent | scratch reference impl: 106 pass; allowlist catches planted bad methods | `pytest-reference.txt` |
| integration red | ModuleNotFoundError abx.cli, 43 FAIL, exit 1 | `integration-red.txt`, `integration-red/` |
| probe fixtures | validated by raw CDP with positive/negative controls | `probe-validate.txt`, `validate_probe.py` |
Coverage map: `test-coverage.md`. Files: abx/pyproject.toml, abx/abx/__init__.py, abx/tests/{CONTRACT.md,test_*.py} (70 fns / 106 items),
stealth-check/www/{probe.js,index.html,page2.html,slow.html,challenge.html}, server.py (optional port), stealth-check/t_abx.py, ACCEPTANCE.md.
## Design findings → DESIGN v2.2 (orchestrator)
- F1 target=_blank trusted click activates Chrome → abx restores the previous frontmost app after any act that brought Chrome
  forward; orchestrator added a gating check to t_abx.py ("frontmost app restored after new-tab click").
- F2 button clipped inside a scroll container → keep wheeling until hit-test passes (test already requires it).
## Agent's choices on ambiguities (accepted)
Snapshot drops text nested in controls/headings; exit 1 for stale ref / not clickable / wait timeout; global pacing multiplier,
24 h decay from last challenge; captcha frame visible ≥30×30; printable ASCII only; hold ≥30 ms in-page; probe server port 8771.
Note: a scratch reference implementation exists in the scratchpad (`stubcheck/`); it is NOT given to the coder.
