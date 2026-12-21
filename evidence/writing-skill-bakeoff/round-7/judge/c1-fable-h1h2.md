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

### Unproven

- Page refs of select and upload have no unit test.
- An upload on a cross-site frame ref is refused before the wait.

Review round 2 found that `REPORT.md` and the PR body misstated this coverage. `REPORT.md` now matches the code (R2-1).

### Deferred

Three review nits are deferred to a follow-up issue (#424), and `DECISIONS.md` records the deferral. Round 2 listed three nits still open from round 1 and one new nit on the pacing slot a refused act keeps. The four empty r1-verifier `.log` files are removed (R2-4).


## P1 candidate B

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


## P1 candidate C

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


## P1 candidate D

A ref act now checks the ref's documents a second time, right after its pacing wait, and refuses with `stale ref, run snapshot` if a document has loaded anew (#309).

### The bug

A ref act checked the page's document before `act` slept for its pacing turn. For type, select and upload it also checked the ref's out-of-process frames at that point. A load of the same URL into a new renderer process during that sleep gave the old backend id to another node. abx pressed that node and printed ok. In a real Chrome on main, 3 of 3 runs pressed Cancel 8:10 AM for the snapshot's Cancel 9:20 AM.

### The change

- `check_ref` now also checks the out-of-process frames this command has attached.
- `act` runs `check_ref` again right after `pacer.before` when the command checked a ref.

The code change is in `abx/abx/cli.py` (17 lines). `DESIGN-abx.md` gains 2 lines and `DECISIONS.md` gains 36.

### Tests

`abx/tests/test_stale_ref.py` is new (72 lines). It covers a ref act on a page ref, and a `type` on a frame ref, whose document loads anew in another renderer process during the pacing wait. Each act must refuse with `stale ref, run snapshot` and send no input. On main's code, the page cases and the frame case of `type` press or move onto another node (red.txt).

### Evidence

- The full unit suite passes: 1047 passed at 6e1a0b43 and again at eaffdf7c.
- Integration on lane A ports gave 267 PASS, 0 FAIL, and 12 not exercised for the locked screen.
- In a real Chrome, main pressed the wrong row 3 of 3 and the branch refused 3 of 3.
- `evidence/` also holds the mutants, the tests-untouched diff, the gatekeeper gates and a unit run on the merged branch. The commit messages give no count for that run.

### Unproven and deferred

- No unit test covers select or upload on a page ref.
- An upload on a cross-site frame ref is refused before the wait.
- Code review round 2 ended pass-with-fixes. Its one should-fix was that REPORT.md and this PR body misstated what select and upload cover. REPORT.md now matches the code (R2-1), and the two points above state the coverage.
- Three review nits are deferred to #424, and `DECISIONS.md` records the deferral.
- Round 2 also raised a new nit on the pacing slot a refused act keeps. The commit messages do not say whether it is among the three deferred.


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

Five changes merged on main since midnight, and nothing in my notes needs a decision from you. Two items further down are worth knowing about. Times are +0800, as of 07:40 on 2026-12-21.

- 00:35: a fix to back, which now goes back in a tab still loading or crashed (#334, PR #417).
- 04:49: a fix to type, which now refuses when keys sent into a mention chip leave the editor's text unchanged (#228, PR #419). Two review nits are deferred to #420.
- 05:39: autocomplete tests, with a suggestion-list fixture, checks and a SKILL.md recipe (#356, PR #418). The nits are deferred to #421.
- 06:58: a fix to refs, which checks a ref's documents again after the act's pacing wait (#309, PR #422). Three nits are deferred to #424.
- 07:40: slider tests, with a range slider fixture, checks and a SKILL.md keyboard recipe (#357, PR #423). Four nits are deferred to #426.

The two items to know about:

- The integration run (`t_abx.py`, focus checks included) was not exercised on the merged branch for the refs fix (#309). The gatekeeper's verdict records this. The rounds before the merge gave 267 PASS, 0 FAIL and 12 not exercised, because the screen was locked.
- The slider reviewer's observation is open as its own issue (#425). In one `t_abx.py` load, with the screen locked, the page saw three consecutive key holds of exactly 82.7 ms.


## P2 candidate B

Five changes merged on main since midnight, and nothing in my notes needs a decision from you. Times are +0800, as of 07:40 on 2026-12-21.

- 00:35: a fix to back, which now goes back in a tab still loading or crashed (issue #334, PR #417).
- 04:49: a fix to type, which now refuses when keys sent into a mention chip leave the editor's text unchanged (issue #228, PR #419). Two review nits are deferred to issue #420.
- 05:39: autocomplete tests, with a suggestion-list fixture, checks and a SKILL.md recipe (issue #356, PR #418). The nits are deferred to issue #421.
- 06:58: a fix to refs, which checks a ref's documents again after the act's pacing wait (issue #309, PR #422). Three nits are deferred to issue #424.
- 07:40: slider tests, with a range slider fixture, checks and a SKILL.md keyboard recipe (issue #357, PR #423). Four nits are deferred to issue #426.

The gatekeeper's verdict on the refs fix (issue #309) records that the integration run (`t_abx.py`, focus checks included) was not exercised on the merged branch. The rounds before the merge gave 267 PASS, 0 FAIL and 12 not exercised (screen locked).

The slider reviewer's observation is open as issue #425. In one `t_abx.py` load, with the screen locked, the page saw three consecutive key holds of exactly 82.7 ms.


## P2 candidate C

Five changes merged on main since midnight, and the notes name nothing that needs your decision. Two items remain open and are listed at the end. Times are +0800, as of 07:40 on 2026-12-21.

- 00:35: `back` goes back in a tab that is still loading or crashed (#334, PR #417).
- 04:49: `type` refuses when keys sent into a mention chip leave the editor's text unchanged (#228, PR #419). Two review nits are deferred to #420.
- 05:39: Autocomplete tests add a suggestion-list fixture, checks and a SKILL.md recipe (#356, PR #418). The nits are deferred to #421.
- 06:58: A ref act checks the ref's documents again after the act's pacing wait (#309, PR #422). Three nits are deferred to #424.
- 07:40: Slider tests add a range slider fixture, checks and a SKILL.md keyboard recipe (#357, PR #423). Four nits are deferred to #426.

Open items:

- The ref fix merged without an integration run on the merged branch. The gatekeeper verdict marks `t_abx.py`, focus checks included, as not exercised there. The rounds before the merge gave 267 PASS, 0 FAIL and 12 not exercised (screen locked).
- The slider reviewer observed three equal key holds, and that observation has its own open issue (#425). The page saw three consecutive key holds of exactly 82.7 ms in one `t_abx.py` load, with the screen locked.


## P2 candidate D

Five changes merged on main since midnight, and the notes name nothing that needs your decision. Times are +0800, as of 07:40 on 2026-12-21.

- 00:35: `back` goes back in a tab that is still loading or crashed (#334, PR #417).
- 04:49: `type` refuses when keys sent into a mention chip leave the editor's text unchanged (#228, PR #419). Two review nits are deferred to a follow-up issue (#420).
- 05:39: Autocomplete tests add a suggestion-list fixture, checks and a SKILL.md recipe (#356, PR #418). The nits are deferred to a follow-up issue (#421).
- 06:58: A ref act checks the ref's documents again after the act's pacing wait (#309, PR #422). Three nits are deferred to a follow-up issue (#424).
- 07:40: Slider tests add a range slider fixture, checks and a SKILL.md keyboard recipe (#357, PR #423). Four nits are deferred to a follow-up issue (#426).

The ref fix merged without an integration run on the merged branch. The gatekeeper verdict marks `t_abx.py`, focus checks included, as not exercised there. The rounds before the merge gave 267 PASS, 0 FAIL and 12 not exercised (screen locked).

The slider reviewer observed three equal key holds, and that observation has its own open issue (#425). The page saw three consecutive key holds of exactly 82.7 ms in one `t_abx.py` load, with the screen locked.
