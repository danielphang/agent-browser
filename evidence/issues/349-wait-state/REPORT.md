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

## Decisions made without you

- The fixture is a new page, `waitstate.html`, where the issue suggested `spinner.html`. Its Continue button is enabled 5 s after load (the issue: 4 s) and Fare details expands 4 s after its click (the issue: 2 s), so each wait starts before its change. The reasons are in `DECISIONS.md` under #349.
- The AX read pacing keeps the reads past the first one to about a tenth of a wait that lasts ten reads or more, the bound TELLS B14 already holds `wait --text`'s frame listing to. A shorter wait reads at its start and at its timeout.
- For V1, the last paced read before the timeout moves to the timeout. The verifier's `min(end, …)` also passed the two new unit cases, but it read the tree less than 9 × a read's time after the previous read and failed the existing stall-bound unit test (`rf1-coder/min-end-tried.txt`). The reasons and costs are in `DECISIONS.md` under "#349 rf1".

## Unproven or not exercised

- The focus and frontmost checks did not run: the screen was locked (`com.apple.loginwindow`), 23 NOT-EXERCISED lines (`r1-coder/screen-state.txt`; again in rf1, `rf1-coder/screen-state.txt`). The diff touches no launch or focus code.
- The popup-during-wait check (#34) failed in the full run and passed 3 of 3 repeats alone (`r1-coder/repeat-34/tally.txt`); by the flake rule it is a flake, reported on the flake tracker (#340).
- In an ad hoc read loop, an AX read sent on a cross-site frame's session while its iframe was being removed got no answer for 15 s (`r1-coder/prototype2/oopif-gone-reads.txt`). abx then reports `page not responding` (exit 3) for any frame read caught that way. It was not reproduced through an abx command; it is proposed as its own issue.
- The integration check was first run against a draft of the implementation, before the tests commit (`r1-coder/prototype/`, `r1-coder/prototype2/`). That run found one wrong expectation in the check (the clicked button is also `focused`) and the two frame-ref defects above, all fixed before the tests commit.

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
