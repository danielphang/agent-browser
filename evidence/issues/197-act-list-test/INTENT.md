# #197 SKILL.md act-command list can drift from the abx parser

**Goal.** A unit test fails when the list in `skills/browser/SKILL.md` that starts "Every act command (`…`)" stops
naming exactly the abx subcommands built on the `act` parent in `abx/abx/cli.py`, in parser order. The `act` parent
adds `--dialog`. Agents read the list to learn which commands are paced, take `--dialog accept` and
print `url=`. Nothing checks it today: `upload` and `select` joined the parser without joining the list, and the
skill-path fix (#184) added them by hand.

**Smallest change.** One new test module, `abx/tests/test_skill_act_list.py`: the script `check_act_list.py` from that fix's
evidence, turned into a pytest test. It builds `cli.parser()`, takes the subcommands that have a `--dialog` option, and asserts
they equal the names in the SKILL.md list, in order. No production code or doc changes.

**Out of scope.** Other doc lists and other files (README, DESIGN, TELLS, CONTRACT drift is #186). Rewording SKILL.md.
Generating the list from the parser.

**Done when / proof.**
- The test passes on the branch, which has main's parser and SKILL.md (unit suite green).
- The test fails against main at `b4c1679`, where SKILL.md lacked `select` and `upload` (the drift #184 fixed).
- On a copy of the branch, removing a name from the SKILL.md list makes the test fail, and so does adding a subparser
  with `parents=[act]` and no doc update. `r1-coder/mutate.sh` builds each copy and reruns the test.
- The tests commit adds lines only; nothing under `abx/tests` or `stealth-check/t_abx.py` changes after it.

**Tier.** small (one test file, no production code, no CDP method, no browser behaviour).
