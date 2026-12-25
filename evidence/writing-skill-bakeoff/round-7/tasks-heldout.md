## P1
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

## P2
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
