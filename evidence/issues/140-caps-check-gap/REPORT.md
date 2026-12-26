# #140 report: only the cap can make an open in the caps check wait

## What changed
- `stealth-check/t_abx.py`: before each of its three opens on `[::1]`, `check_caps` removes `::1` from the `next`
  entries in `pacing.json`. The open gap is then zero, so only the 2/30s cap can make an open wait. The act history
  the cap counts and both checks' conditions stay. One line (the three opens) becomes a 5-line loop. The check's
  header comment and the `10c` section line drop the claim that two gaps always end inside 30 s.
- Tests first, in their own commit (0c754754): `abx/tests/test_it_caps.py` runs `check_caps` with `abx open` paced
  by the real `pace.Pacer` on a fake clock, every gap fixed. At 5 s and 26 s gaps both caps checks must pass. An abx
  that paces nothing must fail both.
- `DECISIONS.md`: the #140 entry, and the verifier's ruling that accepts the changed `t_abx.py` lines after the tests
  commit (r1, `r1-verifier/tests-diff.txt`). abx, `README.md`, `skills/browser/SKILL.md`, `TELLS.md` and the CDP
  allowlist are unchanged.

## Why it failed
Before an act, `Pacer.before` waits for the later of two times: the end of the previous act's open gap (log-normal,
median 5 s) and the moment the cap frees a slot. The check assumed the gaps end first. In the loop-3 mutation run for
the key-location fix (#72), cap2 waited 26.2 s for its gap, cap3 then waited 2.0 s for its own gap with no cap
logged, and the first caps check failed (`mutation-run.txt` lines 66-67 on branch `issue/72-probe-key-location` at
330d30a8). The same race failed the check under a 2/20s window while it was being built (#12). The issue's
`ABX_PACE=0` suggestion would turn the cap off as well: `Pacer.before` returns before it reads caps
(`test_pace.py::test_caps_skipped_where_pacing_is`).

## Proof (Done-when: both caps checks pass whatever open gaps pacing draws)
| claim | evidence |
|---|---|
| On main's harness the 26 s case fails: the first caps check prints `log=[('cap1', 0, None), ('cap2', 26.0, None), ('cap3', 26.0, None)]` while the server-side check passes, as in the key-location mutation run (#72) | `r1-coder/red.txt` |
| On the branch all three cases pass: at 5 s and 26 s gaps cap2 waits 0 s and cap3 waits 28.0 s under cap `2/30s`; with no pacing both checks fail | `r1-coder/green.txt` |
| Live on a throwaway Chrome, with the 26 s gap from the key-location mutation run (#72) written to `pacing.json` after cap1, main's harness fails the first caps check (cap2 waited 25.858 s and cap3 6.377 s, neither under a cap) while the server-side check passes. The branch's harness passes both: cap2 waited 0 s, cap3 waited 27.657 s under cap `2/30s`, and the server saw `/cap3` 30.0 s after `/cap1` | `r1-verifier/repro-main.txt`, `r1-verifier/repro-branch.txt` |
| The full unit suite passes (915) | `r1-coder/unit.txt` |
| The full unit suite passes (915, exit 0) at 5cc343fb after `git merge origin/main` (origin/main 7d09915b; already up to date) | `rebased-tests.txt` |
| Live on lane A2: cap2 waited 0 s with no cap, cap3 waited 27.698 s with cap `2/30s`, and the server saw `/cap3` 30.03 s after `/cap1`. The run: 230 PASS, 0 FAIL, 11 not exercised (screen lock), exit 0 | `r1-coder/integration.txt` |
| Among 429 caps lines recorded on main, cap2's wait has median 5.03 s, p99 12.39 s and max 19.81 s. The one line where the cap did not set cap3's wait comes from the 2/20s run while the check was built (#12) | `r1-coder/recorded-caps.txt`, `r1-coder/recorded_caps.py` |

## Unproven or not exercised
- Focus and frontmost checks: the screen was locked in every integration run (`r1-coder/screen-state.txt`,
  `r1-verifier/screen-state.txt`), so `t_abx.py` reported its 11 focus checks as not exercised. The diff touches no
  launch or focus code.
- The review fix wave changed only `REPORT.md` and evidence files, so its coder and verifier did not rerun the
  integration test. The r1 verifier's run at 996cd136 covers the same code (`r1-verifier/integration.txt`).
- The integration run keeps its transcript, results, header log and focus samples. Its 9.8 MB probe log stays out of
  the commit, since neither caps check reads it.

## Gatekeeper
- Every verdict gates `pass` except the r1 review (`pass-with-fixes`, exit 10). Its one should-fix finding (R1-1, the
  report and PR body still calling the ruled test change pending) was fixed in the review fix wave, which its
  verifier confirmed, and the r2 review found nothing (`gates.txt`).
- The changed `t_abx.py` lines after the tests commit are ruled accepted in `DECISIONS.md` by the r1 verifier. No
  test line changed after the ruling (`rvf1-verifier/tests-since-ruling.txt`), and the branch has no merge commits.
- Spot checks: `rvf1-verifier/unit.txt` ends `915 passed`, exit 0. `r2-review/red-main.txt` shows main's harness
  failing the 26 s case with `log=[('cap1', 0, None), ('cap2', 26.0, None), ('cap3', 26.0, None)]`.
  `r1-verifier/repro-main.txt` ends `CAPS RESULTS ['FAIL', 'PASS']` and `repro-branch.txt` ends
  `CAPS RESULTS ['PASS', 'PASS']`.

## Deferred
None. The coder and the r1 reviewer each noted, as a nit, that the harness-loading fixture now exists in five
`abx/tests/test_it_*.py` files. Main already has four copies, and the new file follows them.

## Decisions made without you
- The fix drops `::1`'s open gap before each open instead of following either of the issue's suggestions
  (`DECISIONS.md`, the #140 entry).
- The r1 verifier accepted the changed `t_abx.py` lines after the tests commit (`DECISIONS.md`, the ruling).
- The integration run's 9.8 MB probe log stays out of the commit.

## Rounds

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-140-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run (11 lines)", "tests diff after the tests commit 0c754754 (git diff 0c754754 -- abx/tests stealth-check/t_abx.py): abx/tests untouched; stealth-check/t_abx.py: the line that runs the three opens becomes a 5-line loop that drops ::1's next slot before each open, and 3 comment lines change (check_caps header comment, 10c section line)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: 0c754754 adds abx/tests/test_it_caps.py alone. On main's harness the 26 s gap case fails for the reason the issue names: the first caps check prints FAIL with log=[('cap1', 0, None), ('cap2', 26.0, None), ('cap3', 26.0, None)] while the server-side check passes (first->third 54.0 s). The 5 s case and the no-pacing control behave on main as on the branch | pass | `r1-coder/red.txt` |
| main vs branch on the new tests: main's harness 1 failed, 2 passed (red.txt); the branch's harness 3 passed, with cap2 waiting 0 s and cap3 waiting 28.0 s under cap 2/30s at both 5 s and 26 s gaps, and the no-pacing control failing both caps checks | pass | `r1-coder/green.txt` |
| full unit suite (cd abx && uv run pytest -q) with the fix: 915 passed, exit 0 | pass | `r1-coder/unit.txt` |
| issue proof, live: integration t_abx.py at 9d44d9fa on lane A2 (CDP 9350, web 8871), screen locked, load 3.96 6.87 6.28: both caps checks PASS. cap2 waited 0 s with no cap, cap3 waited 27.698 s with cap 2/30s (stderr 'paced: waiting 27.7s (cap 2 per 30s on ::1)'), and the server saw /cap3 30.03 s after /cap1 | pass | `r1-coder/integration.txt` |
| integration t_abx.py at 9d44d9fa on lane A2: 230 PASS, 0 FAIL, 11 not exercised (all screen-lock), 788 INFO, exit 0. integration-run/ keeps the transcript, results, header log and focus samples; the 9.8 MB probe log is left out of the commit (the caps checks do not read it) | pass | `r1-coder/integration.txt` |
| focus and frontmost checks in the integration run (11 lines) | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow; t_abx.py reports these 11 checks NOT-EXERCISED. The diff touches no launch or focus code |
| tests diff after the tests commit 0c754754 (git diff 0c754754 -- abx/tests stealth-check/t_abx.py): abx/tests untouched; stealth-check/t_abx.py: the line that runs the three opens becomes a 5-line loop that drops ::1's next slot before each open, and 3 comment lines change (check_caps header comment, 10c section line) | not-exercised | tests-diff.txt shows the changed lines; they await the r1 verifier's ruling (the coder may not rule). Reason: DECISIONS.md #140 entry |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-140-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run (11 lines)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the branch (cd abx && uv run pytest -q) at 996cd136: 915 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| tests-untouched diff (git diff 0c754754 HEAD -- abx/tests stealth-check/t_abx.py): abx/tests untouched; t_abx.py removes 4 and adds 9 lines in check_caps and two comments; no merge commits; ruled accepted in DECISIONS.md by this verifier | pass | `r1-verifier/tests-diff.txt` |
| issue proof, deterministic: the new tests on main's harness (origin/main 7d09915b) fail the 26 s gap case (first caps check FAIL, log cap2 26.0/None, cap3 26.0/None, server check PASS); on the branch all 3 pass (cap3 waits 28.0 s under 2/30s at 5 s and 26 s gaps; the no-pacing control fails both checks) | pass | `r1-verifier/red-main.txt` |
| issue proof on the branch's harness: tests/test_it_caps.py 3 passed | pass | `r1-verifier/green-branch.txt` |
| main-vs-branch regression run of the same live reproduction (real abx, throwaway Chrome on 9352, [::1] server on 8883, harness check_caps, pacing.json next['::1'] set to 26 s after cap1 ended, the gap cap1 drew in the #72 mutation run): main FAIL+PASS (cap2 waited 25.858 s no cap, cap3 6.377 s no cap), branch PASS+PASS (cap2 0 s, cap3 27.657 s cap 2/30s, server first->third 30.0 s); screen locked, load 4.27 / see loadavg-repro-*.txt | pass | `r1-verifier/repro-branch.txt` |
| main side of the live reproduction (expected to fail the first caps check; it does, as in the issue) | pass | `r1-verifier/repro-main.txt` |
| integration t_abx.py at 996cd136 on lane A2 (CDP 9350, web 8871): 230 PASS, 0 FAIL, 11 not exercised (all screen lock), 788 INFO, exit 0; both caps checks PASS (cap3 waited 27.699 s with cap 2/30s; server first->third 30.0 s) | pass | `r1-verifier/integration.txt` |
| focus and frontmost checks in the integration run (11 lines) | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow (load in loadavg.txt); t_abx.py reports these 11 checks NOT-EXERCISED. The diff touches no launch or focus code |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-140-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD aeeeaf9b (cd abx && uv run pytest -q): 915 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched diff (git diff 0c754754 HEAD -- abx/tests stealth-check/t_abx.py; no merge commits): abx/tests untouched after the tests commit, which only adds test_it_caps.py; the changed t_abx.py lines (check_caps loop, header comment, 10c banner) are ruled accepted in DECISIONS.md by the r1 verifier | pass | `r1-review/tests-diff.txt` |

Findings:
- **R1-1** (should-fix) REPORT.md and the PR body still say the changed t_abx.py lines 'await the verifier's ruling', and REPORT.md's Rounds section stops at r1-coder. At aeeeaf9b DECISIONS.md holds the r1 verifier's ruling (accepted) and r1-verifier/ holds the live main-vs-branch repro and mutation runs, which the report does not cite. If it merges as is, the report a cold reader opens lists a ruled test change as open and omits the strongest proof. — REPORT.md:35 '- The changed `t_abx.py` lines after the tests commit (`r1-coder/tests-diff.txt`) await the r1 verifier's ruling.'; PR body line 28 '- The changed `t_abx.py` lines after the tests commit await the verifier's ruling in `DECISIONS.md`.'; DECISIONS.md '## Ruling: the #140 fix's changed lines in stealth-check/t_abx.py ... Ruling: accepted.'

### rvf1-coder — coder (review fix wave 1) round 1

gate: `{"gate": "pass", "stage": "issue-140-review-fix", "round": 1, "role": "coder (review fix wave 1)", "failed_checks": [], "not_exercised": ["integration t_abx.py on lane A2"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 8ea7e123 (cd abx && uv run pytest -q): 915 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| tests-untouched diff (git diff 0c754754 HEAD -- abx/tests stealth-check/t_abx.py; no merge commits): abx/tests untouched after the tests commit; the t_abx.py lines are the ones the r1 verifier ruled accepted in DECISIONS.md; this wave changes no test line | pass | `rvf1-coder/tests-diff.txt` |
| integration t_abx.py on lane A2 | not-exercised | This wave changes only REPORT.md, this folder and the PR body. abx, stealth-check, skills, README.md and TELLS.md are unchanged since fix commit 9d44d9fa (no-code-change.txt), and the r1 verifier ran the integration at 996cd136, which holds the same code (r1-verifier/integration.txt: 230 PASS, 0 FAIL, exit 0) |

### rvf1-verifier — verifier (review fix wave 1) round 1

gate: `{"gate": "pass", "stage": "issue-140-review-fix-verify", "round": 1, "role": "verifier (review fix wave 1)", "failed_checks": [], "not_exercised": ["integration t_abx.py on lane A2"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1-1, REPORT.md: the Rounds section equals report.py's output (r1-coder, r1-verifier, r1-review, rvf1-coder); the Unproven section no longer lists the t_abx.py lines as awaiting a ruling; What changed cites the r1 verifier's ruling; the Proof table has a row for the live main-vs-branch repro whose numbers match the raw files (main: cap2 25.858 s and cap3 6.377 s with no cap, CAPS RESULTS FAIL, PASS; branch: cap3 27.657 s under 2/30s, server first->third 30.0 s, CAPS RESULTS PASS, PASS). The only 'await' left sits in the generated r1-coder table, which quotes that round's own verdict written before the ruling | pass | `rvf1-verifier/report-check.txt` |
| R1-1, PR #392 body at head 4dab50da: Verification states the verifier ruled the changed t_abx.py lines accepted in DECISIONS.md and cites repro-main.txt and repro-branch.txt; no line calls the ruling pending; 34 lines, ready (not draft) | pass | `rvf1-verifier/pr-body.txt` |
| regression: full unit suite at 4dab50da (cd abx && uv run pytest -q): 915 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| tests-untouched diff: git diff 0c754754 HEAD -- abx/tests stealth-check/t_abx.py is identical to the diff at 996cd136 that the r1 verifier ruled accepted; no merge commits; the fix wave changed only evidence files | pass | `rvf1-verifier/tests-since-ruling.txt` |
| integration t_abx.py on lane A2 | not-exercised | No browser behaviour changed: abx, stealth-check, skills, README.md and TELLS.md are unchanged since fix commit 9d44d9fa (scope-and-tests-diff.txt), and fix wave 1 touched only REPORT.md and rvf1-coder/. The r1 verifier's integration run at 996cd136 covers the same code (r1-verifier/integration.txt) |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "issue-140-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD 191692a1 (cd abx && uv run pytest -q): 915 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests-untouched diff (git diff 0c754754 HEAD -- abx/tests stealth-check/t_abx.py; no merge commits since the tests commit, which only adds abx/tests/test_it_caps.py): abx/tests untouched; the t_abx.py lines are the ones the r1 verifier ruled accepted in DECISIONS.md, unchanged since | pass | `r2-review/tests-diff.txt` |
| issue proof, reproduced independently: the branch's test_it_caps.py against origin/main 7d09915b's t_abx.py fails the 26 s case (first caps check FAIL, log cap2 26.0/None, cap3 26.0/None; server check PASS); on the branch the same tests pass inside the 915 | pass | `r2-review/red-main.txt` |
| test-behaviour lens on test_it_caps.py, three one-edit mutations of the branch harness: loosening the cap to 3/30s fails both gap cases; setting next['::1']=0 instead of popping it (same behaviour, other internals) passes all 3; removing only the pop fails the 26 s case | pass | `r2-review/mutations.txt` |
