Closes #110 (parts 1 and 2; part 3 is tracked by open #111, see below).

## What changed
- Deleted `stealth-check/t_patchright.py`, `t_pr2.py`, `t_zendriver.py` (import patchright/zendriver, which `abx/pyproject.toml` does not declare). None is referenced outside `evidence/`.
- Kept `stealth-check/rt_enable.py` (fix wave 1, verifier finding V1): it is the B1 probe's positive control in `TESTS.md` "Validation of the harness", now named in that row.
- Deleted `PLAN.md` (v4 plan, "CLI on patchright"; superseded by `DESIGN-abx.md`). Removed its mentions in `README.md` (layout block) and `ACCEPTANCE.md:12`; `REPORT.md:59` pointed at "the warm-up step from PLAN.md" and now points at open issue #21.
- Outside evidence: 9 files, +19 / -110 lines, including a `DECISIONS.md` entry and the TESTS.md:19 note. No abx code or tests touched.

## Proof
| check | result | evidence |
|---|---|---|
| 3 scripts + PLAN.md gone and unreferenced outside evidence/ and DECISIONS.md; rt_enable.py kept and named in TESTS.md:19 | pass | `evidence/issues/110-delete-dead-spikes/rf1-coder/refs-after.txt` (before: `r1-coder/refs-before.txt`) |
| the 3 patchright/zendriver scripts import undeclared packages | pass | `r1-coder/deps-check.txt` |
| unit suite (241 passed) | pass | `rf1-coder/unit.txt` |
| tests unchanged | pass | `r1-coder/tests-diff.txt`, `rf1-coder/tests-diff.txt` (empty) |
| integration t_abx.py | not-exercised | lane A owns the ports; no browser behaviour changed; screen locked (`r1-coder/screen-state.txt`) |

## Decisions made without you
- **Part 3 (moving raw evidence out of git) is not done.** It changes `WORKFLOW.md`, and the issue says it needs your yes. It is tracked by open #111, so closing #110 does not lose it.
- `stealth-check/t_b5.py` and `t_focus2.py` also import patchright but are cited as evidence (DECISIONS.md B5 result, TESTS.md focus section, t_abx.py comments). The issue does not name them, so they stay; proposed as a follow-up.
- The issue lists `rt_enable.py` for deletion; it is kept because it is the only runnable proof that the B1 (`cdpNow`) probe can fire (`t_abx.py` checks B1 negatively only). Recorded in DECISIONS.md; evidence `r1-verifier/f1-rt_enable-is-b1-positive-control.txt`.

Undo: revert the squash commit.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SCTd1ZDCFZrWSTTpdRWBxU


