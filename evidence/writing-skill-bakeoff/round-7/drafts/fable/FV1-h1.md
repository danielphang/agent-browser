## P1

A ref act now refuses with `stale ref, run snapshot` and sends no input when the ref's document loads anew in another renderer process during the act's pacing wait (#309).

### Problem

A ref act checked the page's document before `act` slept for its pacing turn. For type, select and upload, it also checked the ref's out-of-process frames at that point. A load of the same URL into a new renderer process during that sleep gave the old backend id to another node. abx pressed that node and printed ok. In a real Chrome on main, 3 of 3 runs pressed Cancel 8:10 AM for the snapshot's Cancel 9:20 AM.

### Change

- `check_ref` now also checks the out-of-process frames this command has attached.
- `act` runs `check_ref` again right after `pacer.before` when the command checked a ref.

The code change is 17 lines in `abx/abx/cli.py`. `abx/tests/test_stale_ref.py` adds 72 lines of tests, `DESIGN-abx.md` gains 2 lines and `DECISIONS.md` gains 36.

### Tests

The new tests cover a ref act on a page ref and on a frame ref of `type`. In each, the document loads anew in another renderer process during the pacing wait, and the act must refuse with `stale ref, run snapshot` and send no input. On main's code, the page cases and the frame case of `type` press or move onto another node (`red.txt`).

### Evidence

- In a real Chrome, main pressed the wrong row 3 of 3 times and the branch refused 3 of 3 times.
- The full unit suite passed 1047 tests at the code commit (6e1a0b43) and again after review fix wave 1 (eaffdf7c).
- Integration on lane A ports gave 267 PASS, 0 FAIL and 12 not exercised for the locked screen.
- The verifier re-check after review fix wave 1 passed its gate.
- Code review round 2 returned pass-with-fixes.
- `evidence/` also holds the mutants, the tests-untouched diff, the gatekeeper gates and a unit run on the merged branch.
- The four empty r1-verifier `.log` files are removed (review finding R2-4).

### Unproven

- Page refs of select and upload have no unit test.
- An upload on a cross-site frame ref is refused before the wait.

Review round 2 found that `REPORT.md` and the PR body misstated this coverage. `REPORT.md` now matches the code (review finding R2-1).

### Deferred

Three review nits are deferred to a follow-up issue (#424), and `DECISIONS.md` records the deferral. Round 2 listed three nits still open from round 1 and one new nit on the pacing slot a refused act keeps.

## P2

Five changes merged on main since midnight, and the notes name nothing that needs your decision. Times are +0800, as of 07:40 on 2026-12-21.

- 00:35: `back` goes back in a tab that is still loading or crashed (#334, PR #417).
- 04:49: `type` refuses when keys sent into a mention chip leave the editor's text unchanged (#228, PR #419). Two review nits are deferred to a follow-up issue (#420).
- 05:39: Autocomplete tests add a suggestion-list fixture, checks and a SKILL.md recipe (#356, PR #418). The nits are deferred to a follow-up issue (#421).
- 06:58: A ref act checks the ref's documents again after the act's pacing wait (#309, PR #422). Three nits are deferred to a follow-up issue (#424).
- 07:40: Slider tests add a range slider fixture, checks and a SKILL.md keyboard recipe (#357, PR #423). Four nits are deferred to a follow-up issue (#426).

The ref fix merged without an integration run on the merged branch. The gatekeeper verdict marks `t_abx.py`, focus checks included, as not exercised there. The rounds before the merge gave 267 PASS, 0 FAIL and 12 not exercised (screen locked).

The slider reviewer observed three equal key holds, and that observation has its own open issue (#425). The page saw three consecutive key holds of exactly 82.7 ms in one `t_abx.py` load, with the screen locked.
