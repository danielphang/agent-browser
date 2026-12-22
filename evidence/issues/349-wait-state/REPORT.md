# Report: `abx wait --ref` on a control's state (#349)

## What changed

`abx wait --ref <ref> --state <state>` waits until the ref's accessibility node is in the state, as `snapshot` reads it. The states are `enabled`, `disabled`, `expanded`, `collapsed`, `checked` and `unchecked`. `abx wait --ref <ref> --value "<text>"` waits until the node's value contains the text, each run of whitespace one space, as `--text` matches. `--state` and `--value` join `wait`'s one-of group with `--text`, `--gone` and `--url`; `--ref` goes with them and nothing else (exit 2 otherwise). `enabled` means the node is not disabled. `collapsed` and `unchecked` need an AX `expanded` false or `checked` "false", so a plain button is neither and a mixed checkbox is neither checked nor unchecked.

The ref is checked as an act checks it, before the wait and on each poll after the read. A load during the wait therefore refuses it with `stale ref, run snapshot`, and no node of another document is read as the ref's. A node the page hides (no AX node, or an ignored one) is in no state. A node that has left its document is a stale ref, and so is a frame ref whose frame has gone: `Run.on_ref` now also maps an `Accessibility.getFullAXTree` error to a stale ref. On a timeout abx exits 1 and names the node's state, for example `timeout: e12 not enabled after 15 s; now: button "Continue" (disabled)`, or `now: hidden`.

The wait reads the AX tree at its start, then again only once 9 × the last read's time has passed (TELLS B14). No CDP method was added: the wait sends `Accessibility.getFullAXTree`, isolated-world reads, and `DOM.resolveNode` with `Runtime.callFunctionOn` for a node missing from the tree.

The change sits in `abx/abx/cli.py` (parser, `cmd_wait`, `on_ref`, `main`) and `abx/abx/page.py` (`WAIT_STATES`, `in_state`, `has_value`, `node_line`, `Tab.ax_node`). Tests: `abx/tests/test_wait_state.py` (49 cases), a new fixture `stealth-check/www/waitstate.html`, and `t_abx.py` checks 299 to 302. Docs: `skills/browser/SKILL.md`, `README.md`, `DESIGN-abx.md`, `TELLS.md` (B14) and `DECISIONS.md`.

## Proof

- On waitstate.html, `wait --ref <From> --value SFO`, `wait --ref <Continue> --state enabled` and, after a click on Fare details, `wait --ref <Fare details> --state expanded` began 1.6 to 3.2 s before the page's logged change and exited 0 50 to 362 ms after it, 3 of 3 fresh loads (check 299, `r1-coder/integration.txt`).
- A timeout exits 1 naming the state: `now: button "Fare details" (expanded, focused)` for `--state collapsed`, `now: textbox "From" = "SFO"` for `--value LAX`; `wait --ref` alone exits 2 (check 300).
- After a reload, `wait --ref` and `click` on a ref from before it both print `error: stale ref, run snapshot` (check 301).
- The probe counts no click, key, mouse move or wheel during any `wait --ref` (check 302).
- The unit tests failed on the tests commit for the right reason, the parser's `one of the arguments --text --gone --url is required` (`r1-coder/red.txt`), and the full suite passes at the branch head (8e7da5a2: 1167 tests, `r1-coder/unit.txt`).
- A removed same-origin iframe and a removed cross-site iframe each end a wait on a ref inside them with `stale ref, run snapshot` (`r1-coder/prototype2/frame-gone.txt`).
- On a 16 000-element page a 12 s `wait --ref` stalled the page for 1.8 to 2.0 s, in 2 or 3 gaps of up to 0.9 s; `wait --text` there stalled it 0 to 475 ms (`r1-coder/bench/summary.txt`). That is one AX read at the start and one 9 × its time later.

## Decisions made without you

- The fixture is a new page, `waitstate.html`, where the issue suggested `spinner.html`. Its Continue button is enabled 5 s after load (the issue: 4 s) and Fare details expands 4 s after its click (the issue: 2 s), so each wait starts before its change. The reasons are in `DECISIONS.md` under #349.
- The AX read pacing keeps the reads past the first one to about a tenth of the wait, the bound TELLS B14 already holds `wait --text`'s frame listing to.

## Unproven or not exercised

- The focus and frontmost checks did not run: the screen was locked (`com.apple.loginwindow`), 23 NOT-EXERCISED lines (`r1-coder/screen-state.txt`). The diff touches no launch or focus code.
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
