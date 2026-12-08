# #188: `abx upload` is checked by the gated integration run; t_upload.py is gone

## What changed

- `stealth-check/t_abx.py` has a new `check_upload()`. It holds t_upload.py's eight upload cases as 27 gating checks,
  built on t_abx's own runner, `check()`, `ref()`, `page_line()` and `wait_for()`. It runs at step 13b, after the
  probe-wide checks and before the focus checks, with its own agent and ABX_HOME.
- #161 is folded in: three gating iframe cases that until now lived only in evidence scripts. A same-origin iframe's
  file input gets the file. A cross-site iframe's input, and a same-site frame's inside it, are refused before any
  click. They run on two new pages, `www/upframes.html` and `www/upframe.html`.
- `stealth-check/t_upload.py` (262 lines) and its README line are deleted. TELLS C18 and the `test_upload.py`
  docstring now point at t_abx.py.
- `abx/tests/test_it_coverage.py`: every `abx` subcommand must be run by t_abx.py.
- abx itself is unchanged: no file under `abx/abx/` changed and no CDP method was added. The diff outside
  `evidence/` is 262 lines added and 265 removed.

## Proof

- Tests first: `test_it_coverage.py` failed on main's t_abx.py, with `upload` the only command missing
  (`r1-coder/red.txt`, tests commit `57aecf45`). It passes on the branch (`r1-coder/unit.txt`, 689 passed).
- The branch's t_abx.py run prints all 30 upload checks, and each is a PASS: `SUMMARY: 175 PASS, 0 FAIL, 5 not
  exercised`, exit 0 (`r1-coder/integration.txt`; main's last run was 145 PASS). Each upload check rests on events the
  page logged: file names, sizes and contents, trusted click -> input -> change, and no clicks or events on refusal.
- Done-when, the mutation: with COVER_JS's `fileOk` branch broken in a scratch tree (`r1-coder/mutation-cover-fileok.diff`),
  t_abx.py exits 1. The only FAILs are the two "Upload photo" overlay checks (`r1-coder/mutation-cover-fileok.txt`).
- `t_upload.py` is gone. Nothing outside `evidence/` and DECISIONS.md's history names it (`r1-coder/t_upload-gone.txt`).
- After the tests commit, `abx/tests` and t_abx.py change only by added lines: 188 added, 0 removed
  (`r1-coder/tests-untouched.txt`). The tests commit itself changes one docstring line in `test_upload.py`
  (`r1-coder/tests-commit.txt`).

## Decisions made without you

- `check_upload()` runs after the probe-wide checks. In the button flow, upload.html clicks its own hidden input. That
  click is untrusted, so "probe: no untrusted input" would fail on that page. Exempting it needs a ruling on an
  existing check line. So the upload pages stay outside the probe-wide checks, as they were in t_upload.py. Covering
  them is proposed as a follow-up (finding C1). Details are in DECISIONS.md, #188 entry.
- t_upload's "focus: frontmost app unchanged by upload" is dropped. t_abx's focus-steal check samples every command,
  the uploads included. The honeypot refusal now always runs; t_upload skipped it when the ref was missing.

## Unproven / not exercised

- The focus checks, the focus-steal check over the upload commands among them: the screen was locked
  (`r1-coder/screen-state.txt`, `com.apple.loginwindow`). The diff touches no launch or focus code.
- The main-vs-branch regression run is left to the verifier.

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
