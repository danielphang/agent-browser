# #197 Check SKILL.md's act-command list against the parser

Agents read the "Every act command (`…`)" list in `skills/browser/SKILL.md` to learn which commands are paced, take
`--dialog accept` and print `url=`. Nothing tied that list to the parser in `abx/abx/cli.py`, so `upload` and
`select` joined the parser without joining the list, and #184 added them by hand.

## What changed

One new test, `abx/tests/test_skill_act_list.py` (17 lines). It builds `cli.parser()`, keeps the subcommands that have
a `--dialog` option (the `act` parent), and asserts they equal the SKILL.md list, in order. It is the #184 script
`check_act_list.py` as a pytest test. No production code, doc, skill text or CDP method changed.

## Proof it works

The issue's Done-when holds in both halves.

- The test passes on main's parser and SKILL.md. The branch changes no file outside `abx/tests` and `evidence/`, and
  the unit suite passes 769 tests on main and 770 on the branch; the only new test id is the act-list test
  (`r1-verifier/main-vs-branch.txt`).
- The test fails on drift. The verifier's harness (`r1-verifier/verify.py`) copies each tree with git, imports
  `abx.cli` from that copy, and runs the test from the tests commit. It fails when `back` is dropped from the list,
  when an undocumented `reload` subparser with `parents=[act]` is added, and on main at `b4c1679`, naming `select` and
  `upload`. It passes again once `reload` is documented (`r1-verifier/cases.txt`). The coder's separate harness
  reached the same results and also fails a reordered list and a reworded sentence (`r1-coder/mutants.txt`,
  `r1-coder/red.txt`).

Merge gate: `origin/main` (a70bcc17) was already in the branch, so `git merge origin/main` changed nothing. The full
unit suite then passed 770 tests (`rebased-tests.txt`). All three verdicts gate `pass` (`gates.txt`).

## Test changes

The tests commit b8ea805d adds 17 lines and removes none. No commit after it touches `abx/tests` or
`stealth-check/t_abx.py`, and the branch has no merge commits. No ruling is needed.

## Unproven or not-exercised

`stealth-check/t_abx.py` was not run, so the focus checks were not exercised. The change adds one test file and no
production code, so no browser behaviour can differ from main. Lane A owns the integration ports.

## Deferred

No follow-up issue. The verify loop ended in round 1 with only nits open, and none of them changes what ships:

- V1/R1: the test checks only the first "Every act command" sentence, and a reworded sentence fails with an
  `AttributeError` instead of a readable message. SKILL.md has exactly one such sentence today. The reviewer's fix (a
  `re.findall` form, `r1-review/findall-probe.txt`) was to be done only if a fix wave ran for another reason.
- V2, V3: an alias on an act command, or `--dialog` on a non-act command, makes the test fail loudly. abx has
  neither today. No fix needed.
- C1: the issue names SKILL.md line 105; the list is at line 129. The test finds it by text.
- C2: the test reads argparse internals (`_actions`, `_SubParsersAction`); a rename would make it error, not pass.

## Decisions made without you

- Merge with the nits above left open and no follow-up issue filed, because no fix wave ran and the loop was not at
  its cap.

## Checks by round

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-197-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at the tests commit b8ea805d: 770 passed | pass | `r1-coder/unit.txt` |
| tests diff: the tests commit adds 17 lines in one new file and removes none; nothing under abx/tests or stealth-check/t_abx.py changed after it | pass | `r1-coder/tests-diff.txt` |
| issue proof 1: the test passes on main's parser and SKILL.md (control copy of the branch: 1 passed; the branch adds no production or doc change) | pass | `r1-coder/mutants.txt` |
| issue proof 2: the test fails when a name is removed from the SKILL.md list (drop-name) and when a subparser with parents=[act] is added with no doc update (new-act-command); it also fails on a reordered list (swap-order) and on a reworded sentence (reword, AttributeError) | pass | `r1-coder/mutants.txt` |
| red for the right reason: against main at b4c1679 (SKILL.md without select and upload, the drift #184 fixed by hand) the test fails, naming select and upload | pass | `r1-coder/red.txt` |
| main vs branch regression run, same command `uv run pytest -q`: main a70bcc17 769 passed, branch 770 passed; the only new test id is test_skill_act_list.py::test_skill_lists_every_act_command_in_parser_order | pass | `r1-coder/main-vs-branch.txt` |
| integration stealth-check/t_abx.py | not-exercised | test-only change (one new file under abx/tests); no browser behaviour can differ from main, and this lane may not run t_abx.py (lane A owns its ports) |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-197-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at 2aae58b3, rerun by the verifier: 770 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| tests untouched: the tests commit b8ea805d adds 17 lines and removes 0; `git log -p --first-parent --no-merges b8ea805d..HEAD -- abx/tests stealth-check/t_abx.py` is empty and the branch has no merge commits; no change under abx/abx, skills, stealth-check, test_allowlist.py, DECISIONS.md or TELLS.md | pass | `r1-verifier/tests-diff.txt` |
| issue proof (Done-when), independent verify.py with the test taken from b8ea805d via git: passes on origin/main a70bcc17's tree and on the branch tree; fails when `back` is dropped from the SKILL.md list (drop-last-name) and when a `reload` subparser with parents=[act] is added after `wait` with no doc update (new-act-after-wait); passes again once `reload` is documented (new-act-documented); fails on b4c1679's tree, naming select and upload; also fails when the list names a non-act command (doc-names-non-act). Every copy imported abx.cli from its own tree. | pass | `r1-verifier/cases.txt` |
| main vs branch regression run, same `uv run pytest -q`: main a70bcc17 769 passed, branch 770 passed; the only collected id that differs is the new act-list test | pass | `r1-verifier/main-vs-branch.txt` |
| the new test passes from the repo root and from / (path resolves from __file__, not cwd) | pass | `r1-verifier/cwd-independence.txt` |
| integration stealth-check/t_abx.py | not-exercised | Test-only change: tests-diff.txt shows no change under abx/abx, skills or stealth-check, so no browser behaviour can differ from main; this lane may not run t_abx.py (lane A owns its ports). No integration run, so no screen-state.txt/loadavg.txt. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-197-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch head 9049b6ca, rerun by the reviewer: 770 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests untouched: the tests commit b8ea805d removes 0 test lines; nothing under abx/tests or stealth-check/t_abx.py changes after it; no merge commits; the only non-evidence change on the branch is the new test file (no abx/abx, skills, stealth-check, DECISIONS.md or TELLS.md change); branch is on origin/main a70bcc17 | pass | `r1-review/tests-diff.txt` |
| issue proof (Done-when): opened the raw files. red.txt shows the test failing on b4c1679 with select and upload missing; mutants.txt and the verifier's cases.txt show pass on main and the branch, fail on a dropped name and on an undocumented parents=[act] subparser | pass | `r1-review/../r1-verifier/cases.txt` |
| integration stealth-check/t_abx.py | not-exercised | Test-only change (tests-diff.txt): no browser behaviour can differ from main, and this lane may not run t_abx.py. No integration run, so no screen-state.txt or loadavg.txt. |
