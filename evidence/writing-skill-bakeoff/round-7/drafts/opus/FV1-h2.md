## P1

A ref act now checks the ref's documents again after the act's pacing wait. It refuses a stale ref and no longer presses another node (#309).

### The bug

A ref act checked the page's document before `act` slept for its pacing turn. For `type`, `select` and upload it also checked the ref's out-of-process frames. If a load of the same URL into a new renderer process happened during that sleep, the old backend id went to another node. abx pressed that node and printed ok. In a real Chrome on main, 3 of 3 runs pressed Cancel 8:10 AM for the snapshot's Cancel 9:20 AM.

### The change

- `check_ref` also checks the out-of-process frames this command has attached.
- `act` runs `check_ref` again right after `pacer.before` when the command checked a ref.

Outside `evidence/`, the branch changes 17 lines in `abx/abx/cli.py`, adds 72 lines in `abx/tests/test_stale_ref.py`, adds 36 lines to `DECISIONS.md` and adds 2 lines to `DESIGN-abx.md`.

### Tests and evidence

- New tests cover a ref act on a page ref, and on a frame ref of `type`, whose document loads anew in another renderer process during the pacing wait. The act must refuse with `stale ref, run snapshot` and send no input. On main, the page cases and the frame case of `type` press or move onto another node (red.txt).
- The full unit suite passed (1047) at commit 6e1a0b43 and again at commit eaffdf7c.
- Integration on lane A ports gave 267 PASS and 0 FAIL. The locked screen left 12 not exercised.
- In a real Chrome, main pressed the wrong row 3 of 3 times and the branch refused 3 of 3 times.
- Mutants and the tests-untouched diff are in `evidence/`.

### What is not covered

Page refs of `select` and upload have no unit test. An upload on a cross-site frame ref is refused before the wait. REPORT.md now states this (R2-1).

### Review

Code review round 2 passed with fixes. The should-fix is done. DECISIONS.md records that three nits are deferred to a follow-up issue (#424).

## P2

Five changes merged on main since midnight. The notes mark nothing as waiting on you. One merge has an unrun check, and one oddity is open as an issue.

### Merged (times +0800)

- 00:35: going back in a tab still loading or crashed (#334, PR #417)
- 04:49: `type` refuses when keys sent into a mention chip leave the editor's text unchanged (#228, PR #419)
- 05:39: a suggestion-list fixture, checks and SKILL.md recipe for autocomplete (#356, PR #418)
- 06:58: a ref act checks its documents again after the pacing wait (#309, PR #422)
- 07:40: a range slider fixture, checks and SKILL.md keyboard recipe (#357, PR #423)

### Worth a look

- The stale-ref fix merged without integration on the merged branch. The gatekeeper lists `t_abx.py` on the merged branch, focus checks included, as not exercised. Rounds before the merge gave 267 PASS, 0 FAIL and 12 not exercised with the screen locked (#309).
- A page saw three consecutive key holds of exactly 82.7 ms in one `t_abx.py` load, with the screen locked. The slider reviewer noticed it, and it is open (#425).

### Deferred review nits

- mention chip: two nits (#420)
- autocomplete: nits (#421)
- stale ref: three nits (#424)
- slider: four nits (#426)
