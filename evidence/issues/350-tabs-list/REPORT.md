# #350 `abx tabs`: the agent's own tab chain, the current tab marked

State after the r1 coder: PR opened, verifier and reviewer rounds still to run. Later roles update this file.

## What changed

`abx tabs` is a new observe command (`abx/abx/cli.py`, +20 lines). It makes one `Target.getTargets` call and follows
`openerId` from the current tab up to the topmost tab still open. It prints one `- <url> · <title>` line per tab,
root first, each tab indented under the tab that opened it, and the current tab ends in `(current)`. A tab that a
tab on that chain opened without abx switching to it is listed under its opener, but the tabs it opened are not. A
tab with no opener (one the user opened, another agent's window) is never listed. The command is not paced and
sends nothing to any page: besides the target list, Chrome gets only the session attach that every command makes.
No CDP method is added.

`skills/browser/SKILL.md` gets an `abx tabs` entry with an example and a pointer from `back`. `README.md` and
`DESIGN-abx.md` describe the command, and DESIGN's non-goal line now says switching tabs stays out (it would need
`Target.activateTarget` or `Page.bringToFront`, both on the never list). `DECISIONS.md` records the decision.

## Proof

- Unit: five tests in `abx/tests/test_tabs.py`, in the tests commit 6bf2a45f, fail on main with
  `invalid choice: 'tabs'` (`r1-coder/red.txt`) and pass at 108be077 with the rest of the suite, 846 in all
  (`r1-coder/unit.txt`). Seven mutations of `cmd_tabs` each fail them (`r1-coder/mutation.txt`).
- Integration, lane A, screen locked: in `stealth-check/t_abx.py` checks 222-224, after target=_blank clicks from
  `tabs.html` to `tabs2.html` to `tabs3.html`, `abx tabs` prints three lines with `tabs3.html` marked current and,
  after one `back`, two lines with `tabs2.html` marked current. A tab opened through Chrome's `/json/new` is open
  during both listings and appears in neither. The probe on `tabs3.html` counts no input during `abx tabs`
  (`r1-coder/integration.txt`, and the validation run in `r1-coder/proto/`).
- Main vs branch: per check, main passes nothing the branch does not, apart from check 63 in the final run. That
  check is a tracked flake (#149): 0 of 3 repeats fail, and it passed in the validation run
  (`r1-coder/main-vs-branch.txt`, `r1-coder/flakes.txt`).

## Unproven or not exercised

- Check 225 (the frontmost app stays the same during `abx tabs`) and the other focus checks: the screen was locked.
  Check 225's detail shows the frontmost app unchanged and never the test Chrome.
- Siblings are proven only with fake targets; their order follows `Target.getTargets`, not observed against the tab
  strip in a real browser (finding C350-2).

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks: check 225 (frontmost app unchanged during `abx tabs`), launch frontmost restore, focus steal, five new-tab focus restores, and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the code: tests commit 6bf2a45f on main's abx code: the 5 new tests in test_tabs.py fail with `invalid choice: 'tabs'` (main has no such command); 841 others pass | pass | `r1-coder/red.txt` |
| full unit suite at HEAD 108be077: 846 passed (includes test_allowlist.py unchanged, test_it_coverage.py now covering `tabs`, test_skill_act_list.py) | pass | `r1-coder/unit.txt` |
| issue proof, unit (Done-when 4): with fake page targets, `abx tabs` prints ok and the chain root first with the current tab marked at three depths (three deep, after back closed the third, the window alone); a tab a chain tab opened is listed under it, while a tab only a sibling opened, a tab with no opener and another agent's window and its child are not; with the site held and ABX_MAX_WAIT=0 it still answers, pacing.json is unchanged, and Chrome gets only Target.getTargets and the session attach. Seven mutations of cmd_tabs (no chain filter, no siblings, whole subtree, no marker, current first, paced, a page read) each fail the tests; the unmutated copy passes 9 of 9 | pass | `r1-coder/mutation.txt` |
| issue proof, integration (Done-when 1, 2, 3): t_abx.py checks 222-224 at HEAD 108be077: after target=_blank clicks tabs.html -> tabs2.html -> tabs3.html, `abx tabs` prints the three lines root first with tabs3.html (current); after one `back` it prints two with tabs2.html (current); a /json/new tab is open during both listings and in neither; the probe on tabs3.html counts [inputs, mousemoves, wheels, keys] [0, 0, 0, 0] before and after `abx tabs`. Same result in the validation run | pass | `r1-coder/integration.txt` |
| integration t_abx.py at HEAD 108be077, lane A: 222 PASS, 1 FAIL, 9 not exercised. The one FAIL is check 63 (#34 popup during wait, tracked in #149), load { 14.92 8.03 6.14 } at start: 0 of 3 repeats fail with its own commands, passed in the validation run (223 PASS, 0 FAIL), and the diff touches no wait or adoption code; a flake by the workflow's rule, commented on #340 | pass | `r1-coder/flakes.txt` |
| main-vs-branch regression run: per check name, main's last recorded run (8d914cf2, abx/abx and stealth-check equal to main dd3b3f3b) vs this branch's runs. Validation run: main passes nothing the branch does not. Final run: only check 63 (the flake above); the other differences are the 4 new #350 checks and 2 more new-tab focus-restore lines (not exercised, from check_tabs's clicks) | pass | `r1-coder/main-vs-branch.txt` |
| tests-untouched: `git diff 6bf2a45f -- abx/tests stealth-check/t_abx.py` is empty at HEAD 108be077; the tests commit removes or changes 0 lines; no merge commits | pass | `r1-coder/tests-untouched.txt` |
| allowlist: no CDP method added (cmd_tabs sends only Target.getTargets, already in ALLOW); abx/tests/test_allowlist.py has no diff against main and passes in the full suite | pass | `r1-coder/code-and-docs-diff.txt` |
| issue proof, docs (Done-when 5): SKILL.md has an `abx tabs` entry with an example and a pointer from `back`; README.md's observe row and DESIGN-abx.md's Commands list describe it; DESIGN-abx.md's non-goal line says switching tabs stays out; DECISIONS.md records the decision | pass | `r1-coder/code-and-docs-diff.txt` |
| focus checks: check 225 (frontmost app unchanged during `abx tabs`), launch frontmost restore, focus steal, five new-tab focus restores, and the #233 prerender check | not-exercised | screen locked: screen-state.txt and proto/screen-state.txt show com.apple.loginwindow; integration.txt lists 9 NOT-EXERCISED. Check 225's detail still shows the frontmost pid unchanged (633, loginwindow) and never the test Chrome during both `abx tabs` |
