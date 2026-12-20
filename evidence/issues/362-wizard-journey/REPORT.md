# #362 Multi-step form journey: fill a three-step application and stop before Submit

The round 1 coder wrote this report at `f628fe9d` (merge base `319c655c`, which is `origin/main`). The fix-wave
coder (`rf1-coder`) updated it on top of `ebfa3e8c` for the Enter path that the round 1 verifier found.

## What changed

The integration run now drives a three-step application form on a local page, and SKILL.md tells an agent how to
handle forms in steps.

- `stealth-check/www/wizard.html` asks for Full name, Email and Country in step 1. Choosing United States shows a
  State dropdown. 500 ms after the Email field loses focus, `taken@example.test` gets the inline error `This email
  is already registered`, and the field turns invalid. Step 2 has a "How did you hear about us?" radio group whose
  Other shows a `Tell us where` box, an `Email me updates` button with `role=switch`, and a required `I agree to the
  terms` box. Next refuses a step with an empty or invalid field (`Complete this step to continue`), and it waits
  for a pending email check first. Step 3 (`Step 3 of 3: Review`) lists every value above a Submit application
  button, which sends the form with GET to `stealth-check/www/wizard-done.html`.
- `stealth-check/t_abx.py` gets `check_wizard` with four checks (254 to 257), after the calendar checks and before
  the probe-wide checks, so those cover the wizard pages too.
- `skills/browser/SKILL.md` gets a **Forms in steps** page pattern: snapshot after each choice, since a choice can
  add fields; after typing into a field the site checks when you leave it, `press Tab` and snapshot to find the
  message on the line under the field; click Next to go to the next step, never `press Enter`; read the review
  page with `text` and ask the user before Submit.
- `DECISIONS.md` records why `check_wizard` clicks Submit once, after its no-request check.
- No file under `abx/` changes (`r1-coder/abx-vs-main.txt`).

## Proof

- **Red.** The tests commit (`d3addc73`) adds 75 lines to `t_abx.py` and removes none. Run alone at that commit,
  with no fixture in the tree, all four checks fail on the server's 404 page (`r1-coder/red.txt`).
- **The journey.** In 2 of 2 fresh loads, `type` Full name and Email, `select` Country United States and State
  California, click Next, click Other, `type` A podcast into `Tell us where`, click the switch and the box, and
  click Next: all 16 commands exit 0, and the review step lists exactly `Full name: Ada Lovelace`, `Email:
  ada@example.test`, `Country: United States`, `State: California`, `Heard about us: Other (A podcast)`, `Email me
  updates: Yes` and `Terms: Agreed` (`r1-coder/integration.txt` line 196).
- **Fields that appear on a choice.** In those runs the snapshot lists the State dropdown only after `select` chose
  United States, and the `Tell us where` box only after the click on Other (line 197).
- **No submit.** After those runs the server's request log holds no request for `wizard-done.html`. A click on
  Submit application then sends one GET for it, carrying the reviewed values (line 198).
- **Enter on step 2 skips the review step.** With step 2 complete, `press Enter` in `Tell us where` sends the form
  to `wizard-done.html`, and the page shows `Application sent` (`r1-verifier/paths.txt`, reproduced at `ebfa3e8c`
  in `rf1-coder/repro-v1.txt`). The Forms in steps pattern now says to click Next and never press Enter. The
  journey above, which clicks Next, sends no request for `wizard-done.html`.
- **The inline error.** After `type` of `taken@example.test` into Email, the snapshot shows no error and no
  `invalid` mark. After `press Tab`, it shows `- textbox "Email" = "taken@example.test" (required, invalid)` and, on
  the next line, `- StaticText "This email is already registered"` (line 199).
- **Each check fails when its behaviour breaks.** Four mutants of the page each fail exactly one check: State shown
  before any country fails 255; a request for `wizard-done.html` sent on reaching the review step fails 256; the
  email error written under Next, away from Email, fails 257; a review that leaves out State fails 254
  (`r1-coder/mutation.txt`).
- **Next waits for the email check.** In the first draft of the page, a click on Next right after typing
  `taken@example.test` reached step 2 in 2 of 2 fresh loads (`r1-coder/next-race-before.txt`). At `f9652b1f`, Next
  refuses it and the error is listed, in 2 of 2 loads with and 2 of 2 without a `press Tab` first
  (`r1-coder/next-race.txt`).
- **Full integration run** at `f628fe9d`, lane A2, screen locked: 255 PASS, 0 FAIL, 11 not exercised, exit 0. The
  probe-wide checks pass, and B5, A11 and B3 read all 4 wizard loads (`wiz0`, `wiz1`, `wiztaken` and
  `wizard-done.html`) (lines 227 to 238). After the Enter fix, the same run gives 255 PASS, 0 FAIL, 11 not
  exercised, exit 0 (`rf1-coder/integration.txt`).
- **Unit suite** at `f628fe9d`: 1011 passed (`r1-coder/unit.txt`); after the Enter fix: 1011 passed
  (`rf1-coder/unit.txt`).
- **Tests untouched.** `git diff d3addc73 -- abx/tests stealth-check/t_abx.py` is empty, and the branch has no merge
  commits (`r1-coder/tests-untouched.txt`, and after the Enter fix `rf1-coder/tests-untouched.txt`).

## Unproven or not exercised

- The screen was locked for every run (`r1-coder/screen-state*.txt`, `rf1-coder/screen-state*.txt`), so the 11
  focus and frontmost checks of the integration run are not exercised.

## Decisions made without you

- `check_wizard` clicks Submit once, after the no-request check, so the check shows that the request log records a
  submit from this page (`DECISIONS.md`, "#362: the wizard check clicks Submit once").
- The fix-wave coder added no `t_abx.py` check for Enter on step 2. Whether Enter sends the form depends on the
  page's form and Chrome; abx only presses the key. `rf1-coder/repro-v1.txt` is the evidence for the new sentence.

## Checks by round

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (11 lines)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at f628fe9d: 1011 passed; abx/ has no diff against origin/main (319c655c) | pass | `r1-coder/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at f628fe9d, screen locked: 255 PASS, 0 FAIL, 11 not exercised, exit 0 | pass | `r1-coder/integration.txt` |
| issue proof, journey (check 254, integration.txt line 196): in 2 of 2 fresh loads all 16 commands exit 0 and the review step lists exactly Full name: Ada Lovelace, Email: ada@example.test, Country: United States, State: California, Heard about us: Other (A podcast), Email me updates: Yes, Terms: Agreed | pass | `r1-coder/integration.txt` |
| issue proof, fields shown on a choice (check 255, line 197): in those runs the State combobox is missing from the snapshot before `select` chose United States and listed after it; the `Tell us where` textbox is missing before the click on Other and listed after it | pass | `r1-coder/integration.txt` |
| issue proof, no submit (check 256, line 198): after those runs the server's header log holds no request for wizard-done.html; a click on Submit application then logs one GET, /wizard-done.html?fullname=Ada+Lovelace&email=ada%40example.test&country=United+States&state=California&heard=Other&other=A+podcast&updates=Yes&agree=on | pass | `r1-coder/integration.txt` |
| issue proof, inline error (check 257, line 199): after `type` taken@example.test the Email line is (required, focused) with no error text; after `press Tab` it is (required, invalid) and the next line is `- StaticText "This email is already registered"` | pass | `r1-coder/integration.txt` |
| issue proof, probe-wide gates: A1, B1, C1, B2, B5, C7/C11, C2, C10, A4, A11 and B3 pass, with the 4 wizard loads (wiz0, wiz1, wiztaken, wizard-done.html) among the pages B5, A11 and B3 read (lines 227-238) | pass | `r1-coder/integration.txt` |
| red: at the tests commit d3addc73 with no fixture in the tree, the four wizard checks fail on the server's 404 page | pass | `r1-coder/red.txt` |
| each check fails when its behaviour breaks, at f628fe9d: State shown before any country fails only 255; a request for wizard-done.html on reaching review fails only 256; the email error written under Next fails only 257; a review without State fails only 254; the page is restored after | pass | `r1-coder/mutation.txt` |
| Next waits for the pending email check: at f9652b1f a click on Next right after typing taken@example.test stays on step 1 with the error listed, 2 of 2 loads with and 2 of 2 without a press Tab first (before the fix it reached step 2 in 2 of 2: next-race-before.txt) | pass | `r1-coder/next-race.txt` |
| tests-untouched: `git diff d3addc73 -- abx/tests stealth-check/t_abx.py` is empty at f628fe9d; the tests commit adds 75 lines and removes none; no merge commits | pass | `r1-coder/tests-untouched.txt` |
| focus and frontmost checks of the integration run (11 lines) | not-exercised | screen locked for every run: frontmost app com.apple.loginwindow (screen-state.txt, screen-state-start.txt) |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 474a2ad3: 1011 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at 474a2ad3, screen locked: 255 PASS, 0 FAIL, 11 not exercised (all 11 lock-forced), exit 0; checks 254-257 pass (lines 194-197); B5, A11 and B3 read the wizard loads (B5 rows /wizard.html x3 and /wizard-done.html); headers.jsonl in it/ holds one wizard-done.html request, the check's own Submit click | pass | `r1-verifier/integration.txt` |
| tests-untouched: the tests commit d3addc73 adds 75 lines to t_abx.py and removes none; no branch commit after it touches abx/tests or t_abx.py; no merge commits; abx/ has no diff against origin/main 319c655c | pass | `r1-verifier/tests-untouched.txt` |
| issue proof, journey, 2 of 2 fresh Chromes (one run_check.py invocation each): all 16 commands exit 0; the review text lists exactly Full name: Ada Lovelace, Email: ada@example.test, Country: United States, State: California, Heard about us: Other (A podcast), Email me updates: Yes, Terms: Agreed; the server log for /wizard* holds only /wizard.html?tag=vjourney, no wizard-done.html | pass | `r1-verifier/journey-branch-1.txt` |
| issue proof, inline error and probe-wide gates: integration checks 257 and A1/B1/C1/B2/B5/C7-C11/C2/C10/A4/A11/B3 pass in this verifier's own run (integration.txt lines 197, 225-236) | pass | `r1-verifier/integration.txt` |
| issue proof, fields shown on a choice, same 2 runs: State combobox absent before and listed after select United States ([False, True]); Tell us where textbox absent before and listed after the click on Other ([False, True]) | pass | `r1-verifier/journey-branch-2.txt` |
| main-vs-branch, same journey reproduction on a git archive of origin/main 319c655c: wizard.html is a 404 there, 10 of 16 commands exit 1, no review step; the branch does better | pass | `r1-verifier/journey-main.txt` |
| focus and frontmost checks of the integration run | not-exercised | screen locked: frontmost app com.apple.loginwindow (screen-state.txt) |

Findings:
- **V1** (should-fix) Enter in a field on step 2, once that step is complete, sends the whole application to wizard-done.html and skips the review step: Submit application is the form's only submit button, so it is the default button for implicit submission while its section is hidden. An agent that presses Enter to advance a step (SKILL.md tells it to press Enter after typing into search fields) commits the application with no review. The new Forms in steps recipe says to click Next and stop at the review page, but it does not warn that Enter can send the form from an earlier step, and no check covers it. — paths.txt (PATH2: after `press Enter` in Tell us where the page is `Application sent` and the log gains /wizard-done.html?...&updates=No&agree=on; PATH1: Enter on step 1 stays on step 1)

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (11 lines)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the final edits (HEAD ebfa3e8c + this wave's SKILL.md, DECISIONS.md and REPORT.md edits): 1011 passed | pass | `rf1-coder/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871), screen locked: 255 PASS, 0 FAIL, 11 not exercised (all lock-forced: lines 4, 214, 218, 269, 278-284), exit 0; wizard checks pass at lines 194-197 and the probe-wide checks B5, A11 and B3 at lines 229-236. The run started after the first wording of the new SKILL.md sentence; t_abx.py and stealth-check/www/ do not read SKILL.md and are unchanged | pass | `rf1-coder/integration.txt` |
| tests-untouched: `git diff d3addc73 -- abx/tests stealth-check/t_abx.py` is empty on the final working tree; no merge commits; outside evidence/ this wave changes only skills/browser/SKILL.md (3 lines added, 1 removed) and DECISIONS.md (11 lines added) | pass | `rf1-coder/tests-untouched.txt` |
| issue proof, the path the new sentence prescribes: the journey clicks Next between steps, reaches the review step and sends no request for wizard-done.html before the Submit click (check 256, integration.txt line 196) | pass | `rf1-coder/integration.txt` |
| focus and frontmost checks of the integration run (11 lines) | not-exercised | screen locked for every run: frontmost app com.apple.loginwindow (screen-state.txt, screen-state-repro.txt) |
