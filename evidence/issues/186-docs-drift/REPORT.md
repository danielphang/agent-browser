# #186 Docs match the code: README, DESIGN-abx.md, TELLS.md, tests/CONTRACT.md

**What changed (docs only).** Every line #186 cites now says what its cited code does; `r1-coder/bullets.md` maps
each bullet to the code line it was checked against.

- README: no line count or CDP method count ("a short CDP allowlist, enforced by a unit test"); "These scripts"; CI
  runs on Ubuntu, skips Markdown/`evidence/`-only changes and skips the one test that needs a Mac's Chrome data dir.
- DESIGN-abx.md: `upload` and per-window caps leave the non-goals; launch restore as built (pid + bundle, 2 s of
  `restore_front`, `open -b` or JXA by pid, TESTED #4); cdp.py's event handlers and `event()`; the hit test is
  `DOM.getNodeForLocation`; non-ASCII text is typed, only non-printables are a usage error.
- TELLS.md: A1 (abx launches Chrome), A7 (no "non-default port"; the default is 9222), B6 and D4 (pacing staggers act
  starts, it does not keep one act in flight), C7 (uniform wheel steps, no easing), D9 (`DOM.getNodeForLocation`).
- abx/tests/CONTRACT.md: `Pacer.response` takes `landed_domain`; `format_snapshot` lists `find`/`on_screen`/`frames`;
  `pick_new_tab` never adopts an orphan.

**Proof it works.** The issue's grep is empty on the branch and prints 8 lines on main. `r1-coder/check_contract.py`
compares every CONTRACT.md row's parameters with `inspect.signature` and checks the orphan rule: main fails 3 rows,
the branch passes all. Unit suite: 500 passed. No test code changed.

**Decisions made without you** (DECISIONS.md, #186 entry). A7 drops the false mitigation instead of moving the default
port. D4 is fixed with B6 although the issue's list skips it, because its Done-when grep matches it.

**Unproven / not-exercised.** `t_abx.py` was not run: docs-only change, and lane A owns its ports. The CONTRACT.md
rows under `abx/tests/` await the r1 verifier's ruling (test-change rule).

## Evidence

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-186-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 14bb58a + docs diff: 500 passed | pass | `r1-coder/unit.txt` |
| tests diff vs origin/main (docs-only, no tests commit): no test code line changed (abx/tests/*.py, stealth-check/t_abx.py); abx/tests/CONTRACT.md has 3 changed doc rows, ruled by the r1 verifier (finding C1) | pass | `r1-coder/tests-diff.txt` |
| issue proof 1: the issue's grep over README.md DESIGN-abx.md TELLS.md prints nothing (exit 1); main prints 8 lines | pass | `r1-coder/branch-grep.txt` |
| issue proof 2: every CONTRACT.md row's parameter list equals inspect.signature of the code, and neither the pick_new_tab row nor the code adopts a lone orphan (check_contract.py exit 0; main exit 1 on Pacer.response, format_snapshot, pick_new_tab) | pass | `r1-coder/branch-contract.txt` |
| issue proof 3: each bullet checked line by line against the cited code (table in bullets.md); runtime facts: line count, allowlist size, key_for_char on non-ASCII and non-printables, abx type usage error exit 2, scroll_steps, default port, CI runner, skipif, ABX_IT_BASE, hit test | pass | `r1-coder/code-facts.txt` |
| B6/D4 rewrite: two agents on one domain, B's act starts at 3.2 s during A's 10 s act (pacing does not keep one act in flight) | pass | `r1-coder/pacing-overlap.txt` |
| wider grep for cited phrases the issue's grep misses (D9 elementFromPoint, 'Characters outside the table', 'Both scripts', upload and caps non-goals, UNTESTED flicker): 7 lines on main, none on the branch | pass | `r1-coder/wider-grep.txt` |
| main vs branch, same grep and CONTRACT check: main 8 hits and 3 failures, branch 0 and 0; no check passes on main and fails on the branch | pass | `r1-coder/main-vs-branch.txt` |
| integration t_abx.py | not-exercised | docs-only change (README, DESIGN-abx.md, TELLS.md, DECISIONS.md, abx/tests/CONTRACT.md); no browser behaviour changed, and this lane may not run t_abx.py (lane A owns its ports) |
