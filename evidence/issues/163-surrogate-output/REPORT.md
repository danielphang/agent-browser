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

## Proof

- Real Chrome, local page, both cases of the Done-when: on the branch every `open`, `snapshot`, `text` and `click`
  prints `ok`, exits 0 and logs one row, and the click lands once; the cut shows as
  `- StaticText "Loved the noodles \ud83d…"` and `… · Loved the noodles \ud83d…` (`r1-coder/integration.txt`,
  `r1-coder/action-rows.txt`).
- Same run on main code: both checks fail with `UnicodeEncodeError`, and the action-log check fails (139 rows for 143
  commands). No check that passes on main fails on the branch (`r1-coder/main-vs-branch.txt`).

## Unproven or not exercised

- Focus checks: not exercised, screen locked in every run (`r1-coder/screen-state.txt`). The diff touches no launch
  or focus code.
- On main, the checks' click cannot reach the button because the snapshot that gives its ref crashes first; the
  issue's "clicked, then traceback" case is from the issue's own measurement (finding C2).
- The first branch run hit the known #34 wait-popup timing flake (#149, also seen on main); the run at HEAD passed
  (finding C3).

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
