# #201 Pin that pick_new_tab never adopts a lone orphan tab

A new page with no `openerId` may be the user's own tab, so `chrome.pick_new_tab` must return `None` for it. Before
this change, a unit test checked that only for two such pages at once. A `pick_new_tab` that adopts a lone orphan
passed main's whole unit suite.

## What changed

One assertion in `abx/tests/test_cdp.py::test_pick_none_when_ambiguous_or_foreign`:
`chrome.pick_new_tab(before, before + [T("N1")], "A") is None`. No production code, doc or skill changed.

## Proof it works

The issue's Done-when has two halves, and both hold.

- The new assertion passes on main's production code. The branch changes no file under `abx/abx`, and the unit suite
  passes 769 tests on main and on the branch (`r1-verifier/main-vs-branch.txt`).
- The assertion fails once `pick_new_tab` adopts a lone orphan. The verifier edited `chrome.py` in copies of main and
  of the branch (`r1-verifier/mutate.py`, `r1-verifier/mutants.diff`). Mutant m2 adopts a lone orphan that is not our
  own tab, the user's Cmd+T case. Main's suite passes it, 769 of 769 (`r1-verifier/suite-main-m2.txt`). The branch's
  suite fails one test, the new line at `test_cdp.py:226` (`r1-verifier/suite-branch-m2.txt`). Mutant m1 reads the
  pre-#186 wording literally and also adopts our own tab on a first command. It fails the new line plus 13 cli tests
  that main already has (`r1-verifier/mutation-summary.txt`). The coder reached the same result with a pytest plugin
  that swaps the function at run time (`r1-coder/branch-other-tab.txt`, `r1-coder/gap-main-other-tab.txt`), and the
  reviewer re-ran it at the final code (`r1-review/done-when.txt`).
- The assertion tests behaviour, not internals. It still passes after an internals-only rewrite of `pick_new_tab`
  (`r1-review/refactor-survives.txt`).

Merge gate: `origin/main` (41c5f953) was already in the branch, so `git merge origin/main` changed nothing. The full
unit suite then passed 769 tests (`rebased-tests.txt`). All three verdicts gate `pass` (`gates.txt`).

## Test changes

The tests commit 06fbda81 adds one line and removes none. No commit after it touches `abx/tests` or
`stealth-check/t_abx.py`, and the branch has no merge commits. No ruling is needed.

## Unproven or not-exercised

`stealth-check/t_abx.py` was not run, so the focus checks were not exercised. The change adds one test line and no
production code, so no browser behaviour can differ from main. Lane A owns the integration ports.

## Findings

- C1 (nit, coder): the issue says the old contract wording would pass every unit test. That holds only for the
  other-tab reading; 13 cli tests on main already catch the literal reading. No change needed.
- R1 (nit, reviewer): this report lacked the verifier's table. Fixed: the tables below are regenerated from all three
  verdicts.

## Deferred

None.

## Decisions made without you

None. Both nits are closed above, so no fix wave or follow-up issue was needed.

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

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-201-verifier", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py and an end-to-end run on local pages"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch HEAD e121dde6: 769 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| tests-untouched diff: tests commit 06fbda81 adds 1 line and removes 0; nothing under abx/tests or stealth-check/t_abx.py after it; no merge commits; no diff under abx/abx, test_allowlist.py, skills, TELLS.md or DECISIONS.md, so no ruling is needed | pass | `r1-verifier/tests-diff.txt` |
| issue Done-when: the new assertion passes on main's production code (branch has no abx/abx diff; unit.txt) and fails once pick_new_tab is edited in source to adopt a lone orphan. Independent source mutants (mutate.py, not the coder's plugin): m2 (lone orphan other than our own tab) passes main's whole suite, 769 passed, and fails the branch's on test_cdp.py:226 only, 1 failed 768 passed, AssertionError 'N1' is None; m1 (old wording, own tab counts) fails the branch's at that line plus 13 cli tests. mutant-behaviour.txt confirms each tree imports its own mutated chrome.py | pass | `r1-verifier/mutation-summary.txt` |
| main vs branch regression run, same command cd abx && uv run pytest -q: main 41c5f953 769 passed, branch e121dde6 769 passed | pass | `r1-verifier/main-vs-branch.txt` |
| integration stealth-check/t_abx.py and an end-to-end run on local pages | not-exercised | kickoff restricts this lane to unit tests (lane A owns the integration ports); the branch changes no file under abx/abx (tests-diff.txt), so no browser behaviour can differ from main |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-201-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at branch HEAD 31ff9fca: 769 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched diff: tests commit 06fbda81 adds 1 line, removes 0; no merge commits and no change under abx/tests or stealth-check/t_abx.py after it; no diff under abx/abx, test_allowlist.py, skills, TELLS.md, DECISIONS.md, README.md or DESIGN-abx.md | pass | `r1-review/tests-diff.txt` |
| issue Done-when at HEAD 31ff9fca: the new assertion passes on the real pick_new_tab and fails at test_cdp.py:226 under both lone-orphan mutants (other-tab, old-contract); main-side half (main's suite passes the other-tab mutant, 769 passed) read in r1-coder/gap-main-other-tab.txt and r1-verifier/mutation-summary.txt | pass | `r1-review/done-when.txt` |
| integration stealth-check/t_abx.py | not-exercised | kickoff restricts this role to unit tests (lane A owns the integration ports); the PR changes no file under abx/abx (tests-diff.txt), so no browser behaviour can differ from main |
