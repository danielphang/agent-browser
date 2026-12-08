# #188: `abx upload` is checked by the gated integration run; t_upload.py is gone

Closes #188 and #161 (PR #268).

## What changed

- `stealth-check/t_abx.py` has a new `check_upload()`. It holds t_upload.py's eight upload cases as 27 gating checks,
  built on t_abx's own runner, `check()`, `ref()`, `page_line()` and `wait_for()`. It runs at step 13b, after the
  probe-wide checks and before the focus checks, with its own agent and ABX_HOME.
- #161 is folded in: three gating iframe cases on two new pages, `www/upframes.html` and `www/upframe.html`. A
  same-origin iframe's file input gets the file. A cross-site iframe's input, and a same-site frame's inside it, are
  refused before any click.
- `stealth-check/t_upload.py` (262 lines) and its README line are deleted. TELLS C18 and the `test_upload.py`
  docstring now point at t_abx.py.
- `abx/tests/test_it_coverage.py`: every `abx` subcommand must be run by t_abx.py.
- abx itself is unchanged. No file under `abx/abx/` changed and no CDP method was added. Outside `evidence/` the diff
  is 273 lines added and 265 removed.

## Proof

- Tests first. `test_it_coverage.py` fails on main's t_abx.py, with `upload` the only command missing, and passes on
  the branch (`r1-coder/red.txt`, `r1-verifier/coverage-test-main-vs-branch.txt`; tests commit `57aecf45`).
- The verifier's t_abx.py run on the branch prints all 30 upload checks, each PASS: `SUMMARY: 175 PASS, 0 FAIL, 5 not
  exercised`, exit 0 (`r1-verifier/integration-branch.txt`). Each upload check rests on events the page logged.
- Done-when, the mutation. With COVER_JS's `fileOk` branch broken in a scratch tree (`over = false`,
  `r1-verifier/mutation-cover-fileok.diff`), t_abx.py exits 1 and both "Upload photo" overlay checks FAIL
  (`r1-verifier/mutation-cover-fileok.txt`). The run's other two FAILs are flakes outside upload: #149 and the
  exact-flags pgrep flake (#271). The coder's run of the same mutation failed only the two overlay checks
  (`r1-coder/mutation-cover-fileok.txt`). A second mutation, STYLE_JS `fileOk` plus COVER_JS's label-own guard, fails
  its own four upload checks (`r1-verifier/mutation-style-fileok+cover-label-own.txt`).
- `t_upload.py` is gone. Nothing outside `evidence/` and DECISIONS.md's history names it (`r1-verifier/t_upload-gone.txt`).
- Main vs branch. Main at `340a2ec9` scores 144 PASS and 1 FAIL (the #149 flake). The branch scores 175 PASS and 0 FAIL.
  No check does better on main (`r1-verifier/main-vs-branch.txt`).
- Gatekeeper. `origin/main` was already an ancestor of the branch, so the merge was a no-op. The full unit suite passes
  on macOS: 689 passed (`r1-gatekeeper/rebased-tests.txt`). All three verdicts gate `pass` (`r1-gatekeeper/gates.txt`).

## Test changes

After the tests commit, `abx/tests` and t_abx.py change only by added lines, with 0 removed and no merge commits
(`r1-gatekeeper/tests-untouched.txt`). The tests commit's one changed docstring line in `test_upload.py` and the
deletion of `t_upload.py` are ruled in DECISIONS.md (#188 entry, r1-verifier ruling, accepted). Nothing is unruled.

## Unproven / not exercised

- The focus checks, including the focus-steal check over the upload commands. The screen was locked in every run
  (`r1-verifier/screen-state.txt`, `com.apple.loginwindow`). The diff touches no launch or focus code in `abx/abx/`.
- The extra 55 s per t_abx.py run comes from one run each. The upload section's 36 commands span 57.1 s
  (`r1-verifier/timing.txt`), so the run-to-run spread is not measured.

## Deferred (filed by the gatekeeper)

- #269: the upload pages are still outside the probe-wide checks (coder C1 and C2). The fix needs a ruling to exempt up2's own `input.click()`.
- #270: a `check_*` function that stops being called drops its checks with exit 0 (verifier V1).
- #271: `chrome_main_pid()` can pick a renderer helper, so "launch: exact Chrome flags" flakes (seen in one verifier run).
- #272: Follow-up to #188, `frame_refs` regex lacks REF's state group (reviewer RV2, not reproduced).
- RV1 (positional `ALL_CHECKS[n]` indices) is left as is. That is the file's convention. RV3 (stale REPORT.md) is fixed by this report.

## Decisions made without you

- `check_upload()` runs after the probe-wide checks, so the upload pages stay outside them, as in t_upload.py. The
  reason is that upload.html's button flow makes its own untrusted click. The details are in DECISIONS.md, #188 entry,
  and the follow-up is #269.
- t_upload's "focus: frontmost app unchanged by upload" is dropped. t_abx's focus-steal check samples every command,
  the uploads included.
- Gatekeeper: two proposed issues about the upload pages and the probe-wide checks were merged into one (#269).

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks, including the focus-steal check over the upload commands", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch (689 passed) | pass | `r1-coder/unit.txt` |
| integration run t_abx.py on the branch at f357c1a2 (175 PASS, 0 FAIL, 5 not exercised, exit 0) | pass | `r1-coder/integration.txt` |
| issue proof: the t_abx.py run prints the 30 upload checks, each PASS (27 moved from t_upload.py, 3 iframe cases from #161) | pass | `r1-coder/integration.txt` |
| issue proof: stealth-check/t_upload.py is gone and nothing outside evidence/ and DECISIONS.md names it | pass | `r1-coder/t_upload-gone.txt` |
| issue proof: COVER_JS fileOk branch broken in a scratch tree makes t_abx.py fail (exit 1, the two overlay upload checks FAIL, nothing else) | pass | `r1-coder/mutation-cover-fileok.txt` |
| tests-untouched: git diff 57aecf45 -- abx/tests stealth-check/t_abx.py has only added lines (188 added, 0 removed) | pass | `r1-coder/tests-untouched.txt` |
| focus checks, including the focus-steal check over the upload commands | not-exercised | screen locked: screen-state.txt and screen-state-mutation.txt show com.apple.loginwindow; integration.txt lists the 5 focus checks as NOT-EXERCISED |
| main-vs-branch regression run | not-exercised | left to the verifier. The coder ran the branch only; main's last full run is evidence/issues/187-frame-probe/r2-verifier/integration.txt (145 PASS, 0 FAIL). The branch run has the same 145 plus the 30 upload checks. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks, including the focus-steal check over the upload commands"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at e2abe17b (689 passed) | pass | `r1-verifier/unit.txt` |
| integration run t_abx.py on the branch at e2abe17b (175 PASS, 0 FAIL, 5 not exercised, exit 0) | pass | `r1-verifier/integration-branch.txt` |
| issue proof: the t_abx.py run prints the upload checks, each PASS (30 `upload:` lines: 27 moved from t_upload.py, 3 iframe cases from #161) | pass | `r1-verifier/integration-branch.txt` |
| issue proof: stealth-check/t_upload.py is gone; nothing outside evidence/ and DECISIONS.md history names it (dev-skills/.claude never did) | pass | `r1-verifier/t_upload-gone.txt` |
| issue proof: COVER_JS fileOk branch broken in a scratch tree (over = false) makes t_abx.py exit 1, failing the two 'Upload photo' overlay upload checks (the other two FAILs are the known #34 flake #149 and the exact-flags pgrep flake, both outside upload) | pass | `r1-verifier/mutation-cover-fileok.txt` |
| extra mutation: STYLE_JS fileOk ignored + COVER_JS label-own guard dropped make t_abx.py exit 1, failing the two 'Photo overlay' checks and the two #8 R1-2 label checks (the fifth FAIL is the known #164 V1 flake #209; neither mutation changes non-upload clicks, fileOk is false there) | pass | `r1-verifier/mutation-style-fileok+cover-label-own.txt` |
| tests-untouched: after tests commit 57aecf45, abx/tests and t_abx.py change only by added lines (188 +, 0 -), no merge commits; the tests commit's one changed docstring line and the t_upload.py deletion are ruled in DECISIONS.md (#188 entry, r1-verifier ruling) | pass | `r1-verifier/tests-untouched.txt` |
| tests first: the branch's test_it_coverage.py fails on main's t_abx.py (['upload'] missing) and passes on the branch | pass | `r1-verifier/coverage-test-main-vs-branch.txt` |
| main-vs-branch regression run: t_abx.py on origin/main 340a2ec9 (144 PASS, 1 FAIL = #34 flake #149, 5 NE) vs branch (175 PASS, 0 FAIL, 5 NE); no check does better on main; main's t_upload.py 28/28 vs the branch's 30 upload checks all PASS | pass | `r1-verifier/main-vs-branch.txt` |
| focus checks, including the focus-steal check over the upload commands | not-exercised | screen locked: screen-state.txt and every screen-state-*.txt show com.apple.loginwindow; integration-branch.txt lists the 5 focus checks as NOT-EXERCISED |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["focus checks, including focus-steal over the upload commands"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at 0eab909f (689 passed, exit 0) | pass | `r1-review/unit.txt` |
| tests-untouched: after tests commit 57aecf45, abx/tests and t_abx.py lose no line (0 removed; no merge commits; origin/main 340a2ec9 is an ancestor of HEAD) | pass | `r1-review/tests-untouched.txt` |
| integration run t_abx.py on the branch (verifier's run at e2abe17b, re-read here; later commits touch only evidence/ and DECISIONS.md): 175 PASS, 0 FAIL, 5 not exercised, exit 0 | pass | `r1-review/../r1-verifier/integration-branch.txt` |
| issue proof: COVER_JS fileOk broken (over = false) fails the two 'Upload photo' upload checks, exit 1 (verifier's run, re-read here; the other two FAILs are the known #149 and exact-flags flakes) | pass | `r1-review/../r1-verifier/mutation-cover-fileok.txt` |
| main-vs-branch regression run: no check does better on main (verifier's compare, re-read here) | pass | `r1-review/../r1-verifier/main-vs-branch.txt` |
| focus checks, including focus-steal over the upload commands | not-exercised | screen locked in every run: ../r1-verifier/screen-state.txt (com.apple.loginwindow); reviewer ran no integration |
