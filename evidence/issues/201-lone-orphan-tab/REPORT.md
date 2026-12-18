# #201 Pin that pick_new_tab never adopts a lone orphan tab

A new page with no `openerId` may be the user's own tab, so `chrome.pick_new_tab` must return `None` for it. Before
this change, a unit test checked that only for two such pages at once. A `pick_new_tab` that adopts a lone orphan
passed main's whole unit suite.

## What changed

One assertion in `abx/tests/test_cdp.py::test_pick_none_when_ambiguous_or_foreign`:
`chrome.pick_new_tab(before, before + [T("N1")], "A") is None`. No production code, doc or skill changed.

## Proof it works

`r1-coder/mutant_lone_orphan.py` is a pytest plugin that swaps `chrome.pick_new_tab` for a version that adopts a lone
orphan. It edits no file under `abx/`. `MUTANT` picks one of two variants:

- `other-tab` adopts a lone orphan that is not our own tab, the user's Cmd+T case. Main's suite passes all 769 tests
  under it (`r1-coder/gap-main-other-tab.txt`). The branch's suite fails one test, the new assertion at
  `test_cdp.py:226` (`r1-coder/branch-other-tab.txt`).
- `old-contract` follows the pre-#186 wording literally and also adopts our own tab on a first command. On main, 13
  cli-level tests already catch it through a stray `new tab:` line (`r1-coder/gap-main-old-contract.txt`). The new
  assertion fails under it too (`r1-coder/red.txt`).

Without a mutant, the unit suite passes 769 tests on main and on the branch (`r1-coder/main-vs-branch.txt`).

## Unproven or not-exercised

`stealth-check/t_abx.py` was not run. The change adds one test line, so no browser behaviour can differ from main, and
lane A owns the integration ports.

## Evidence

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-201-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at the tests commit 06fbda81 (no production change): 769 passed | pass | `r1-coder/unit.txt` |
| tests diff: the tests commit adds one line and removes none; nothing under abx/tests or stealth-check/t_abx.py changed after it | pass | `r1-coder/tests-diff.txt` |
| issue proof 1: the new assertion passes on the branch (real pick_new_tab returns None for a lone orphan) | pass | `r1-coder/red.txt` |
| issue proof 2: the new assertion fails once pick_new_tab adopts a lone orphan: both mutants return 'N1' at test_cdp.py:226; under the other-tab mutant the branch suite fails that one test only (1 failed, 768 passed), while main's suite passes it all (769 passed) | pass | `r1-coder/branch-other-tab.txt` |
| main vs branch regression run, same command `uv run pytest -q`: main 769 passed, branch 769 passed | pass | `r1-coder/main-vs-branch.txt` |
| integration t_abx.py | not-exercised | test-only change (one added line in abx/tests/test_cdp.py); no browser behaviour can differ from main, and this lane may not run t_abx.py (lane A owns its ports) |
