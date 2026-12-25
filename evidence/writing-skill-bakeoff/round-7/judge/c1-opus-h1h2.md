# Judge packet

For each task: the TASK exactly as the writers got it (a Context line that says what to write and for whom, a Source line, then the material), then candidate drafts labelled A–D in random order. Every candidate was written from that material alone.


---

# P1

## P1 TASK

Context: Task: write the description (body) of the pull request that merges this branch. Readers: the project owner, who reviews it in under a minute. The material is the branch's commit list, the messages of its test commit, its code commit and three of its evidence commits, and the diff summary of the files outside evidence/.
Source: PR #422 commits and `git show --stat 267cad53` (agent-browser)

Branch commits, oldest first:

```
910bdf48 tests for #309
6e1a0b43 fix(refs): check a ref's documents again after the act's pacing wait (#309)
17485f0d evidence(#309): coder round 1 runs, verdict and report
aea55c33 evidence(#309): verifier round 1 runs, verdict and gate
497f04c1 evidence(#309): code review round 1, verdict and gate
869425e3 evidence(#309): review fix wave 1, report states the real-Chrome frame run
eaffdf7c evidence(#309): verifier re-check after review fix wave 1, gate pass
f248a317 evidence(#309): code review round 2, verdict and gate
3c74f6e2 Merge origin/main into issue/309-ref-check-after-wait
f7f04810 evidence(#309): gatekeeper gates, merged-branch unit run, report and deferral to #424
```

910bdf48 tests for #309:
A ref act on a page ref, or on a frame ref of `type`, whose document loads anew in another renderer process during the act's pacing wait must refuse with `stale ref, run snapshot` and send no input. On main's code the page cases and the frame case of `type` press or move onto another node (red.txt).

6e1a0b43 fix(refs): check a ref's documents again after the act's pacing wait (#309):
A ref act checked the page's document, and for type, select and upload the ref's out-of-process frames, before `act` slept for its pacing turn. A load of the same URL into a new renderer process during that sleep gave the old backend id to another node, and abx pressed it and printed ok (real Chrome, main: 3 of 3 runs pressed Cancel 8:10 AM for the snapshot's Cancel 9:20 AM).
check_ref now also checks the out-of-process frames this command has attached, and act runs it again right after pacer.before when the command checked a ref.

17485f0d evidence(#309): coder round 1 runs, verdict and report:
Full unit suite at 6e1a0b43 (1047 passed), integration on lane A ports (267 PASS, 0 FAIL, 12 not exercised for the locked screen), main vs branch in a real Chrome (main pressed the wrong row 3 of 3, the branch refused 3 of 3), mutants, the tests-untouched diff, verdict.json (gate pass) and REPORT.md.

f248a317 evidence(#309): code review round 2, verdict and gate:
pass-with-fixes: one should-fix (REPORT.md and the PR body misstate what select and upload cover: page refs of both have no unit test, and an upload on a cross-site frame ref is refused before the wait), three nits still open from round 1 and one new nit on the pacing slot a refused act keeps. Full unit suite at eaffdf7c: 1047 passed.

f7f04810 evidence(#309): gatekeeper gates, merged-branch unit run, report and deferral to #424:
REPORT.md: the Unproven item on select and upload now matches the code (R2-1), plus Gatekeeper and Deferred sections and regenerated tables. DECISIONS.md records the deferral of three nits to #424. The four empty r1-verifier .log files are removed (R2-4).

Diff summary outside evidence/:

```
 DECISIONS.md                | 36 +
 DESIGN-abx.md               |  2 +
 abx/abx/cli.py              | 17 +-
 abx/tests/test_stale_ref.py | 72 +
```


## P1 candidate A

A ref act now refuses with `stale ref, run snapshot` and sends no input when the ref's document loads anew in another renderer process during the act's pacing wait (#309).

### The bug

A ref act checked the page's document before `act` slept for its pacing turn. For `type`, `select` and `upload`, it also checked the ref's out-of-process frames at that point. If the same URL loaded into a new renderer process during that sleep, the old backend id went to another node, and abx pressed that node and printed ok. In a real Chrome on main, 3 of 3 runs pressed Cancel 8:10 AM for the snapshot's Cancel 9:20 AM.

### The fix

- `check_ref` now also checks the out-of-process frames this command has attached.
- `act` runs `check_ref` again right after `pacer.before` when the command checked a ref.

### Tests and evidence

- New tests cover a page ref and a frame ref of `type`. On main's code, the page cases and the frame case of `type` press or move onto another node.
- The full unit suite passed with 1047 tests at the fix commit, and again with 1047 after review fix wave 1.
- Integration on lane A ports gave 267 PASS, 0 FAIL and 12 not exercised because the screen was locked.
- In a real Chrome, main pressed the wrong row 3 of 3 times and the branch refused 3 of 3 times.
- Mutants and the tests-untouched diff are in `evidence/`.

### What is not covered

- Page refs of `select` and `upload` have no unit test.
- An `upload` on a cross-site frame ref is refused before the wait.

### Review

Code review round 2 passed with fixes. The one should-fix asked REPORT.md and this description to state the `select` and `upload` coverage correctly, and REPORT.md now does (R2-1). The four empty r1-verifier `.log` files are removed (R2-4). Three nits are deferred to #424, and DECISIONS.md records the deferral. The branch has origin/main merged in.

### Files outside evidence/

```
 DECISIONS.md                | 36 +
 DESIGN-abx.md               |  2 +
 abx/abx/cli.py              | 17 +-
 abx/tests/test_stale_ref.py | 72 +
```


## P1 candidate B

A ref act now refuses with `stale ref, run snapshot` and sends no input when the ref's document loads anew in another renderer process during the act's pacing wait (#309).

### The bug

A ref act checked the page's document before `act` slept for its pacing turn. For `type`, `select` and `upload`, it also checked the ref's out-of-process frames at that point. If the same URL loaded into a new renderer process during that sleep, the old backend id went to another node, and abx pressed that node and printed ok. In a real Chrome on main, 3 of 3 runs pressed Cancel 8:10 AM for the snapshot's Cancel 9:20 AM.

### The fix

- `check_ref` now also checks the out-of-process frames this command has attached.
- `act` runs `check_ref` again right after `pacer.before` when the command checked a ref.

### Tests and evidence

- New tests cover page refs and a frame ref of `type`. On main's code, the page cases and the frame case of `type` press or move onto another node.
- The full unit suite passed with 1047 tests at the fix commit, and again with 1047 after review fix wave 1.
- Integration on lane A ports gave 267 PASS, 0 FAIL and 12 not exercised because the screen was locked.
- In a real Chrome, main pressed the wrong row 3 of 3 times and the branch refused 3 of 3 times.
- Mutants and the tests-untouched diff are in `evidence/`.

### What is not covered

- Page refs of `select` and `upload` have no unit test.
- An `upload` on a cross-site frame ref is refused before the wait.

### Review

Code review round 2 passed with fixes. Its one should-fix found that REPORT.md and this description misstated the `select` and `upload` coverage, and REPORT.md now matches the code (R2-1). The four empty r1-verifier `.log` files are removed (R2-4). Three nits are deferred to #424, and DECISIONS.md records the deferral. The branch has origin/main merged in.

### Files outside evidence/

```
 DECISIONS.md                | 36 +
 DESIGN-abx.md               |  2 +
 abx/abx/cli.py              | 17 +-
 abx/tests/test_stale_ref.py | 72 +
```


## P1 candidate C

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


## P1 candidate D

A ref act now checks the ref's documents again after the act's pacing wait, so it refuses a stale ref and no longer presses another node (#309).

### The bug

A ref act checked the page's document before `act` slept for its pacing turn. For `type`, `select` and upload it also checked the ref's out-of-process frames. If a load of the same URL into a new renderer process happened during that sleep, the old backend id went to another node. abx pressed that node and printed ok. In a real Chrome on main, 3 of 3 runs pressed Cancel 8:10 AM for the snapshot's Cancel 9:20 AM.

### The change

- `check_ref` also checks the out-of-process frames this command has attached.
- `act` runs `check_ref` again right after `pacer.before` when the command checked a ref.

Files outside `evidence/`:

```
 DECISIONS.md                | 36 +
 DESIGN-abx.md               |  2 +
 abx/abx/cli.py              | 17 +-
 abx/tests/test_stale_ref.py | 72 +
```

### Tests and evidence

- New tests cover a ref act on a page ref, and on a frame ref of `type`, whose document loads anew in another renderer process during the pacing wait. The act must refuse with `stale ref, run snapshot` and send no input. On main, the page cases and the frame case of `type` press or move onto another node (red.txt).
- The full unit suite passed (1047) at 6e1a0b43 and again at eaffdf7c.
- Integration on lane A ports gave 267 PASS and 0 FAIL. The locked screen left 12 not exercised.
- In a real Chrome, main pressed the wrong row 3 of 3 times and the branch refused 3 of 3 times.
- Mutants and the tests-untouched diff are in `evidence/`.

### What is not covered

Page refs of `select` and upload have no unit test. An upload on a cross-site frame ref is refused before the wait. REPORT.md now states this (R2-1).

### Review

Code review round 2 passed with fixes. The should-fix is done. DECISIONS.md records the deferral of three nits to #424.


---

# P2

## P2 TASK

Context: Task: write a reply to the owner, who asked in chat: "What merged overnight, and is anything waiting on me?" Readers: the owner, one person, reading on a phone. The material is the coordinator's raw notes.
Source: loop-5 notes assembled from `git log` on main, DECISIONS.md and the open issue list

```
loop 5 (burn-down), notes as of 2026-12-21 07:40 +0800
merged on main since midnight (commit, time +0800, title, issue, PR):
  af9ed17a 00:35 fix(back): go back in a tab still loading or crashed (#334) PR #417
  cb1bcdd0 04:49 fix(type): refuse when keys sent into a mention chip leave the editor's text unchanged (#228) PR #419
  a47d5775 05:39 test(autocomplete): suggestion-list fixture, checks and SKILL.md recipe (#356) PR #418
  267cad53 06:58 fix(refs): check a ref's documents again after the act's pacing wait (#309) PR #422
  ea107988 07:40 test(slider): range slider fixture, checks and SKILL.md keyboard recipe (#357) PR #423
deferred at merge:
  #228: two review nits -> #420
  #356: nits -> #421
  #309: three nits -> #424
  #357: four nits -> #426; the reviewer's observation of three equal key holds -> #425
#309 gatekeeper verdict, not exercised: integration t_abx.py on the merged branch, focus checks included. Rounds before the merge: 267 PASS, 0 FAIL, 12 not exercised (screen locked).
#425 (open): page saw three consecutive key holds of exactly 82.7 ms in one t_abx.py load (screen locked).
```


## P2 candidate A

Five PRs merged on main overnight. The notes mark nothing as waiting on you, though two open items may be worth a look.

### Merged since midnight (+0800)

- 00:35: `back` works in a tab that is still loading or has crashed (#334, PR #417).
- 04:49: `type` refuses when keys sent into a mention chip leave the editor's text unchanged (#228, PR #419).
- 05:39: An autocomplete suggestion-list fixture landed, with checks and a SKILL.md recipe (#356, PR #418).
- 06:58: A ref act checks the ref's documents again after the act's pacing wait (#309, PR #422).
- 07:40: A range slider fixture landed, with checks and a SKILL.md keyboard recipe (#357, PR #423).

### Open items

- The ref-check fix (#309) has no integration run on the merged branch. The gatekeeper marked `t_abx.py` as not exercised there, focus checks included. The rounds before the merge gave 267 PASS, 0 FAIL and 12 not exercised because the screen was locked.
- The page saw three consecutive key holds of exactly 82.7 ms in one `t_abx.py` load with the screen locked. The slider reviewer raised this, and it is open as #425.

### Nits deferred at merge

- Mention-chip fix: two review nits went to #420.
- Autocomplete fixture: nits went to #421.
- Ref-check fix: three nits went to #424.
- Slider fixture: four nits went to #426.

These notes are as of 07:40.


## P2 candidate B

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


## P2 candidate C

Five PRs merged on main overnight. The notes mark nothing as waiting on you, though two open items may be worth a look.

### Merged since midnight (+0800)

- 00:35: `back` works in a tab that is still loading or has crashed (#334, PR #417).
- 04:49: `type` refuses when keys sent into a mention chip leave the editor's text unchanged (#228, PR #419).
- 05:39: An autocomplete suggestion-list fixture landed, with checks and a SKILL.md recipe (#356, PR #418).
- 06:58: A ref act checks the ref's documents again after the act's pacing wait (#309, PR #422).
- 07:40: A range slider fixture landed, with checks and a SKILL.md keyboard recipe (#357, PR #423).

### Open items

- The ref-check fix (#309) has no integration run on the merged branch. The gatekeeper marked `t_abx.py` as not exercised there, focus checks included. The rounds before the merge gave 267 PASS, 0 FAIL and 12 not exercised because the screen was locked.
- The page saw three consecutive key holds of exactly 82.7 ms in one `t_abx.py` load with the screen locked. The slider reviewer raised this, and it is open in #425.

### Nits deferred at merge

- Mention-chip fix: two review nits went to #420.
- Autocomplete fixture: nits went to #421.
- Ref-check fix: three nits went to #424.
- Slider fixture: four nits went to #426.

These notes are as of 07:40.


## P2 candidate D

Five fixes and tests merged on main since midnight. The notes mark nothing as waiting on you. One merge has an unrun check, and one oddity is open as an issue.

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
