# #164 `abx type` refuses what takes no text

**What changed.** `abx type` used to click the ref and type with no check, so it pressed buttons, sent keys to
`<body>` for a disabled field and changed nothing in a read-only one, printing `ok` each time. Now:

- Before anything is clicked, a native control that takes no text is refused: `error: cannot type into e13 (button)`,
  `(disabled input)`, `(read-only input)`, `(checkbox)`, `(link)`, `(select)`. The test is `:read-write`, which
  real Chrome 158 holds for every text, number and date/time input, textarea and contenteditable
  (`r1-coder/spike-read-write.txt`). An enabled `<button role=combobox>`, the usual trigger of a custom select, is
  not refused: it is clicked and its type-ahead gets the keys, as on main (fix wave rvf1, review RV1).
- After the click, before any key (`--clear` included), focus in the ref's document is read, up to 10 times 50 ms
  apart, because an icon may focus its field a moment after the click (fix wave rf1, verifier finding V1). If it is
  still on `<body>` (not contenteditable), on such a control, or on a custom control a key activates (`role=button`,
  `checkbox`, `link`, `menuitem*`, `radio`, `switch`, `tab`), nothing is typed:
  `error: nothing typed (focus is on body)`.
- The snapshot prints `(readonly)`, and `abx/tests/CONTRACT.md` lists it among the states (rvf1, review RV3).

No new CDP method (`Runtime.callFunctionOn` in the isolated world, already allowlisted); TELLS.md unchanged.

**Proof.** `r1-coder/proof.txt` has the five commands verbatim on main (all `ok`) and on the branch (each refused
with its reason). The page saw no click on the three refused controls and no key in any case
(`rf1-coder/integration.txt`, checks 106-111). Icons that focus their field 30 or 150 ms after the click, with or
without `tabindex`, now type in full 3/3. Before rf1 they were refused, and main typed part of the text into `<body>`
and printed `ok`. An icon that focuses nothing is still refused (`rf1-coder/main-vs-branch.txt`). t_abx checks
112-113 pin this. Main vs branch on the same `t_abx.py`: no check passes on main and fails on the branch
(`r1-coder/main-vs-branch.txt`, `rf1-coder/integration.txt`: 0 FAIL). rvf1: t_abx check 114 (a
`<button role=combobox>` is clicked once and its type-ahead gets the keys) failed at the test commit f799839 with
`cannot type into e47 (button)` and passes with the fix, 114 PASS / 0 FAIL (`rvf1-coder/integration-red.txt`,
`rvf1-coder/integration.txt`). On a hunt page, both combobox trigger kinds (focus kept on the button, or moved to its
list) now pick the same option as main, and a disabled one is refused before the click (`rvf1-coder/hunt-main.txt`,
`rvf1-coder/hunt-branch.txt`).

**Decisions made without you** (DECISIONS.md, "#164"): the after-click check refuses a list (body, native non-text
controls, key-activated ARIA roles) instead of the issue's "anything not editable", so combobox/listbox widgets
(an enabled `<button role=combobox>` included, rvf1), closed-shadow fields and editor iframes still get the keys as
on main. A native `<button>` or `<a href>` search icon is refused before the click, as the issue's Done-when requires
for a plain button: on main its click focused the field and `cats` was typed there; the branch exits 1 with
`(button)` / `(link)` and clicks nothing (`rvf1-coder/hunt-main.txt`, `rvf1-coder/hunt-branch.txt`). SKILL.md tells
the agent to `click` it, `snapshot`, then type into the textbox ref (review RV2). ARIA-role controls are not refused
before the click (a search icon may focus a field), so one is clicked before being refused. The after-click read
waits about 0.5 s for focus to reach an editable element. A refusal after the click therefore arrives about 0.6 s
later than in r1 (`rf1-coder/timings.txt`).

**Unproven / not-exercised.** Focus checks (screen locked). A plain focusable `div tabindex=0` with no listed role
still gets the keys, as on main (C3). Focus that arrives more than about 0.5 s after the click is still refused. A
click that navigates gives `error: stale ref, run snapshot` with no key sent, although the click happened (verifier
nit V2, `r1-verifier/hunt-branch.txt`). An earlier version of this report said a raw `CDPError`, which was wrong.
A native `<select>` is refused with `(select)` where main's type-ahead picked an option (V3); `abx select` is the
command for it.

**Final gate (gatekeeper, HEAD 9a34095, code b01adf6).** Every verdict gates `pass` or `pass-with-fixes`; the
last verifier (rvf1, round 4) and last reviewer (r2) both gate `pass` with no blocking or should-fix finding and no
failed check (`gatekeeper/gates.txt`). Their raw files say what the verdicts claim (`gatekeeper/spot-check.txt`). The
only removed or changed test line since the tests commit 078441f is `abx/tests/CONTRACT.md:43` (adds `readonly`),
ruled accepted in DECISIONS.md by the rvf1 verifier (`gatekeeper/tests-diff.txt`). origin/main 8d4086f is merged,
and the full unit suite passes on macOS after the merge: 520 passed (`gatekeeper/rebased-tests.txt`). The last
integration run on this code is 114 PASS, 0 FAIL, 3 not exercised (`rvf1-verifier/integration-run2.txt`). Its first
run failed only check 63, the #34 wait-popup check, which is known flake #149 on main
(`rvf1-verifier/known-flake-34.txt`).

**Deferred and filed** (none of these blocks the merge; the verify loop did not reach its cap).
- #205: `abx type` prints ok when the page moves focus off the field partway through the text. Main does the
  same, 3 of 3 runs on both (`r2-verifier/edges-main.txt`, `r2-verifier/edges-branch.txt`).
- #206: `abx select` refuses a custom combobox while SKILL.md points agents at it. Already on main
  (`r1-review/button-combobox.txt`).
- #207: a Fail raised after a click skips new-tab adoption, so `nothing typed` after a role=link click that opened a
  tab stays on the old tab (review nit RV2-2, not reproduced).
- Nits left open, not filed: RV2-1 (SKILL.md gives no next step for a read-only input that triggers a search or
  picker overlay), RV2-3 and RV4 (unit tests count FOCUS_JS reads and pin the fake's reason strings), R2-1 (the
  focus loop sleeps once more after its last read). See `r2-review/verdict.json` and `r2-verifier/verdict.json`.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-164-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 7b33f02: 516 passed (new test_type.py and test_snapshot.py::test_read_only_field_is_marked included) | pass | `r1-coder/unit.txt` |
| integration t_abx.py at HEAD 7b33f02: 111 PASS, 0 FAIL, 3 not exercised (screen lock only); existing type checks 8-13, 43, 57, 65 and frames type 85 pass | pass | `r1-coder/integration.txt` |
| issue proof (integration, checks 106-111): type on the button, disabled field and read-only field exits 1 with `cannot type into eN (button, disabled input or read-only input)`, no click, no key, rofield stays `fixed`; snapshot prints `(readonly)`; span role=button is clicked once then `nothing typed (focus is on body)`; focusable div role=button is clicked once then `nothing typed (focus is on button)`; no key in either. Main prints ok for all five | pass | `r1-coder/proof.txt` |
| issue proof (unit, fake CDP): red on main's code at tests commit 078441f (17 failed: DID NOT RAISE, no (readonly)), green at HEAD; refused cases send zero Input.dispatchKeyEvent and no mousePressed (or exactly one press for the after-click refusals), --clear included | pass | `r1-coder/red.txt` |
| main vs branch, same t_abx.py at 078441f: no check passes on main and fails on the branch; 10 go FAIL -> PASS (6 new #164 checks, plus 18/19/20/39 that main breaks when its typed space reaches <body>) | pass | `r1-coder/main-vs-branch.txt` |
| tests untouched after the tests commit 078441f (empty diff at HEAD); the tests commit only adds lines vs origin/main (9+101+31+8, 0 removed) | pass | `r1-coder/tests-diff.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before every run; integration.txt lists them as NOT-EXERCISED. The diff touches no launch or focus code. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-164-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD b8b8557 (code 7b33f02): 516 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at HEAD b8b8557, run 2: 111 PASS, 0 FAIL, 3 not exercised (screen lock). Run 1 (integration.txt): 110 PASS, 1 FAIL, the #34 'tab opened during wait --text is adopted' check (popup never opened: new tab=False), open flake #149 in wait/tab code this diff does not touch; it has failed in 11 earlier evidence runs incl. a main run (evidence/issues/14-nav-header-parity/r4-verifier/loop3/integration-main.txt) | pass | `r1-verifier/integration2.txt` |
| issue Done-when: on local pages the button, disabled and read-only field each exit 1 with the reason, no click, no key, read-only value unchanged; normal field still typed; snapshot prints (readonly); fake-CDP unit tests red on main (17 failed) and green on the branch with zero Input.dispatchKeyEvent for refused cases; t_abx.py has the cases after the StaticText check | pass | `r1-verifier/proof.txt` |
| main-vs-branch, same reproductions: t_abx.py with main b4c1679's abx/abx vs branch, no check PASS on main and FAIL on branch in run 2 (run 1: only the #149 flake), 10 FAIL->PASS; hunt page (20 cases) main vs branch: every branch difference is a refusal where main printed ok for keys that went to a button, <body>, a read-only field, a link or a checkbox, except native select and <button role=combobox> (finding V3); late-focus page: no case where main beats the branch beyond noise (late-focus-summary.txt) | pass | `r1-verifier/main-vs-branch-integration.txt` |
| tests untouched after the tests commit 078441f (git log -p --first-parent --no-merges empty; no merge commits); the tests commit vs main removes or changes 0 test lines, so no DECISIONS.md ruling is needed | pass | `r1-verifier/tests-diff.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt, screen-state-integration.txt, screen-state-integration2.txt, screen-state-integration-main.txt all show com.apple.loginwindow; integration2.txt lists the three as NOT-EXERCISED. The diff touches no launch or focus code. |

Findings:
- **V1** (should-fix) The after-click focus check reads focus once, a few ms after mouseReleased. A role=button icon that focuses its field from a timer after the click is refused as `nothing typed (focus is on body)` although the field has focus moments later (the next snapshot shows it `(focused)`): setTimeout 30 ms and 150 ms refused 6/6, setTimeout 0 refused 1/11. DECISIONS.md and the issue say a search icon that focuses an inner field still works; that holds only when focus moves synchronously or within one frame (rAF 11/11, mouseup+setTimeout 0 11/11). Not a regression under Severity (a): main also fails these (it sends the first key to <body>, types 'ats' and prints ok: 6/6 at 30/150 ms, 2/11 for mouseup+0), and setTimeout 0 at 10/11 vs main's 11/11 is a 1-in-11 difference within the run-to-run spread at n=11. — late-focus-summary.txt (counts); raw: late-branch-{1,2,3}.txt, late-main-{1,2,3}.txt, late8-branch.txt, late8-main.txt; page v164late.html; driver hunt164late.py, hunt164late8.py

### rf1-coder — coder (fix wave rf1 after verify r1) round 2

gate: `{"gate": "pass", "stage": "issue-164-coder", "round": 2, "role": "coder (fix wave rf1 after verify r1)", "failed_checks": [], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD b13abb1: 518 passed (516 + the two new LateFocusCDP cases) | pass | `rf1-coder/unit.txt` |
| integration t_abx.py at HEAD b13abb1: 113 PASS, 0 FAIL, 3 not exercised (screen lock only); the 6 r1 #164 checks and the 2 new V1 checks (112, 113: every key of `late` lands in the field an icon focuses 100 ms after the click, plain and tabindex=0 icon) pass | pass | `rf1-coder/integration.txt` |
| V1 fixed on the reproduction: late-focus.html (the verifier's 5 cases + 2 focusable-icon cases + an icon that focuses nothing), 3 rounds: before the fix setTimeout 30/150 refused 3/3 on both icon kinds; after it every late case types `cats` in full 3/3, the dead icon is still refused 3/3 (`nothing typed (focus is on body)`) | pass | `rf1-coder/late-after.txt` |
| new unit tests red before the fix for the right reason: test_type.py at 917b801 code + the rf1 tests, 2 failed (`nothing typed (focus is on body)` / `(focus is on button)`), 17 passed | pass | `rf1-coder/red.txt` |
| new t_abx checks red before the fix: exported tests-commit tree 7c23a1c (r1 code), checks 112 and 113 FAIL with `nothing typed (focus is on body)` / `(focus is on button)`, field empty, no key; the third FAIL there is the known #34 wait-popup flake (#149), which this diff does not touch | pass | `rf1-coder/integration-red.txt` |
| main vs branch on the same reproductions: late-focus page, branch >= main in all 8 cases (main types part of the text and prints ok in 5 of them; branch types in full in 4 of those and refuses the dead icon); t_abx at b13abb1 has 0 FAIL, so no check passes on main and fails on the branch | pass | `rf1-coder/main-vs-branch.txt` |
| tests untouched after the rf1 tests commit 7c23a1c (empty diff to HEAD); 7c23a1c only adds lines (26 test_type.py, 10 t_abx.py, 0 removed); no merge commits, so no DECISIONS.md ruling is needed | pass | `rf1-coder/tests-diff.txt` |
| unit suite on the tree git merge-tree builds from origin/main 14bb58a + b13abb1 (advisory, not the merge-rule run): 520 passed; the only conflict is DECISIONS.md (both append a section) | pass | `rf1-coder/merged-tree-unit.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt, screen-state-repro.txt and screen-state-integration-red.txt show com.apple.loginwindow before every run; integration.txt lists the three as NOT-EXERCISED. The diff touches no launch or focus code. |

### r2-verifier — verifier (narrowed: fix wave rf1 findings, its own diff, regression run) round 2

gate: `{"gate": "pass", "stage": "issue-164-verify", "round": 2, "role": "verifier (narrowed: fix wave rf1 findings, its own diff, regression run)", "failed_checks": [], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 25ec4dc (code b13abb1): 518 passed | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at HEAD 25ec4dc: 113 PASS, 0 FAIL, 3 not exercised (screen lock only); the 6 r1 #164 checks and the 2 rf1 late-icon checks pass | pass | `r2-verifier/integration.txt` |
| issue Done-when: button, disabled and read-only field each exit 1 with the reason, no click, no key, read-only value 'fixed'; normal field still typed; snapshot prints (readonly); unit suite green incl. zero-key fake-CDP cases; the rf1 tests are red on the pre-fix code (2 failed, `nothing typed (focus is on body|button)`) | pass | `r2-verifier/proof.txt` |
| main (8d4086f) vs branch, same reproductions: late-focus page n=3 (branch full 21/21 in the 7 late cases, main 7/21; dead icon refused 3/3 with 0 keys, main ok with keys on <body>); r2 edges page n=3 (6 of 7 cases: branch types in full or refuses with 0 keys in every run while main prints ok without the full text every run; the 7th, focus moved off the field mid-type, is identical on both: ok, 'c' in the field, 'ats' on a button); r1 hunt page 20 cases (branch at 25ec4dc same outcome as r1 branch b8b8557 in all 20; no case better on main beyond r1's V3 select/combobox nit) | pass | `r2-verifier/main-vs-branch.txt` |
| tests untouched: after the rf1 tests commit 7c23a1c the test files are unchanged; since the r1 tests commit 078441f the only test-file change is 7c23a1c with added lines only (26 test_type.py, 10 t_abx.py, 0 removed); no merge commits, so no DECISIONS.md ruling is needed | pass | `r2-verifier/tests-diff.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt and all 6 entries of screen-state-repro.txt show com.apple.loginwindow; integration.txt lists the three as NOT-EXERCISED. The fix wave touches no launch or focus code. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-164-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run t_abx.py by the reviewer"], "blocking": 0, "should_fix": 3, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD c9a275e (code identical to b13abb1): 518 passed | pass | `r1-review/unit.txt` |
| tests untouched: no removed or changed line in abx/tests or stealth-check/t_abx.py after the tests commit 078441f (branch's own commits), none in the tests commit vs base b4c1679, no merge commits; no code change since b13abb1 | pass | `r1-review/tests-diff.txt` |
| issue Done-when proof, read from the r2 verifier's raw run at code b13abb1 (not rerun): button, disabled and read-only field exit 1 with the reason, clicks=[] keys=[] rofield='fixed'; snapshot line '(readonly)'; t_abx 113 PASS 0 FAIL | pass | `r1-review/../r2-verifier/integration.txt` |
| integration run t_abx.py by the reviewer | not-exercised | reviewer role reads the diff; lane A integration is the verifier's, and r2-verifier/integration.txt already ran it at the same code (b13abb1, no code change since: tests-diff.txt) |

Findings:
- **RV1** (should-fix) The PR body says "Combobox/listbox widgets ... still get the keys, as on main" and DECISIONS.md:1270 lists "a tabindex listbox or combobox with type-ahead" among what keeps working. That is false for `<button role=combobox>`, the usual custom-select trigger: NO_TEXT_JS refuses it before the click as `cannot type into eN (button)`, while the snapshot calls it `combobox`. `abx select` refuses it too (SELECT_JS: 'not a <select>'), so both keyboard paths are closed and the error names neither the role the agent sees nor a way forward. Main clicked it and type-ahead moved to the option. Not blocking under Severity (a): main left the combobox value unchanged ("Fruit") and printed ok, and the branch fails truthfully with no side effect. The r1 and r2 verifiers carried this as nit V3; it is raised here because the "Decisions made without you" text the user reviews is wrong. — button-combobox.txt (quotes ../r1-verifier/hunt-main.txt and hunt-branch.txt CASE 'button role=combobox opening a listbox with type-ahead': main exit 0, option Banana (selected, focused), combobox still "Fruit"; branch exit 1 `cannot type into e1838 (button)`, no click)
- **RV2** (should-fix) DECISIONS.md keeps role=button controls out of the pre-click check because "a search icon may focus a field when clicked, which the issue wants to keep working". A native `<button aria-label=Search>` or `<a href>` search icon, which is the more common markup, is refused before the click by NO_TEXT_JS as `(button)` / `(link)`, so `abx type <search icon> "cats"` no longer works for it, where main clicked and typed into the field that took focus. The issue's own Done-when requires a plain button to get no click, so the refusal itself is in scope; what is missing is the record and the agent's next step. SKILL.md lists the `(button)` and `(link)` errors with no instruction, while it does give one for `nothing typed`. — page.py:128 `if (!this.matches?.('input, textarea, select, button, a[href]') || this.matches(':read-write')) return '';` runs before act() in cli.py:500-503, whatever the button's click handler does. The verifiers' search-icon cases are all div role=button (../r1-verifier/v164hunt.html:18,20), so no run covers a native button icon.
- **RV3** (should-fix) The branch adds `readonly` to STATES (page.py:156), but the format_snapshot contract still says the states print "in the order checked, selected, pressed, expanded, disabled, focused". Main's #200 (8d4086f) just synced CONTRACT.md to the code, so this PR reopens the drift it closed. — contract-states.txt (CONTRACT.md:43 on the branch and on origin/main without readonly; page.py:156 with it; the branch does not touch CONTRACT.md)

### rvf1-coder — coder (review fix wave rvf1 after review r1) round 3

gate: `{"gate": "pass", "stage": "issue-164-coder", "round": 3, "role": "coder (review fix wave rvf1 after review r1)", "failed_checks": [], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD b01adf6 (origin/main 8d4086f merged in e61116e; origin/main still 8d4086f at the end of the round): 520 passed | pass | `rvf1-coder/unit.txt` |
| integration t_abx.py at HEAD b01adf6: 114 PASS, 0 FAIL, 3 not exercised (screen lock only); new check 114 (`<button role=combobox>` clicked once, its type-ahead gets the keys, fruitpick=Banana, exit 0) passes. The same check failed at the test commit f799839 with `cannot type into e47 (button)`, clicks=0, keys=[] (integration-red.txt: 113 PASS, 1 FAIL) | pass | `rvf1-coder/integration.txt` |
| issue Done-when at HEAD b01adf6 (t_abx checks 106-109): button, disabled and read-only field exit 1 with `cannot type into eN (button, disabled input or read-only input)`, clicks=[] keys=[] rofield='fixed'; snapshot prints `(readonly)` | pass | `rvf1-coder/integration.txt` |
| main vs branch: t_abx at b01adf6 has 0 FAIL, so no t_abx check passes on main and fails on the branch. Hunt page (rvf1hunt.html), main 8d4086f vs branch b01adf6: both `<button role=combobox>` kinds pick the same option as main (Banana, Leek); a disabled one is refused before the click (`disabled button`) where main sent the key to <body> and printed ok; a native <button> or <a href> search icon is refused with no click where main clicked it and typed `cats` into the field it focused, the trade the issue's Done-when requires (finding RV2-M) | pass | `rvf1-coder/main-vs-branch.txt` |
| tests-untouched diff since the tests commit 078441f at HEAD b01adf6: stealth-check/t_abx.py gains lines only (f799839); one changed line, abx/tests/CONTRACT.md:43 (1850978, RV3: the word `readonly,` added to the states list), awaits this round's verifier ruling in DECISIONS.md; the merge e61116e touched no test file (remerge-diff empty) | pass | `rvf1-coder/tests-diff.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before integration-red, integration-1850978, both hunts and the final integration run; integration.txt lists the three as NOT-EXERCISED. The diff touches no launch or focus code. |

### rvf1-verifier — verifier (rvf1: re-check of review r1 findings RV1-RV3 after fix wave 1850978/b01adf6) round 4

gate: `{"gate": "pass", "stage": "issue-164-verify-after-review-fix-wave-1", "round": 4, "role": "verifier (rvf1: re-check of review r1 findings RV1-RV3 after fix wave 1850978/b01adf6)", "failed_checks": [], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 0b21dee (origin/main 8d4086f already merged, origin/main unchanged): 520 passed | pass | `rvf1-verifier/unit.txt` |
| integration t_abx.py at HEAD 0b21dee: run 2 114 PASS, 0 FAIL, 3 not exercised (screen lock only), new check 114 (<button role=combobox> type-ahead) PASS. Run 1 (integration.txt) was 113 PASS / 1 FAIL: only check 63, the #34 wait-popup check (no type command in it; the popup never opened), the known flake #149 with the same FAIL in 13 earlier evidence runs (known-flake-34.txt) | pass | `rvf1-verifier/integration-run2.txt` |
| issue Done-when at HEAD 0b21dee: t_abx button / disabled / read-only refused with no click and no key, rofield='fixed', snapshot prints (readonly) | pass | `rvf1-verifier/integration-run2.txt` |
| main 8d4086f vs branch 0b21dee: hunt page with the coder's 5 cases plus 3 of mine. Every case where main types into a field or widget that takes keys, the branch does the same (Fruit list -> Banana, Veg picker -> Leek, City picker popup search -> 'rome'), except the native <button>/<a href> search icons that the Done-when requires refusing (RV2, documented). Disabled combobox buttons (attribute and <fieldset disabled>) and a read-only input are refused before the click where main sent keys to <body> or the field and printed ok. t_abx run 2 has 0 FAIL, so no t_abx check is better on main | pass | `rvf1-verifier/main-vs-branch.txt` |
| tests-untouched diff since tests commit 078441f at HEAD 0b21dee: one changed line (abx/tests/CONTRACT.md:43, 1850978, adds 'readonly,'), ruled accepted in DECISIONS.md by this round; t_abx.py and test_*.py added lines only; merge e61116e remerge-diff empty on test paths | pass | `rvf1-verifier/tests-diff.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow at round start and before both integration runs and both hunts; integration-run2.txt lines 4, 123, 126 are NOT-EXERCISED. The fix wave touches no launch or focus code. |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "06-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run t_abx.py by the reviewer"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD c959c83 (code = b01adf6, origin/main 8d4086f merged, origin/main not ahead): 520 passed | pass | `r2-review/unit.txt` |
| tests-untouched diff since tests commit 078441f: one changed line (abx/tests/CONTRACT.md:43, 1850978) ruled accepted in DECISIONS.md:1364; other test commits add lines only; merge e61116e remerge-diff empty on test paths | pass | `r2-review/tests-diff.txt` |
| issue Done-when, read from the rvf1 verifier's raw run at 0b21dee (same code as HEAD): button / disabled / read-only refused exit 1 with the reason, clicks=[] keys=[] rofield='fixed'; snapshot prints (readonly); 114 PASS 0 FAIL | pass | `r2-review/../rvf1-verifier/integration-run2.txt` |
| main-vs-branch regression run, read from the rvf1 verifier (same code as HEAD): only main-better cases are the native <button>/<a href> icons the Done-when requires refusing (documented, RV2) | pass | `r2-review/../rvf1-verifier/main-vs-branch.txt` |
| integration run t_abx.py by the reviewer | not-exercised | reviewer reads the diff; lane A integration belongs to the verifier, and ../rvf1-verifier/integration-run2.txt ran it on identical code (git diff b01adf6 HEAD touches DECISIONS.md and evidence only, head.txt) |
