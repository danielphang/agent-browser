# #362 Multi-step form journey: fill a three-step application and stop before Submit

The round 1 coder wrote this report at `f628fe9d` (merge base `319c655c`, which is `origin/main`). The fix-wave
coder (`rf1-coder`) updated it on top of `ebfa3e8c` for the Enter path that the round 1 verifier found. The review
fix-wave coder (`rvf1-coder`) updated it on top of `0f4efc45` for the hidden required fields that the round 1
reviewer found. The gatekeeper updated it at `db37ce0a` with the last verifier (`rvf1-verifier`), the last reviewer
(`r2-review`), the unit suite after `git merge origin/main`, and the deferred nits.

## What changed

The integration run now drives a three-step application form on a local page, and SKILL.md tells an agent how to
handle forms in steps.

- `stealth-check/www/wizard.html` asks for Full name, Email and Country in step 1. Choosing United States shows a
  State dropdown. 500 ms after the Email field loses focus, `taken@example.test` gets the inline error `This email
  is already registered`, and the field turns invalid. Step 2 has a "How did you hear about us?" radio group whose
  Other shows a `Tell us where` box, an `Email me updates` button with `role=switch`, and a required `I agree to the
  terms` box. Next refuses a step with an empty or invalid field (`Complete this step to continue`), and it waits
  for a pending email check first. Step 3 (`Step 3 of 3: Review`) lists every value above a Submit application
  button, which sends the form with GET to `stealth-check/www/wizard-done.html`. The State dropdown and the `Tell
  us where` box are disabled while their rows are hidden, so form validation skips them and the GET leaves them out.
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
- **Submit sends on every path.** Three more journeys end with a click on Submit application: Canada and A friend;
  United States, California and A friend; United States and California, then Canada, Other and A podcast. Before
  the fix, the first two sent no request, because the hidden State or `Tell us where` field was required and empty.
  The third sent `state=California`, which its review step did not list (`rvf1-coder/paths-before.txt`, first found
  in `r1-review/canada-branch.txt`). After the fix, each sends one GET for `wizard-done.html` with exactly the values
  its review step lists (`rvf1-coder/paths-after.txt`). Next still refuses United States with no State, and Other
  with an empty `Tell us where` (`rvf1-coder/next-refuses-after.txt`).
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
  exercised, exit 0 (`rf1-coder/integration.txt`). After the hidden-field fix, it gives 255 PASS, 0 FAIL, 11 not
  exercised, exit 0, with checks 254 to 257 at lines 194 to 197 (`rvf1-coder/integration.txt`).
- **Unit suite** at `f628fe9d`: 1011 passed (`r1-coder/unit.txt`); after the Enter fix: 1011 passed
  (`rf1-coder/unit.txt`); after the hidden-field fix: 1011 passed (`rvf1-coder/unit.txt`).
- **Tests untouched.** `git diff d3addc73 -- abx/tests stealth-check/t_abx.py` is empty, and the branch has no merge
  commits (`r1-coder/tests-untouched.txt`, after the Enter fix `rf1-coder/tests-untouched.txt`, and after the
  hidden-field fix `rvf1-coder/tests-untouched.txt`).
- **Last verifier** (`rvf1-verifier`, at `f298cadb`, the last commit that changes code). Four journeys end with a
  click on Submit application: Canada and A friend; United States, Texas, Other and A podcast; United States, New
  York and Other, then Search engine; United States and California, then Canada and A friend. Each sends one GET for
  `wizard-done.html` whose query equals the entered values, with no `state=` after the switch to Canada and no
  `other=` after the switch to Search engine (`rvf1-verifier/submit-paths.txt`). In that run the fourth journey's
  GET did not reach the server's log; run alone in a fresh Chrome, it did (`rvf1-verifier/submit-switched-fresh.txt`).
  The follow-up issue (#407, R2-2) holds this. The full integration run gives 255 PASS, 0 FAIL, 11 not exercised,
  exit 0, with checks 254 to 257 at lines 194 to 197; the unit suite gives 1011 passed
  (`rvf1-verifier/integration.txt`, `rvf1-verifier/unit.txt`).
- **Last reviewer** (`r2-review`, at `ef5fe44d`) read the whole diff and found nothing blocking and nothing to
  fix before merge; it left six nits. The REPORT.md tables now include the last verifier's round, which closes one
  of them (R2-6). Nothing outside `evidence/` changed after `d9e870c3` up to the reviewed head
  (`r2-review/tests-untouched.txt`); the gatekeeper then added only its `DECISIONS.md` entry and evidence.
- **Unit suite after `git merge origin/main`.** `origin/main` is still `319c655c`, so the merge was already up to
  date. The full suite on macOS gives 1011 passed (`rebased-tests.txt`).
- **Tests untouched at the gatekeeper.** The tests commit (`d3addc73`) adds 75 lines to `t_abx.py` and removes none.
  No branch commit after it touches `abx/tests` or `t_abx.py`, the branch has no merge commits, and `abx/` has no
  diff against `origin/main` (`tests-untouched.txt`). No test line needs a ruling.
- **Gates.** Every `verdict.json` in this folder gates `pass` or `pass-with-fixes`, with no failed check and no
  blocking finding (`gates.txt`).

## Unproven or not exercised

- The screen was locked for every run (`r1-coder/screen-state*.txt`, `rf1-coder/screen-state*.txt`,
  `rvf1-coder/screen-state*.txt`, `rvf1-verifier/screen-state*.txt`), so the 11 focus and frontmost checks of the
  integration run are not exercised. The diff changes no file under `abx/`, so no launch or focus code.
- No run on `main` repeats the verifier's reproduction: `main` has no `wizard.html` (`rvf1-verifier/verdict.json`).

## Deferred

Five reviewer nits go to follow-up issue #407, each with its claim, evidence path and suggested fix
(`DECISIONS.md`, "#362 gatekeeper: merged with five nits deferred to #407"):

- Check 257 accepts the email error in one snapshot layout only (R2-1).
- A second identical Submit in the same Chrome is missing from the request log (R2-2).
- `sent()` in `check_wizard` greps the request log's raw JSON (R2-3).
- The Forms in steps pattern states one page's error layout as a rule for every site (R2-4, from R3).
- Check 255 does not show that State depends on United States (R2-5, from R2).

## Decisions made without you

- `check_wizard` clicks Submit once, after the no-request check, so the check shows that the request log records a
  submit from this page (`DECISIONS.md`, "#362: the wizard check clicks Submit once").
- The fix-wave coder added no `t_abx.py` check for Enter on step 2. Whether Enter sends the form depends on the
  page's form and Chrome; abx only presses the key. `rf1-coder/repro-v1.txt` is the evidence for the new sentence.
- The gatekeeper merged with five reviewer nits open and filed them as #407, since nits do not hold a merge and
  three of them change test lines (`DECISIONS.md`, "#362 gatekeeper: merged with five nits deferred to #407").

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

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (11 lines)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 62fcbe4b: 1011 passed | pass | `r2-verifier/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at 62fcbe4b, screen locked: 254 PASS, 1 FAIL, 11 not exercised (all 11 lock-forced: lines 4, 214, 218, 269, 278-284), exit 1. The one FAIL (line 198) is the #34 wait-popup check (tracked in #149), a flake: check_wizard then check_wait_popup, the full run's order, passed 3 of 3 repeats on the same lane (flake-repeat-1.txt to -3.txt); commented on #340 (flake-comment-340.txt). The wizard checks pass (lines 194-197) and the probe-wide checks pass (lines 225-236) | pass | `r2-verifier/integration.txt` |
| #34 wait-popup flake repeats: 3 of 3 PASS (wait 4.7 s, 5.1 s, 5.4 s), load average before each 5.97, 4.34, 4.47 | pass | `r2-verifier/flake-repeat-3.txt` |
| tests-untouched: no merge commits; git log -p --first-parent --no-merges d3addc73..HEAD -- abx/tests stealth-check/t_abx.py is empty; the tests commit adds 75 lines and removes none; abx/ has no diff against origin/main 319c655c (still the merge base); the fix wave outside evidence/ changes only DECISIONS.md (+11) and skills/browser/SKILL.md (+3 -1). No test line to rule in DECISIONS.md | pass | `r2-verifier/tests-untouched.txt` |
| issue proof, journey, 2 of 2 fresh Chromes at 62fcbe4b: all 16 commands exit 0; review text lists exactly Full name: Ada Lovelace, Email: ada@example.test, Country: United States, State: California, Heard about us: Other (A podcast), Email me updates: Yes, Terms: Agreed; the /wizard* request log holds only /wizard.html?tag=vjourney | pass | `r2-verifier/journey-branch-1.txt` |
| issue proof, fields shown on a choice, same 2 runs: State absent before and listed after United States ([False, True]); Tell us where absent before and listed after Other ([False, True]) | pass | `r2-verifier/journey-branch-2.txt` |
| V1 re-check, the Forms in steps pattern followed as written (snapshot after each choice, press Tab then snapshot after type, click Next between steps, text on the review page): 23 commands exit 0, the review page lists the same 7 values, the /wizard* request log holds only /wizard.html?tag=v2recipe | pass | `r2-verifier/recipe-branch.txt` |
| issue proof, inline error and probe-wide gates: check 257 (line 197) and A1, B1, C1, B2, B5, C7/C11, C10, A4, A11, B3 (lines 225-236) pass in this run | pass | `r2-verifier/integration.txt` |
| main-vs-branch, same journey (r1-verifier/hunt.py:journey) on a git archive of origin/main 319c655c: wizard.html is a 404, 10 of 16 commands exit 1, State and Tell us where never listed, no review step; the branch does better | pass | `r2-verifier/journey-main.txt` |
| focus and frontmost checks of the integration run (11 lines) | not-exercised | screen locked for every run: frontmost app com.apple.loginwindow (screen-state.txt, screen-state-start.txt) |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run at this head"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 424cd197: 1011 passed | pass | `r1-review/unit.txt` |
| tests-untouched: git log -p --first-parent --no-merges d3addc73..HEAD -- abx/tests stealth-check/t_abx.py is empty; no merge commits; the tests commit d3addc73 adds 75 lines to t_abx.py and removes none; abx/ has no diff against origin/main | pass | `r1-review/tests-untouched.txt` |
| issue proof read from the last verifier's run at 62fcbe4b (HEAD 424cd197 adds only evidence): checks 254-257 PASS (lines 194-197); B5 and A11 read /wizard.html x3 and /wizard-done.html (lines 229, 235) | pass | `r1-review/../r2-verifier/integration.txt` |
| integration run at this head | not-exercised | reviewer round; HEAD 424cd197 changes only evidence/ since 62fcbe4b, where r2-verifier ran it (../r2-verifier/integration.txt) |

Findings:
- **R1** (should-fix) Submit application does nothing unless the journey chose United States and Other. The State select and the `Tell us where` box stay `required` while their rows are `hidden`, and hidden controls still take part in form validation, so on any other path the empty hidden field blocks the submit and Chrome cannot focus it to show why. The issue's fixture says Submit sends a GET to wizard-done.html so the request log records any submit; on these paths it records none, and a later check that drives Canada or `A friend` and expects a submit would fail for a fixture bug. The same rows also send a stale value: choose United States and California, then Canada, and the GET still carries state=California while the review step leaves State out. — canada-branch.txt: Canada, `A friend`, I agree, Next, Next reaches the review page; `abx click` on Submit application exits 0, the page text after it is still the review step, and the /wizard* request log holds only /wizard.html?tag=rcanada

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "07-review-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (11 lines)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite with the wizard.html fix: 1011 passed | pass | `rvf1-coder/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871), HEAD 0f4efc45 plus the wizard.html fix, screen locked: 255 PASS, 0 FAIL, 11 not exercised (all lock-forced: lines 4, 214, 218, 269, 278-284), exit 0; B5 (line 229) reads /wizard.html x3 and /wizard-done.html | pass | `rvf1-coder/integration.txt` |
| tests-untouched: `git diff d3addc73 -- abx/tests stealth-check/t_abx.py` is empty on the working tree with the fix; no branch commit after d3addc73 touches them; no merge commits; outside evidence/ this wave changes only stealth-check/www/wizard.html (9 lines added, 5 removed); abx/ has no diff against origin/main | pass | `rvf1-coder/tests-untouched.txt` |
| issue proof, checks 254-257 with the fix (integration.txt lines 194-197): the journey's review step lists exactly the given values in 2 of 2 runs, State and Tell us where appear only after their choice, no wizard-done.html request before Submit and one GET with the reviewed values after it, and the inline email error after press Tab | pass | `rvf1-coder/integration.txt` |
| issue fixture, Submit sends a GET on every path (R1): Canada + A friend; United States + California + A friend; United States + California switched to Canada + Other + A podcast. Each Submit click logs one GET for wizard-done.html carrying exactly the values its review step lists; the switched path's GET has no state. Before the fix (paths-before.txt) the first two logged no request and the third carried state=California | pass | `rvf1-coder/paths-after.txt` |
| Next still refuses a step with an empty revealed field after the filter's deletion: United States with no State stays on step 1, Other with an empty Tell us where stays on step 2, both with `Complete this step to continue`; no wizard-done.html request | pass | `rvf1-coder/next-refuses-after.txt` |
| focus and frontmost checks of the integration run (11 lines) | not-exercised | screen locked for every run: frontmost app com.apple.loginwindow (screen-state.txt, screen-state-before.txt, screen-state-after.txt) |

### rvf1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "07-review-fix-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["main-vs-branch regression run on the same reproduction", "focus and frontmost checks of the integration run (11 lines)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1 fixed: Submit application on four journeys at HEAD f298cadb sends one GET for wizard-done.html whose parsed query equals the entered values exactly (CHECK ok=True): canada (Canada, A friend; the reviewer's reproduction), us-other (United States + Texas, Other + A podcast), stale-other (United States + New York, Other + A podcast, then Search engine: no other= in the GET), switched (United States + California, then Canada, A friend: no state= in the GET; submit-switched-fresh.txt). In the four-journey run the switched GET URL equals the canada GET URL and the server logged nothing although the page read `Application sent`, so the switched journey was re-run alone in a fresh Chrome, where the server logged the GET | pass | `rvf1-verifier/submit-paths.txt` |
| R1 stale value, switched journey alone in a fresh Chrome: one GET with country=Canada and no state= | pass | `rvf1-verifier/submit-switched-fresh.txt` |
| full unit suite at f298cadb: 1011 passed | pass | `rvf1-verifier/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871), HEAD f298cadb: 255 PASS, 0 FAIL, 11 not exercised (all lock-forced, lines 4, 214, 218, 269, 278-284), exit 0 | pass | `rvf1-verifier/integration.txt` |
| issue proof, integration checks at lines 194-197: review step lists the given values in 2 of 2 runs, State and Tell us where appear only after their choice, no wizard-done.html request before Submit and one GET after it, inline email error after press Tab | pass | `rvf1-verifier/integration.txt` |
| tests-untouched: `git diff d3addc73 HEAD -- abx/tests stealth-check/t_abx.py` empty, no branch commit after d3addc73 touches them, no merge commits; the fix wave changes only stealth-check/www/wizard.html outside evidence/; abx/ has no diff against origin/main; the hidden-row filter is gone | pass | `rvf1-verifier/tests-untouched.txt` |
| main-vs-branch regression run on the same reproduction | not-exercised | main has no wizard.html, so the reproduction cannot run there; the branch changes no abx code (tests-untouched.txt: abx/ diff against origin/main is 0 lines), and the unit and integration runs above cover regressions |
| focus and frontmost checks of the integration run (11 lines) | not-exercised | screen locked: frontmost app com.apple.loginwindow (screen-state.txt, screen-state-paths.txt) |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run at this head"], "blocking": 0, "should_fix": 0, "nit": 6, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at ef5fe44d: 1011 passed | pass | `r2-review/unit.txt` |
| tests-untouched: git log -p --first-parent --no-merges d3addc73..HEAD -- abx/tests stealth-check/t_abx.py is 0 lines; no merge commits; the tests commit adds 75 lines to t_abx.py and removes none; abx/ has no diff against origin/main; origin/main 319c655c is the merge base; nothing outside evidence/ changed after the fix commit d9e870c3 | pass | `r2-review/tests-untouched.txt` |
| issue proof read from the last verifier's run at f298cadb (HEAD ef5fe44d adds only evidence, tests-untouched.txt): checks 254-257 PASS (lines 194-197); B5, A11 and B3 read the wizard loads (lines 229, 235, 236); 255 PASS, 0 FAIL, 11 not exercised, exit 0 (line 1346) | pass | `r2-review/../rvf1-verifier/integration.txt` |
| integration run at this head | not-exercised | reviewer round; HEAD ef5fe44d changes only evidence/ since d9e870c3, and rvf1-verifier ran it at f298cadb (../rvf1-verifier/integration.txt); screen locked (com.apple.loginwindow) at review time |
