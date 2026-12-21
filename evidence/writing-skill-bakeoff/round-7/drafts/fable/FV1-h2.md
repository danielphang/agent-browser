## P1

A ref act now checks the ref's documents a second time, right after its pacing wait, and refuses with `stale ref, run snapshot` if a document has loaded anew (issue #309).

### The bug

A ref act checked the page's document before `act` slept for its pacing turn. For type, select and upload it also checked the ref's out-of-process frames at that point. A load of the same URL into a new renderer process during that sleep gave the old backend id to another node. abx pressed that node and printed ok. In a real Chrome on main, 3 of 3 runs pressed Cancel 8:10 AM for the snapshot's Cancel 9:20 AM.

### The change

- `check_ref` now also checks the out-of-process frames this command has attached.
- `act` runs `check_ref` again right after `pacer.before` when the command checked a ref.

The code change is in `abx/abx/cli.py` (17 lines). `DESIGN-abx.md` gains 2 lines and `DECISIONS.md` gains 36.

### Tests

`abx/tests/test_stale_ref.py` gains 72 lines. They cover a ref act on a page ref, and a `type` on a frame ref, whose document loads anew in another renderer process during the pacing wait. Each act must refuse with `stale ref, run snapshot` and send no input. On main's code, the page cases and the frame case of `type` press or move onto another node (red.txt).

### Evidence

- The full unit suite gave 1047 passed at the code commit (6e1a0b43) and again at the verifier re-check commit (eaffdf7c).
- Integration on lane A ports gave 267 PASS, 0 FAIL, and 12 not exercised for the locked screen.
- In a real Chrome, main pressed the wrong row 3 of 3 and the branch refused 3 of 3.
- `evidence/` also holds the mutants, the tests-untouched diff, the gatekeeper gates and a unit run on the merged branch. The commit messages give no count for that run.

### Unproven and deferred

- Page refs of select and upload have no unit test.
- An upload on a cross-site frame ref is refused before the wait.
- Code review round 2 ended pass-with-fixes. Its one should-fix was that REPORT.md and this PR body misstated what select and upload cover. REPORT.md now matches the code (review item R2-1), and the two points above state the coverage.
- Three review nits are deferred to issue #424, and `DECISIONS.md` records the deferral.
- Round 2 also raised a new nit on the pacing slot a refused act keeps. The commit messages do not say whether it is among the three deferred.

## P2

Five changes merged on main since midnight, and nothing in my notes needs a decision from you. Times are +0800, as of 07:40 on 2026-12-21.

- 00:35: a fix to back, which now goes back in a tab still loading or crashed (issue #334, PR #417).
- 04:49: a fix to type, which now refuses when keys sent into a mention chip leave the editor's text unchanged (issue #228, PR #419). Two review nits are deferred to issue #420.
- 05:39: autocomplete tests, with a suggestion-list fixture, checks and a SKILL.md recipe (issue #356, PR #418). The nits are deferred to issue #421.
- 06:58: a fix to refs, which checks a ref's documents again after the act's pacing wait (issue #309, PR #422). Three nits are deferred to issue #424.
- 07:40: slider tests, with a range slider fixture, checks and a SKILL.md keyboard recipe (issue #357, PR #423). Four nits are deferred to issue #426.

The gatekeeper's verdict on the refs fix (issue #309) records that the integration run (`t_abx.py`, focus checks included) was not exercised on the merged branch. The rounds before the merge gave 267 PASS, 0 FAIL and 12 not exercised (screen locked).

The slider reviewer's observation is open as issue #425. In one `t_abx.py` load, with the screen locked, the page saw three consecutive key holds of exactly 82.7 ms.
