# #166 A challenge counts once per showing

**What changed.** A challenge doubles the pacing multiplier (every gap on every site, capped at 4x, for 24 h). abx
used to double it every time it saw a challenge, so the `abx snapshot` that SKILL.md prescribes after the user's
hand-off counted a still-showing check a second time. One block page plus that one look put every site at 4x. Now
`Run.check_challenge` (`abx/abx/cli.py`) keeps the counted document's `performance.timeOrigin` in the agent state
(`challenge_doc`, read with the existing `DOC_JS` in the isolated world) and counts only:

- a new document (a reload, the next page),
- a check that cleared and came back in the same document (a single-page app): a look that reads the counted
  document and finds no challenge forgets `challenge_doc` (fix rounds 1 and 2, verifier findings V1 and R2-1),
- or one whose identity cannot be read (errs toward slowing down, D7),
- and never on localhost/127.0.0.1 or with `ABX_PACE=0`, where pacing and the 429/503 hold are already off.

The `challenge:` line and exit 3 still come on every look. No new CDP method, no new tell; `pace.py` is unchanged.

**Proof.** Unit (`abx/tests/test_challenge_count.py`, whole commands through `Run.main` + `Run.close` on a fake
Chrome): `open` then two `snapshot`s of one challenge document leave 2.0 (main: 4.0); a new document then gives 4.0;
127.0.0.1 and `ABX_PACE=0` leave 1.0 (main: 4.0); an unreadable document counts. Red at tests commit 3c1f1bc
(`r1-coder/red.txt`), green at ef6221f (`r1-coder/unit.txt`). `r1-coder/mutations.txt` undoes each line of the fix in turn, and each time a test fails.
Integration (`r1-coder/proof.txt`): the 127.0.0.1 block page opened and looked at again hands off twice and leaves 1.0;
a block page on `[::1]` (paced, scratch `ABX_HOME`) opened then snapshotted twice hands off three times and leaves
`pacing.json` `"mult": 2.0`. Main's code gives 4.0 for both. Main vs branch on the same `t_abx.py`: nothing passes on
main and fails on the branch (`r1-coder/main-vs-branch.txt`).

**Decisions made without you** (DECISIONS.md, "#166"): the multiplier stays global (one for every domain), as the
code and DESIGN-abx.md have had it since 730a96a, although DECISIONS.md Round 1 says "per-domain". Global is the
conservative choice, since after a challenge every site goes slower. Undo: key `mult`/`last_challenge` by domain in
`pace.Pacer`. The issue's Done-when asks for 2.0 on a local page and 1.0 on a pace-skipped domain, which conflict
on 127.0.0.1, so the 2.0 proof runs on a local `[::1]` server (as the 429 and caps checks do).

**Fix round 1 (V1).** Keyed on the document alone, a check that cleared and came back in one document never
counted again; main counted it (verifier S5: main 4.0, branch 2.0). Now the look that finds it gone forgets the
document. Red then green: `rf1-coder/red.txt` (2.0 != 4.0), `rf1-coder/proof-unit.txt` (6 passed). Real Chrome,
same script as the verifier's: S5 2.0 before (`rf1-coder/repro-before.txt`), 4.0 after (`rf1-coder/repro-after.txt`),
S1-S4 unchanged. Forgetting on every look instead fails the issue's own test (`rf1-coder/mutations.txt`). Known
limit (DECISIONS.md): a check that clears and comes back between two looks is, to abx, one that never cleared.

**Fix round 2 (R2-1).** Round 1 forgot `challenge_doc` on any look that found no challenge. An act's look reads only
the page, not its frames, so after `snapshot` counted a captcha inside a nested cross-site frame, any act forgot it
and the next `snapshot` of the same still-showing check counted it again (verifier S6: 4.0, main 4.0). Now a look with
no challenge reads the identity of each document it looked at (only while `challenge_doc` is set) and forgets it only
when one of them is the counted document. It uses the same `DOC_JS` read and no new CDP method. A look at another tab
no longer forgets it either. Red then green: `rf2-coder/red.txt` (4.0 != 2.0), `rf2-coder/proof-unit.txt` (7 passed).
Deleting the block fails only the V1 test. Round 1's unconditional forget fails only the R2-1 test
(`rf2-coder/mutations.txt`). Real Chrome S6 now 2.0 (`rf2-coder/probe-frame-branch.txt`), S1-S5 unchanged
(`rf2-coder/repro-branch.txt`), `t_abx.py` run 3 116/0/3 (`rf2-coder/integration-run3.txt`).

**Unproven / not exercised.** The focus checks (screen locked, `r1-coder/screen-state.txt`, `rf1-coder/screen-state.txt`, `rf2-coder/screen-state.txt`); the diff touches no launch
or focus code. Check 114 (#164 combobox) failed once on main's code from the 300 ms key-window flake of open issue #209;
it passed on the branch. In fix round 2's runs, run 1 failed only that same check 114 (the same #209 key window) and run 2
only the #34 wait-popup check (open flake #149). Each passed in the other runs, and run 3 had no FAIL
(`rf2-coder/main-vs-branch.txt`). Out of scope and unchanged from main: an act on a page whose captcha sits inside an
iframe prints `ok` (exit 0). Only `snapshot` hands it off (`rf2-coder/verdict.json` C2; filed as #216).


**Final verifier and review (r3-verifier, r1-review, both gate pass at d944f3b / f56745b).** The verifier re-ran
everything on the final code: unit 527 passed, the 7 challenge tests (`r3-verifier/proof-unit.txt`), real Chrome
S1-S6 (`r3-verifier/repro-branch.txt`, `r3-verifier/probe-frame-branch.txt`: S6 now 2.0, main 4.0), the same
scripts on main (`r3-verifier/main-vs-branch.txt`: branch better on S1-S3 and S6, equal on S4-S5), and `t_abx.py`
116/0/3 on the rerun (`r3-verifier/integration-rerun.txt`; run 1's one FAIL was the #209 key-window flake in a check
that runs before any challenge). The reviewer read the whole diff and found three nits only. After f56745b the
branch adds only the review's evidence. Tests changed after the tests commit 3c1f1bc: additions only, so no ruling
was needed (`r1-review/tests-diff.txt`). Gatekeeper: every verdict's gate in `gates.txt`; `origin/main` 8495ad2 is
still the merge base, so the merge was a no-op and the full suite passed again on macOS (`rebased-tests.txt`, 527).

**Deferred: #214.** V3-1 (no test pins the frame-tab half of the forgetting loop; mutant M3 survives,
`r3-verifier/mutations.txt`), V3-2 (DECISIONS wording: `challenge_doc` stays set until the next challenge), RV1-1
(two tab walks and a leaked loop variable) and RV1-2 (docstring repeats DESIGN-abx.md). All are nits; recorded in
DECISIONS.md. RV1-3 (this report lacked r3) is fixed by regenerating the tables below.

**Filed from this issue.** #214 (the deferred nits), #215 (README says sites don't slow each other, but the
challenge multiplier is global; r1-verifier V2), #216 (an act does not hand off a captcha inside an iframe; main
too). A proposed duplicate of #216 that also described R2-1, since fixed, was dropped.

**Decisions made without you.** The multiplier stays global (above, and DECISIONS.md "#166"). The `[::1]` server
stands in for a paced local page. The four nits above were deferred to #214 rather than given a fifth round.

## Checks and findings

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-166-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD ef6221f: 525 passed (520 on main + 5 in test_challenge_count.py) | pass | `r1-coder/unit.txt` |
| integration t_abx.py at HEAD ef6221f: 116 PASS, 0 FAIL, 3 not exercised (screen lock only) | pass | `r1-coder/integration.txt` |
| issue proof (unit, fake Chrome through Run.main + Run.close): red at tests commit 3c1f1bc with main's code (open + 2 snapshots of one document give 4.0, not 2.0; 127.0.0.1 and ABX_PACE=0 give 4.0, not 1.0), green at HEAD; a new document gives 4.0 on both; mutations.txt undoes each line of the fix in turn and a test fails each time | pass | `r1-coder/red.txt` |
| issue proof (integration): 127.0.0.1 block page opened and snapshotted, exit 3 both times, mult 1.0 (main 4.0); [::1] block page (paced, scratch ABX_HOME) opened then snapshotted twice, exit 3 all three times, pacing.json mult 2.0 (main 4.0); existing 'multiplier bumped + screenshot' 2.0 (main 4.0) | pass | `r1-coder/proof.txt` |
| main vs branch, same t_abx.py at 3c1f1bc: no check passes on main and fails on the branch; 4 go FAIL -> PASS (3 #166 checks, plus the #164 combobox check, a known flake: see C1) | pass | `r1-coder/main-vs-branch.txt` |
| tests untouched after the tests commit 3c1f1bc: added lines only (9 added, 0 removed in test_challenge_count.py); the tests commit itself adds lines only vs origin/main (98 + 44, 0 removed) | pass | `r1-coder/tests-diff.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before both runs; integration.txt lists them as NOT-EXERCISED. The diff touches no launch or focus code. |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-166-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 1, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 3ef0232: 525 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at HEAD 3ef0232: 116 PASS, 0 FAIL, 3 not exercised (screen lock only); the three #166/challenge checks PASS | pass | `r1-verifier/integration.txt` |
| tests untouched: tests commit 3c1f1bc..HEAD adds lines only (test_challenge_count.py +9/-0); branch vs merge-base +107/-0 and +44/-0; no merge commits; no ruling needed | pass | `r1-verifier/tests-diff.txt` |
| issue proof (unit): the Done-when tests pass: open + 2 snapshots of one document 2.0, new document 4.0, 127.0.0.1 and ABX_PACE=0 1.0, unreadable document counts | pass | `r1-verifier/proof-unit.txt` |
| issue proof (real Chrome, local pages, scratch ABX_HOME): [::1] block page open then snapshot leaves pacing.json mult 2.0 (S1); 127.0.0.1 and ABX_PACE=0 leave no mult (S2, S3); a second document gives 4.0 (S4) | pass | `r1-verifier/repro-branch.txt` |
| main vs branch, same issue reproduction S1-S4: main 4.0/4.0/4.0/4.0, branch 2.0/none/none/4.0 (branch better or equal on every issue scenario) | pass | `r1-verifier/main-vs-branch-repro.txt` |
| main vs branch, same t_abx.py (main 8495ad2 code vs HEAD): no check PASS on main and not PASS on branch; 3 #166 checks FAIL -> PASS | pass | `r1-verifier/main-vs-branch-integration.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before every run; integration.txt and integration-main.txt list them NOT-EXERCISED. The diff touches no launch or focus code. |

Findings:
- **V1** (blocking) Severity (a), main does better on the same reproduction. The key is the document, not the challenge: once a document was challenged, a NEW challenge in that same document never counts again. Reproduction S5 (a single-page-app style page, one document): click shows a block title (exit 3, mult 2.0); it clears (the user solved it) and the prescribed `abx snapshot` sees no challenge (exit 0); the next click shows a block title again (exit 3). Main counts the second challenge (mult 4.0); the branch leaves 2.0. DESIGN says 'Challenge seen -> multiplier x2' and TELLS D7 relies on that backoff after a challenge, so on SPAs with in-page captchas (reCAPTCHA in a modal after submit) a site that escalates gets no extra backoff from abx for as long as the document lives. No unit or integration check covers a challenge that clears and returns in the same document. — r1-verifier/repro-branch.txt (S5: second click exit=3 mult=2.0) vs r1-verifier/repro-main.txt (S5: mult=4.0); summary in r1-verifier/main-vs-branch-repro.txt; page r1-verifier/www/rechallenge.html; script r1-verifier/repro.py

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-166-coder-fix1", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite with the fix (code of HEAD 98e159b): 526 passed (525 + the V1 test) | pass | `rf1-coder/unit.txt` |
| integration t_abx.py at HEAD 98e159b: 116 PASS, 0 FAIL, 3 not exercised (screen lock only); the three #166/challenge checks PASS | pass | `rf1-coder/integration.txt` |
| tests untouched after tests commit 3c1f1bc: added lines only (18 added, 0 removed, all in test_challenge_count.py); no merge commits on the branch; no ruling needed | pass | `rf1-coder/tests-diff.txt` |
| issue proof (unit, fake Chrome through Run.main + Run.close) at HEAD 98e159b: open + 2 snapshots of one document 2.0; new document 4.0; 127.0.0.1 and ABX_PACE=0 1.0; unreadable document counts; V1: a check that clears and returns in the same document 4.0 (red before the fix: red.txt; forgetting on every look fails the once-per-document test: mutations.txt) | pass | `rf1-coder/proof-unit.txt` |
| issue proof (real Chrome on 9335, local pages, scratch ABX_HOME, verifier's repro.py): S1 [::1] open + snapshot mult 2.0; S2 127.0.0.1 and S3 ABX_PACE=0 no mult; S4 a second document 4.0; S5 a check that clears and returns in one document 4.0 (2.0 before the fix: repro-before.txt) | pass | `rf1-coder/repro-after.txt` |
| main vs branch: same t_abx.py, no check PASS on main and not PASS on branch (3 #166 checks FAIL -> PASS); same repro.py, branch better on S1-S3, equal on S4-S5 (S5 was V1: worse before this round) | pass | `rf1-coder/main-vs-branch.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before both real-Chrome runs; integration.txt lists them as NOT-EXERCISED. The diff touches no launch or focus code. |

### r2-verifier — verifier round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-166-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 7a0beae (clean tree): 526 passed | pass | `r2-verifier/unit.txt` |
| issue proof (unit, fake Chrome through Run.main + Run.close): open + 2 snapshots of one document 2.0; new document 4.0; 127.0.0.1 and ABX_PACE=0 1.0; unreadable document counts; V1 test (clears and returns in one document) 4.0: 6 passed | pass | `r2-verifier/proof-unit.txt` |
| V1 fixed and guarded: deleting the fix line fails only the V1 test; forgetting on every look instead fails the once-per-document test (scratch copy of HEAD) | pass | `r2-verifier/mutations.txt` |
| issue proof (real Chrome on 9335, local pages, scratch ABX_HOME, r1-verifier/repro.py): S1 [::1] open + snapshot pacing.json mult 2.0; S2 127.0.0.1 and S3 ABX_PACE=0 no mult; S4 a second document 4.0; S5 (V1) a check that clears and returns in one document 4.0 | pass | `r2-verifier/repro-branch.txt` |
| main vs branch, same repro.py on real Chrome: main 4.0/4.0/4.0/4.0/4.0, branch 2.0/none/none/4.0/4.0 (better on S1-S3, equal on S4-S5) | pass | `r2-verifier/main-vs-branch.txt` |
| main vs branch, same t_abx.py (HEAD's) on main 8495ad2 code vs HEAD: no check PASS on main and not PASS on branch; the 3 #166 challenge checks FAIL -> PASS | pass | `r2-verifier/main-vs-branch.txt` |
| integration t_abx.py at HEAD 7a0beae: run 2 116 PASS, 0 FAIL, 3 not exercised (lock only). Run 1 (integration.txt) was 115/1/3: the one FAIL is #164 V1's late-field check, the #209 flake (its key list starts with the previous command's keyup ('u','e','latefield')); main's run failed the same check the same way and it passed on rerun | pass | `r2-verifier/integration-rerun.txt` |
| tests untouched after tests commit 3c1f1bc: 18 added, 0 removed (test_challenge_count.py only); no merge commits; origin/main 8495ad2 is the merge-base; no ruling needed | pass | `r2-verifier/tests-diff.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before every real-Chrome run; integration*.txt list them NOT-EXERCISED. The fix wave touches no launch or focus code. |

Findings:
- **R2-1** (should-fix) The forgetting line runs on looks that cannot see the counted challenge. An act calls check_challenge() with no frame tabs, so it is blind to a captcha in a nested cross-site frame that snapshot found. Such an act finds 'no challenge', drops challenge_doc, and the next snapshot of the same still-showing check counts it again. S6 on real Chrome ([::1]/frames.html?captcha=1: snapshot exit 3, click 'Top button' exit 0, snapshot exit 3): before the fix wave (4485a77) 2.0, branch 4.0, main 4.0. So in this path the fix wave brings the issue's double count back, and DESIGN's 'any other look at the same page while the check still shows does not count it again' is false here. Not blocking: main is no better (4.0 both), and the Done-when case (a top-level check, snapshot after the hand-off) holds. — r2-verifier/probe-frame-branch.txt (S6 mult 4.0) vs r2-verifier/probe-frame-before-fixwave.txt (2.0) and r2-verifier/probe-frame-main.txt (4.0); script r2-verifier/probe-frame.py; summary in r2-verifier/main-vs-branch.txt section 2

### rf2-coder — coder round 3

gate: `{"gate": "pass", "stage": "issue-166-coder-fix2", "round": 3, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 8273993: 527 passed (526 + the R2-1 test) | pass | `rf2-coder/unit.txt` |
| integration t_abx.py at HEAD 8273993, run 3: 116 PASS, 0 FAIL, 3 not exercised (screen lock only); the 4 challenge checks and the frames captcha check PASS in all three runs. Run 1 (integration.txt) failed only the #164 RV1 type check (key list starts with the previous command's keyup ('u','e','latefield2'), the #209 mechanism) and run 2 (integration-rerun.txt) only the #34 wait-popup check (open flake #149, same signature as 24 earlier failures in evidence/); each passes in the other two runs | pass | `rf2-coder/integration-run3.txt` |
| issue proof (unit, fake Chrome through Run.main + Run.close): open + 2 snapshots of one document 2.0; new document 4.0; 127.0.0.1 and ABX_PACE=0 1.0; unreadable document counts; V1 clears and returns 4.0; R2-1 a frame captcha counted by snapshot, an act that cannot see it, snapshot again 2.0: 7 passed. The R2-1 test is red at 42d8fb8 with round 1's code (4.0 != 2.0, red.txt); deleting the forgetting block fails only the V1 test, and round 1's unconditional pop fails only the R2-1 test (mutations.txt) | pass | `rf2-coder/proof-unit.txt` |
| issue proof (real Chrome on 9335, local pages, scratch ABX_HOME, r1-verifier/repro.py) at HEAD 8273993: S1 [::1] open + snapshot mult 2.0; S2 127.0.0.1 and S3 ABX_PACE=0 no mult; S4 a second document 4.0; S5 a check that clears and returns in one document 4.0 | pass | `rf2-coder/repro-branch.txt` |
| main vs branch: S6 frame probe (r2-verifier/probe-frame.py, real Chrome) main 4.0, round 1 branch 4.0, this branch 2.0; S1-S5 main 4.0 x5, branch 2.0/none/none/4.0/4.0; same t_abx.py (unchanged since 7a0beae) main 8495ad2 code vs run 3: nothing PASS on main and not PASS on the branch, 3 #166 checks FAIL -> PASS | pass | `rf2-coder/main-vs-branch.txt` |
| tests untouched after tests commit 3c1f1bc: 60 added, 0 removed (test_challenge_count.py only; this round adds 42); no merge commits; origin/main 8495ad2 is still the merge-base; no ruling needed | pass | `rf2-coder/tests-diff.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before the S6 probe and all three integration runs; integration*.txt list them NOT-EXERCISED. This round touches no launch or focus code. |

### r3-verifier — verifier round 3

gate: `{"gate": "pass", "stage": "issue-166-verify", "round": 3, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD d944f3b (clean tree): 527 passed | pass | `r3-verifier/unit.txt` |
| issue proof (unit, fake Chrome through Run.main + Run.close): open + 2 snapshots of one document 2.0; new document 4.0; 127.0.0.1 and ABX_PACE=0 1.0; unreadable document counts; V1 clears and returns 4.0; R2-1 frame captcha counted by snapshot, an act that cannot see it, snapshot again 2.0: 7 passed | pass | `r3-verifier/proof-unit.txt` |
| R2-1 fixed and pinned (scratch copies of HEAD's abx, never the worktree): M1 never-forget fails only the V1 test; M2 round 1's unconditional pop fails only the R2-1 test; M4 inverted comparison fails both; M0 unmutated archive baseline shows the 3 failures + 11 errors outside the challenge tests come from the abx-only archive | pass | `r3-verifier/mutations.txt` |
| R2-1 on real Chrome (r2-verifier/probe-frame.py, 9335, local stealth-check/www, scratch ABX_HOME): S6 snapshot exit 3, click exit 0, snapshot exit 3 -> branch mult 2.0; main 4.0; round 1 fix 98e159b 4.0 | pass | `r3-verifier/probe-frame-branch.txt` |
| issue Done-when on real Chrome (r1-verifier/repro.py) at HEAD d944f3b: S1 [::1] open + snapshot both exit 3, pacing.json mult 2.0; S2 127.0.0.1 and S3 ABX_PACE=0 no mult; S4 second document 4.0; S5 a check that clears and returns in one document 4.0 | pass | `r3-verifier/repro-branch.txt` |
| main vs branch, same scripts: S6 main 4.0 / branch 2.0; S1-S5 main 4.0 x5 / branch 2.0, none, none, 4.0, 4.0 (better on S1-S3 and S6, equal on S4-S5); same t_abx.py on main 8495ad2 code (fresh run here) vs branch rerun: nothing PASS on main and not PASS on branch, 3 #166 challenge checks FAIL -> PASS | pass | `r3-verifier/main-vs-branch.txt` |
| integration t_abx.py at HEAD d944f3b: rerun 116 PASS, 0 FAIL, 3 not exercised (lock only). Run 1 (integration.txt) 115/1/3: the one FAIL is the #164 V1 late-field type check with the #209 signature (key list starts with the previous command's keyup ('u','e','latefield')); that check runs (line 36) before any challenge check (line 100+), in a fresh ABX_HOME, so challenge_doc is unset there and the branch's check_challenge executes the same statements as main's; r2's main run failed it the same way; it passed on rerun | pass | `r3-verifier/integration-rerun.txt` |
| tests untouched after tests commit 3c1f1bc: 60 added, 0 removed (test_challenge_count.py only; the fix wave adds 42); no merge commits; origin/main 8495ad2 is still the merge-base; no ruling needed | pass | `r3-verifier/tests-diff.txt` |
| no new CDP method or tell in the fix wave: the forgetting read is the existing DOC_JS via Tab.read (isolated-world Runtime.evaluate, already used by check_status on every act); test_allowlist passes in the 527 | pass | `r3-verifier/unit.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before all 8 real-Chrome runs; integration*.txt list them NOT-EXERCISED. The fix wave touches no launch or focus code. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-166-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD f56745b (clean tree): 527 passed | pass | `r1-review/unit.txt` |
| tests untouched after tests commit 3c1f1bc: 0 removed or changed lines (60 added, test_challenge_count.py only); no merge commits; origin/main 8495ad2 (ls-remote) is the merge-base; test_allowlist.py untouched and no new CDP call in the abx/abx diff; no ruling needed | pass | `r1-review/tests-diff.txt` |
| issue proof (Done-when) read from raw files, not re-run here: unit 7/7 (open + 2 snapshots 2.0, new document 4.0, 127.0.0.1 and ABX_PACE=0 1.0) in r3-verifier/proof-unit.txt; real Chrome [::1] open + snapshot pacing.json mult=2.0 (S1), 127.0.0.1 and ABX_PACE=0 no mult (S2, S3) in r3-verifier/repro-branch.txt; t_abx.py #166 checks PASS at lines 101-103 of r3-verifier/integration-rerun.txt (116/0/3) | pass | `r1-review/../r3-verifier/repro-branch.txt` |
