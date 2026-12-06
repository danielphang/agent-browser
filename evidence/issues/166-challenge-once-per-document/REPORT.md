# #166 A challenge counts once per showing

**What changed.** A challenge doubles the pacing multiplier (every gap on every site, capped at 4x, for 24 h). abx
used to double it every time it saw a challenge, so the `abx snapshot` that SKILL.md prescribes after the user's
hand-off counted a still-showing check a second time. One block page plus that one look put every site at 4x. Now
`Run.check_challenge` (`abx/abx/cli.py`) keeps the counted document's `performance.timeOrigin` in the agent state
(`challenge_doc`, read with the existing `DOC_JS` in the isolated world) and counts only:

- a new document (a reload, the next page),
- a check that cleared and came back in the same document (a single-page app): a look that finds no challenge
  forgets `challenge_doc` (fix round 1, verifier finding V1),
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

**Unproven / not exercised.** The focus checks (screen locked, `r1-coder/screen-state.txt`, `rf1-coder/screen-state.txt`); the diff touches no launch
or focus code. Check 114 (#164 combobox) failed once on main's code from the 300 ms key-window flake of open issue #209;
it passed on the branch.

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
