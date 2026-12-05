# #163 Half an emoji in page text or title no longer crashes abx output

## What changed

A page that cuts a string between the two halves of an emoji (`s.slice(0, s.length - 1) + '…'`) leaves a lone
UTF-16 surrogate. CDP sends it as `\ud83d` and `json.loads` keeps it. `cli.main` printed its lines through stdout's
strict UTF-8 encoder, which raised `UnicodeEncodeError` after the command had run: a traceback instead of `ok`,
exit 1, and no `actions.jsonl` row (`r1-coder/mechanism.txt`, `r1-coder/red.txt`, `r1-coder/red-integration.txt`).

- `abx/abx/cli.py` `main`: the output is encoded with `backslashreplace` before the print (`r1-coder/fix.diff`).
  The half emoji prints as `\ud83d` and the rest of the line stays. Text without a lone surrogate prints unchanged
  (`r1-coder/roundtrip.txt`: 20000 random strings; a whole emoji, escaped or raw, is untouched).
- `skills/browser/SKILL.md` "Output and exit codes": one sentence on what `\ud83d` in output means.
- `DECISIONS.md`: the choice, and why the log row was not moved before the print (the issue proposed it).
- Tests, committed first (b70ed0f, added lines only): `abx/tests/test_output.py` drives `cli.main(["text"])`
  against a fake Chrome websocket; `stealth-check/t_abx.py` checks 104/105 on the new local page
  `stealth-check/www/cutemoji.html`.
- Review fix wave 1 (55ea6bf, one added test line): the unit test now asserts the whole line
  `Loved the noodles \ud83d…`, so a fix that printed `?` or dropped the half emoji would fail it
  (`rvf1-verifier/mutation.txt`).

## Proof

- Real Chrome, local page, both cases of the Done-when: on the branch every `open`, `snapshot`, `text` and `click`
  prints `ok`, exits 0 and logs one row, and the click lands once. The cut shows as
  `- StaticText "Loved the noodles \ud83d…"` and `… · Loved the noodles \ud83d…` (`r1-verifier/integration-2.txt`,
  105 PASS, 0 FAIL; `r1-coder/action-rows.txt`).
- Main vs branch, same `t_abx.py` run: main fails checks 104, 105 and the action-log check with `UnicodeEncodeError`.
  No check that passes on main fails on the branch (`r1-verifier/main-vs-branch.txt`).
- Beyond the four commands, eight more (`snapshot --find`, `text --max`, `wait`, `hover`, `scroll`, `press`,
  `screenshot`, `back`) on the cut page print `ok` and log one row each; main crashes 8 of 12
  (`r1-verifier/extra-paths-branch.txt`, `extra-paths-main.txt`).
- The new unit test fails on main with the issue's traceback and passes here (`r1-verifier/unit-red-on-main.txt`,
  `rvf1-verifier/new-test.txt`).

## Gatekeeper checks (after `git merge origin/main`, 8027dd3)

| check | result | evidence file |
|---|---|---|
| gate.py on every verdict.json: no blocking finding, no failed check; last verifier (rvf1) and last reviewer (r2) pass | pass | `gates.txt` |
| full unit suite on macOS after merging origin/main: 498 passed, exit 0 | pass | `rebased-tests.txt` |
| tests-untouched diff after the merge: branch commits since b70ed0f remove or change 0 test lines (1 added); the merge resolution touches no test file | pass | `tests-diff-after-merge.txt` |

The merge conflicted only in `DECISIONS.md`, a two-sided append. Both sections are kept, main's #114 sections first.

## Unproven or not exercised

- Focus checks (launch restore, no focus steal, restore after new-tab click): not exercised. The screen was locked in
  every integration run (`r1-coder/screen-state.txt`, `r1-verifier/screen-state-2.txt`). The diff touches no launch
  or focus code.
- Integration was not rerun after review fix wave 1 or after the merge of origin/main. The wave added one unit-test
  line. The merge brings main's #114 `pace.py` change, which this branch does not touch; the unit suite covers it.
- On main, the checks' click cannot reach the button, because the snapshot that gives its ref crashes first. The
  issue's "clicked, then traceback" case rests on the issue's own measurement (finding C2).
- The first branch integration runs hit the known #34 wait-popup timing flake (#149, also seen on main). The rerun at
  the same HEAD passed (C3, V2).

## Deferred

Nothing deferred to a follow-up issue. The loop cap was not reached and no should-fix is open. Open nits, left as is:
R2 (`t_abx.py:605` lacks two blank lines before `check_cut_emoji`), R3 (checks 104/105 count 4 rows in total, not
one per command; `r1-coder/action-rows.txt` shows one each), R4 (a redundant `startswith` assert at
`test_output.py:53`). R5 (stale tables) is fixed by this report. Already on main: the bad-profile print at
`cli.py:680` still uses the strict encoder, but its text comes from the user's config, not the page (V1).

## Decisions made without the user

- `backslashreplace` over `replace`, at the one print in `cli.main` (`DECISIONS.md`, #163 section).
- The issue's proposal to write the log row before the print was not taken (`DECISIONS.md`, #163 section).

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-163-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 44b6762: 495 passed (new test_output.py passes) | pass | `r1-coder/unit.txt` |
| integration t_abx.py at HEAD 44b6762: 105 PASS, 0 FAIL, 3 not exercised (screen lock only) | pass | `r1-coder/integration.txt` |
| issue proof: checks 104 (cut emoji in page text) and 105 (cut emoji in document.title): open, snapshot, text, click each exit 0 with line 1 ok, 4 action-log rows per page, the click landed once (probe); the cut prints as \ud83d | pass | `r1-coder/integration.txt` |
| issue proof, log rows: 8 cutemoji rows on the branch, all result ok; main logged 4 (the 4 crashed commands left none) | pass | `r1-coder/action-rows.txt` |
| main vs branch, same t_abx.py run: main (tests commit, main code) FAILs 104, 105 and the action-log check with UnicodeEncodeError; branch PASSes them; no check passes on main and fails on the branch | pass | `r1-coder/main-vs-branch.txt` |
| tests untouched after the tests commit b70ed0f (empty diff); the tests commit only adds lines | pass | `r1-coder/tests-diff.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists them as NOT-EXERCISED. The diff touches no launch or focus code. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-163-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 4144955: 495 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at HEAD 4144955: 105 PASS, 0 FAIL, 3 not exercised (screen lock only). The run before it (integration.txt) failed only the #34 wait-popup check, the known flake #149, which passed on main in this session (main-integration.txt line 99) | pass | `r1-verifier/integration-2.txt` |
| issue proof (Done-when): on cutemoji.html with the cut in the page text and in document.title, open, snapshot, text and click each exit 0 with line 1 ok, 4 action-log rows per page, the click lands once (probe), the cut prints as \ud83d; the new unit test passes on the branch and fails on main with UnicodeEncodeError at cli.py:692 | pass | `r1-verifier/integration-2.txt` |
| issue proof beyond the 4 commands: snapshot --find, text --max 19, wait, hover, scroll, press, screenshot and back on the cut page all exit 0, line 1 ok, one row each (12/12); main crashes 8 of the same 12 with UnicodeEncodeError and logs no row for them | pass | `r1-verifier/extra-paths-branch.txt` |
| main vs branch, same t_abx.py (origin/main 8027dd3 code + branch tests): main FAILs 104, 105 and the action-log check; the branch PASSes them; no check passes on main and fails on the branch at HEAD (integration-2.txt). Main side of the extra-path run: extra-paths-main.txt; unit red on main: unit-red-on-main.txt | pass | `r1-verifier/main-vs-branch.txt` |
| tests untouched after the tests commit b70ed0f (empty first-parent diff, no merge commits); the tests commit adds lines only (0 removed) | pass | `r1-verifier/tests-diff.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt, screen-state-2.txt and screen-state-main.txt show com.apple.loginwindow; integration-2.txt lists them as NOT-EXERCISED. The diff touches no launch or focus code. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-163-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 4a4d6d2: 495 passed | pass | `r1-review/unit.txt` |
| tests untouched after the tests commit b70ed0f (empty first-parent diff to HEAD 4a4d6d2, no merge commits); the tests commit adds lines only | pass | `r1-review/tests-diff.txt` |

Findings:
- **R1** (should-fix) No test asserts the output this PR documents. skills/browser/SKILL.md now tells agents that half an emoji prints as `\ud83d`, but the unit test only checks `out[1].startswith("Loved the noodles ")`, and t_abx.py checks 104/105 only check `"Loved the noodles" in s.out`. With the fix changed to errors="replace" (prints `?`, the option DECISIONS.md rejected) or errors="ignore" (drops it), the new unit test still passes. A later edit could silently break the documented contract. — mutation-replace.txt

### rvf1-coder — coder (review fix wave 1) round 1

gate: `{"gate": "pass", "stage": "issue-163-coder", "round": 1, "role": "coder (review fix wave 1)", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on e12417b + the R1 line (the tree committed as 55ea6bf): 495 passed | pass | `rvf1-coder/unit.txt` |
| issue proof (Done-when: the new unit test passes): test_output.py passes on e12417b + the R1 line (committed as 55ea6bf), now asserting the whole line 'Loved the noodles \ud83d…' | pass | `rvf1-coder/new-test.txt` |
| tests-untouched diff b70ed0f..HEAD (no merge commits): one added line in abx/tests/test_output.py, 0 removed or changed test lines, so no ruling is needed | pass | `rvf1-coder/tests-diff.txt` |

### rvf1-verifier — verifier (re-check after review fix wave 1) round 2

gate: `{"gate": "pass", "stage": "issue-163-verify", "round": 2, "role": "verifier (re-check after review fix wave 1)", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 803ca5e: 495 passed | pass | `rvf1-verifier/unit.txt` |
| issue proof (Done-when: the new unit test passes) at HEAD 803ca5e, test_output.py now asserting the whole line 'Loved the noodles \ud83d…' | pass | `rvf1-verifier/new-test.txt` |
| tests-untouched diff b70ed0f..HEAD (no merge commits on the branch): 1 added test line, 0 removed or changed, no ruling needed | pass | `rvf1-verifier/tests-diff.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | Not run: this wave changed no browser behaviour. wave-diff.txt shows the only non-evidence change since 4144955 (the tree r1-verifier ran integration on, r1-verifier/integration-2.txt: 105 PASS, 0 FAIL, exit 0) is one added assert in abx/tests/test_output.py, which t_abx.py does not run. |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "issue-163-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD c9adb15: 495 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests-untouched diff b70ed0f..HEAD (no merge commits): one added test line (55ea6bf), 0 removed or changed; tests commit adds lines only | pass | `r2-review/tests-diff.txt` |
| issue proof re-read from raw files: checks 104/105 PASS with open/snapshot/text/click exit 0, line 1 ok, 4 rows, 1 click, cut shown as \ud83d (r1-verifier/integration-2.txt:89-90); one row per command (r1-coder/action-rows.txt); main fails the same checks and the branch fails nothing main passes (r1-verifier/main-vs-branch.txt) | pass | `r2-review/../r1-verifier/integration-2.txt` |
