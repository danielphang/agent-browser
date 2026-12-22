# Report: `abx wait --ref` on a control's state (#349)

## What changed

`abx wait --ref <ref> --state <state>` waits until the ref's accessibility node is in the state, as `snapshot` reads it. The states are `enabled`, `disabled`, `expanded`, `collapsed`, `checked` and `unchecked`. `abx wait --ref <ref> --value "<text>"` waits until the node's value contains the text, each run of whitespace one space, as `--text` matches. `--state` and `--value` join `wait`'s one-of group with `--text`, `--gone` and `--url`; `--ref` goes with them and nothing else (exit 2 otherwise). `enabled` means the node is not disabled. `collapsed` and `unchecked` need an AX `expanded` false or `checked` "false", so a plain button is neither and a mixed checkbox is neither checked nor unchecked.

The ref is checked as an act checks it, before the wait and on each poll after the read. A load during the wait therefore refuses it with `stale ref, run snapshot`, and no node of another document is read as the ref's. A node the page hides (no AX node, or an ignored one) is in no state. A node that has left its document is a stale ref, and so is a frame ref whose frame has gone: `Run.on_ref` now also maps an `Accessibility.getFullAXTree` error to a stale ref. On a timeout abx exits 1 and names the node's state, for example `timeout: e12 not enabled after 15 s; now: button "Continue" (disabled)`, or `now: hidden`.

The wait reads the AX tree at its start, then again only once 9 × the last read's time has passed (TELLS B14). A read that would be the last before the timeout comes at the timeout instead, so the wait sees a change that comes just before the timeout, and the timeout names the state the node is in then (fix wave rf1, for the verifier's finding V1). No CDP method was added: the wait sends `Accessibility.getFullAXTree`, isolated-world reads, and `DOM.resolveNode` with `Runtime.callFunctionOn` for a node missing from the tree.

The change sits in `abx/abx/cli.py` (parser, `cmd_wait`, `on_ref`, `main`) and `abx/abx/page.py` (`WAIT_STATES`, `in_state`, `has_value`, `node_line`, `Tab.ax_node`). Tests: `abx/tests/test_wait_state.py` (51 cases), a new fixture `stealth-check/www/waitstate.html`, and `t_abx.py` checks 299 to 302. Docs: `skills/browser/SKILL.md`, `README.md`, `DESIGN-abx.md`, `TELLS.md` (B14) and `DECISIONS.md`.

## Proof

- On waitstate.html, `wait --ref <From> --value SFO`, `wait --ref <Continue> --state enabled` and, after a click on Fare details, `wait --ref <Fare details> --state expanded` began 1.6 to 3.2 s before the page's logged change and exited 0 50 to 362 ms after it, 3 of 3 fresh loads (check 299, `r1-coder/integration.txt`). With the rf1 fix (0eb31ec2) they began 1.6 to 3.2 s before it and exited 0 69 to 357 ms after it (`rf1-coder/integration.txt`: 299 PASS, 0 FAIL).
- A timeout exits 1 naming the state: `now: button "Fare details" (expanded, focused)` for `--state collapsed`, `now: textbox "From" = "SFO"` for `--value LAX`; `wait --ref` alone exits 2 (check 300).
- After a reload, `wait --ref` and `click` on a ref from before it both print `error: stale ref, run snapshot` (check 301).
- The probe counts no click, key, mouse move or wheel during any `wait --ref` (check 302).
- The unit tests failed on the tests commit for the right reason, the parser's `one of the arguments --text --gone --url is required` (`r1-coder/red.txt`), and the full suite passes at 8e7da5a2 (1167 tests, `r1-coder/unit.txt`). The two rf1 cases (a 0.2 s read, a change 0.5 s before a 3 s timeout) failed before the fix (`rf1-coder/red.txt`), and the full suite passes with the fix (1169 tests, `rf1-coder/unit.txt`).
- A removed same-origin iframe and a removed cross-site iframe each end a wait on a ref inside them with `stale ref, run snapshot` (`r1-coder/prototype2/frame-gone.txt`).
- On a 16 000-element page whose Continue button is enabled about 3 s before an 8 s wait's timeout, `wait --ref --state enabled` exited 1 naming `(disabled)` before rf1, 3 of 3 loads (`r1-verifier/stale-now/output.txt`). With rf1 it exits 0, 3.8 to 4.0 s after the change, 3 of 3 loads (`rf1-coder/stale-now/output.txt`).
- On a 16 000-element page a 12 s `wait --ref` stalled the page for 1.6 to 2.1 s: two gaps of 0.76 to 0.93 s, the reads at its start and at its timeout, and in 2 of 3 trials a third gap of 0.26 to 0.36 s. `wait --text` there stalled it 0 to 305 ms (`rf1-coder/bench/summary.txt`; before rf1, 1.8 to 2.0 s, `r1-coder/bench/summary.txt`).

- The round 2 verifier reran the issue's proof at b124ca05 on its own script, 3 fresh loads: the three waits exited 0 53 to 359 ms after the page's logged change, timeouts named the state, a ref from before a reload was refused by `wait --ref` and `click`, and the probe counted no input during the waits (`r2-verifier/proof/branch/result.json`). Its integration run: 299 PASS, 0 FAIL, 23 not exercised (`r2-verifier/integration.txt`).
- V1's reproduction exits 0 at b124ca05 and exits 1 naming `(disabled)` at r1's head 5d82ec02, 3 of 3 loads each on the same Chrome and page (`r2-verifier/stale-now/output.txt`).
- Main does better on nothing: main exits 2 (usage) on every `wait --ref`, and `--text`, `--url`, `--gone` and the `--text` timeout give the same exits and lines on main and the branch, 3 loads each (`r2-verifier/regress/wait-modes-main-vs-branch.txt`).
- The reviewer read the whole diff at a2dba5b1 (no code change after b124ca05) and found five nits, nothing blocking or should-fix (`r1-review/verdict.json`).

## Gatekeeper checks

- Every verdict gates `pass` except r1-verifier (`pass-with-fixes`, V1, fixed in rf1); the last verifier (r2) and the reviewer (r1-review) both gate `pass` (`gates.txt`).
- Test changes: since the tests commit bc9226a3 the branch's own commits add 19 test lines and remove none (`r2-verifier/tests-diff.txt`; the commits after it add only evidence). No test line needs a ruling.
- `git merge origin/main` at 88d2e5c9: already up to date (origin/main 9d4d943a). The full unit suite then passed, 1169 tests (`rebased-tests.txt`).

## Decisions made without you

- The fixture is a new page, `waitstate.html`, where the issue suggested `spinner.html`. Its Continue button is enabled 5 s after load (the issue: 4 s) and Fare details expands 4 s after its click (the issue: 2 s), so each wait starts before its change. The reasons are in `DECISIONS.md` under #349.
- The AX read pacing keeps the reads past the first one to about a tenth of a wait that lasts ten reads or more, the bound TELLS B14 already holds `wait --text`'s frame listing to. A shorter wait reads at its start and at its timeout.
- For V1, the last paced read before the timeout moves to the timeout. The verifier's `min(end, …)` also passed the two new unit cases, but it read the tree less than 9 × a read's time after the previous read and failed the existing stall-bound unit test (`rf1-coder/min-end-tried.txt`). The reasons and costs are in `DECISIONS.md` under "#349 rf1".
- The open nits merge with this PR, before the loop cap, as the merge rule allows; they are filed as follow-up issues (Deferred).

## Deferred

- #448: on a page whose AX read takes 1/20 of the timeout or more (a 16 000-element page reads in about 0.9 s), `wait --ref` reads only at its start and at its timeout, so it ends only at the timeout (review nit R2, `r1-review/big_page_latency.txt`).
- #449: the other nits. R1, the timeout line names a contenteditable's AX role where snapshot prints `textbox`. R3, a dangling `Both` in DESIGN-abx.md. R4, a stale test docstring. V3, a mistyped frame prefix reads as `now: hidden`. V4, an empty `--value` matches at once. C1, the new tests add about 43 s to the unit suite.
- #447: a read on a cross-site iframe's session sent while the iframe is being removed got no answer for 15 s in an ad hoc loop, which abx would report as `page not responding` (`r1-coder/prototype2/oopif-gone-reads.txt`).
- R5 (the PR body was 41 lines) is fixed: the body was rewritten at the gatekeeper.

## Unproven or not exercised

- The focus and frontmost checks did not run in any round: the screen was locked (`com.apple.loginwindow`), 23 NOT-EXERCISED lines each run (`r1-coder/screen-state.txt`, `rf1-coder/screen-state.txt`, `r2-verifier/screen-state.txt`). The diff touches no launch or focus code.
- The popup-during-wait check (#34) failed in r1-coder's full run and passed 3 of 3 repeats alone (`r1-coder/repeat-34/tally.txt`); by the flake rule it is a flake, reported on the flake tracker (#340). It passed in the rf1 and r2 runs.
- The 15 s frame read (#447) was not reproduced through an abx command.
- The integration check was first run against a draft of the implementation, before the tests commit (`r1-coder/prototype/`, `r1-coder/prototype2/`). That run found one wrong expectation in the check (the clicked button is also `focused`) and two frame-ref defects, all fixed before the tests commit.

## Evidence tables

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD 8e7da5a2: 1167 passed | pass | `r1-coder/unit.txt` |
| red run on the tests commit bc9226a3 with origin/main's abx: 38 new tests fail on parsing (`one of the arguments --text --gone --url is required`); the 11 usage-error cases and the existing wait tests pass | pass | `r1-coder/red.txt` |
| tests untouched since the tests commit: `git diff bc9226a3 -- abx/tests stealth-check/t_abx.py` at 8e7da5a2 is empty | pass | `r1-coder/tests-diff.txt` |
| integration t_abx.py at f4a33311 (8e7da5a2 changes only docs and a docstring), lane A ports 9341/8781, screen locked: 298 PASS, 1 FAIL, 23 not exercised. The FAIL is the #34 popup-during-wait check: it passed 3 of 3 repeats alone (load 6.6 to 9.3), so by the flake rule it is a flake, commented on #340 | pass | `r1-coder/integration.txt` |
| flake repeats of the #34 check: 3 PASS of 3 | pass | `r1-coder/repeat-34/tally.txt` |
| issue proof, check 299: wait --ref --value SFO, --state enabled and (after click) --state expanded on waitstate.html each began 1.6 to 3.2 s before the page's logged change and exited 0 50 to 362 ms after it, 3 of 3 fresh loads | pass | `r1-coder/integration.txt` |
| issue proof, check 300: timeouts exit 1 naming the state (`now: button "Fare details" (expanded, focused)`, `now: textbox "From" = "SFO"`); `wait --ref` with neither --state nor --value exits 2 | pass | `r1-coder/integration.txt` |
| issue proof, check 301: after a reload, wait --ref and click on a ref from before it both print `error: stale ref, run snapshot` (exit 1) | pass | `r1-coder/integration.txt` |
| issue proof, check 302: the probe counts no click, key, mouse move or wheel during any wait --ref, 3 of 3 loads | pass | `r1-coder/integration.txt` |
| main vs branch: the same unit tests on origin/main's abx fail every new behaviour on parsing and pass the existing --text/--gone/--url tests, as the branch does; main does better on nothing | pass | `r1-coder/red.txt` |
| TELLS B14 stall: worker-tick gaps on a 16 000-element page during a 12 s wait: wait --ref 1.8 to 2.0 s in 2 or 3 gaps (one read at the start, one 9x its time later); wait --text 0 to 475 ms; docs state the bound past the first read | pass | `r1-coder/bench/summary.txt` |
| frame refs on real Chrome: a removed same-origin or cross-site iframe ends the wait with `stale ref, run snapshot` (ad hoc, frames.html) | pass | `r1-coder/prototype2/frame-gone.txt` |
| focus and frontmost checks of the integration run | not-exercised | screen locked (frontmost com.apple.loginwindow, screen-state.txt); 23 NOT-EXERCISED lines in integration.txt. The diff touches no launch or focus code. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run"], "blocking": 0, "should_fix": 1, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD 5d82ec02: 1167 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at 5d82ec02, lane CDP 9342 / web 8782, screen locked: 299 PASS, 0 FAIL, 23 not exercised, exit 0; checks 299-302 (#349) pass | pass | `r1-verifier/integration.txt` |
| tests untouched: git diff bc9226a3 HEAD and git log -p --first-parent --no-merges bc9226a3..HEAD over abx/tests and t_abx.py are empty; the tests commit only adds lines; no merge commits, so no test line needs a ruling | pass | `r1-verifier/tests-diff.txt` |
| issue proof, independent of t_abx.py (proof.py on waitstate.html, 3 fresh loads): the From --value, Continue --state enabled and Fare details --state expanded waits each start 1.6 to 2.9 s before the page's logged change and exit 0 21 to 353 ms after it; timeouts exit 1 naming the state; after a reload wait --ref and click both print `error: stale ref, run snapshot`; the probe counts no input during the waits and no page-visible CDP flag in 37 rows | pass | `r1-verifier/proof/branch/result.json` |
| edge cases on real Chrome (edges.html): native and ARIA checkbox/switch, mixed checkbox (neither checked nor unchecked), details/summary expanded and collapsed, aria-disabled and fieldset-disabled buttons enabled, select collapsed, plain button never collapsed, contenteditable --value, whitespace collapse, a re-rendered node refused as stale, a node hidden after the snapshot timing out with `now: hidden`; no input and no page-visible CDP flag in the probe rows | pass | `r1-verifier/edges/branch-summary.txt` |
| main vs branch, same reproduction: main (9d4d943a) exits 2 on every wait --ref (usage) where the branch proves the Done-when; the existing --text, --url, --gone and --text timeout waits give the same exits and lines on both, 3 loads each; main does better on nothing | pass | `r1-verifier/regress/wait-modes-main-vs-branch.txt` |
| no new CDP method: the diff adds no CDP call site (test_allowlist.py passes in unit.txt) | pass | `r1-verifier/cdp-methods.txt` |
| focus and frontmost checks of the integration run | not-exercised | screen locked (frontmost com.apple.loginwindow, screen-state.txt); 23 NOT-EXERCISED lines in integration.txt. The diff touches no launch or focus code. |

Findings:
- **V1** (should-fix) The AX read pacing can skip the deadline: on a 16 000-element page (one read about 0.9 s, next read 9x later) a Continue button enabled about 5 s into an 8 s `wait --ref --state enabled` is never read again, so the wait exits 1 about 3.3 s after the change and its message says `now: button "Continue" (disabled)` while a snapshot right after shows it enabled, 3 of 3 loads. The SKILL.md and DESIGN text promise the timeout names the state the element is in. The issue's fixture page is small, so checks 299-300 cannot see this; no unit test changes the state between paced reads before the timeout. — stale-now/output.txt (page stale-now/bigen.html, script stale-now/repro.py)

### rf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code-fix-wave", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red run: the two new unit cases (0.2 s reads, the node changes 0.5 s before a 3 s timeout) fail at 579abe9f + the tests: the enabled wait exits 1, the expanded wait's timeout names `(disabled)`; the other 49 pass | pass | `rf1-coder/red.txt` |
| full unit suite with the fix (cli.py as committed in 0eb31ec2): 1169 passed | pass | `rf1-coder/unit.txt` |
| tests untouched: since the tests commit bc9226a3, abx/tests and t_abx.py gain 19 lines and lose 0 (git log -p --first-parent --no-merges shows no removed line); no merge commits, so no test line needs a ruling | pass | `rf1-coder/tests-diff.txt` |
| integration t_abx.py at 0eb31ec2, lane ports 9341/8781, screen locked (load 8.98 at start): 299 PASS, 0 FAIL, 23 not exercised, exit 0. The issue's proof, checks 299 to 302: the three waits began 1.6 to 3.2 s before the page's logged change and exited 0 69 to 357 ms after it, 3 of 3 fresh loads; timeouts exit 1 naming the state; a ref from before a reload is refused by wait --ref and click; the probe counts no input during the waits | pass | `rf1-coder/integration.txt` |
| TELLS B14, no larger tell: worker-tick gaps on a 16 000-element page during a 12 s wait (r1-coder/bench/bench.py, 3 fresh loads): wait --ref 1.6 to 2.1 s in 2 or 3 gaps, the two read gaps 761 to 926 ms (r1: 1.8 to 2.0 s); wait --text 0 to 305 ms | pass | `rf1-coder/bench/summary.txt` |
| focus and frontmost checks of the integration run | not-exercised | screen locked (frontmost com.apple.loginwindow, screen-state.txt); NOT-EXERCISED lines in integration.txt. The diff touches no launch or focus code. |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD b124ca05: 1169 passed | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at b124ca05, lane CDP 9343 / web 8783, screen locked: 299 PASS, 0 FAIL, 23 not exercised, exit 0; the #349 checks (wait --ref within 0.5 s of the change 3 of 3 loads, timeouts naming the state, stale ref after reload, no input) pass | pass | `r2-verifier/integration.txt` |
| tests untouched: since the tests commit bc9226a3 the branch's own commits add 19 test lines and remove 0 (one commit, 4bc9db30); no merge commits, so no test line needs a ruling | pass | `r2-verifier/tests-diff.txt` |
| issue proof at HEAD, independent of t_abx.py (r1 proof.py, 3 fresh loads of waitstate.html): From --value, Continue --state enabled and Fare details --state expanded each start 0.7 to 2.9 s before the page's logged change and exit 0 53 to 359 ms after it; timeouts exit 1 naming the state (`now: button "Fare details" (expanded, focused)`, `now: textbox "From" = "SFO"`); after a reload wait --ref and click both print `error: stale ref, run snapshot`; probe input counts stay 0 during the waits and change only by the click; no page-visible CDP flag in 34 rows | pass | `r2-verifier/proof/branch/result.json` |
| V1 (the finding this fix wave addressed), same Chrome and page: r1-verifier's repro (16 000-element page, Continue enabled about 3 s before an 8 s timeout) exits 0 at HEAD in 3 of 3 loads, 4.07 to 4.09 s after the change; at r1's head 5d82ec02 it exits 1 naming `(disabled)` in 3 of 3 loads | pass | `r2-verifier/stale-now/output.txt` |
| main vs branch, same reproductions: main (9d4d943a) exits 2 (usage) on every wait --ref of proof.py where the branch proves the Done-when; the existing --text, --url, --gone and --text-timeout waits give the same exits and lines on both, 3 loads each; with main and branch alternating, the --text wait ends 32 to 55 ms (main) and 48 to 125 ms (branch) after the page's logged change, inside the 0.3 s poll interval, so the one 5.07 s branch wait in regress.py comes from when `open` returned, not from the wait; main does better on nothing | pass | `r2-verifier/regress/wait-modes-main-vs-branch.txt` |
| fix wave pacing on the unit tests' fake Chrome (0.1 s reads), r1 head vs HEAD: HEAD reads at the start and at the timeout when the timeout is under 20 reads, keeps the reads past the first to at most 0.09 of a wait of 10 reads or more, and sees a change 0.1 s before a 3 s timeout (r1: exit 1); the costs DECISIONS #349 rf1 records show up as stated (a 0.5 s wait reads twice, busy 0.25 of it; a change at 2.0 s of a 3 s wait is seen at 3.33 s, r1 at 2.72 s) | pass | `r2-verifier/pacing/pacing.txt` |
| TELLS B14 numbers the fix wave wrote, re-measured at the committed HEAD (r1-coder bench.py, 3 trials, load 5.6 to 7.1): wait --ref read gaps 0.73 to 0.96 s (docs: 0.76 to 0.93), third gap 0.27 to 0.34 s in 2 of 3 trials (docs: 0.26 to 0.36), 1.75 to 2.16 s in all (docs: 1.6 to 2.1). A --text trial with no AX read logged 1.95 s of gaps at this load, so the noise floor is as large as the spread; the docs' ranges hold within it | pass | `r2-verifier/bench/summary.txt` |
| no new CDP method: the fix wave changes two lines of cmd_wait's read scheduling and adds no call | pass | `r2-verifier/unit.txt` |
| focus and frontmost checks of the integration run | not-exercised | screen locked (frontmost com.apple.loginwindow, screen-state.txt); 23 NOT-EXERCISED lines in integration.txt. The diff touches no launch or focus code. |

### r1-review — correctness-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "correctness-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 5, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD a2dba5b1: 1169 passed (includes test_allowlist.py: no CDP method off the allowlist) | pass | `r1-review/unit.txt` |
| tests untouched: since the tests commit bc9226a3 the branch's own commits add 19 test lines and remove 0; no merge commits; no code change since b124ca05, the head the r2 verifier and rf1 integration ran | pass | `r1-review/tests-diff.txt` |
| issue proof read in the r2 verifier's integration run at the same code (b124ca05): checks 299-302 PASS (waits start 1.6 to 2.9 s before the logged change and end 37 to 365 ms after it, 3 of 3 loads; timeouts name the state; stale ref after reload for wait and click; no input counted) | pass | `r1-review/../r2-verifier/integration.txt` |
