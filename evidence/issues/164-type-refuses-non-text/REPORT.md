# #164 `abx type` refuses what takes no text

**What changed.** `abx type` used to click the ref and type with no check, so it pressed buttons, sent keys to
`<body>` for a disabled field and changed nothing in a read-only one, printing `ok` each time. Now:

- Before anything is clicked, a native control that takes no text is refused: `error: cannot type into e13 (button)`,
  `(disabled input)`, `(read-only input)`, `(checkbox)`, `(link)`, `(select)`. The test is `:read-write`, which
  real Chrome 158 holds for every text, number and date/time input, textarea and contenteditable
  (`r1-coder/spike-read-write.txt`).
- After the click, before any key (`--clear` included), focus in the ref's document is read, up to 10 times 50 ms
  apart, because an icon may focus its field a moment after the click (fix wave rf1, verifier finding V1). If it is
  still on `<body>` (not contenteditable), on such a control, or on a custom control a key activates (`role=button`,
  `checkbox`, `link`, `menuitem*`, `radio`, `switch`, `tab`), nothing is typed:
  `error: nothing typed (focus is on body)`.
- The snapshot prints `(readonly)`.

No new CDP method (`Runtime.callFunctionOn` in the isolated world, already allowlisted); TELLS.md unchanged.

**Proof.** `r1-coder/proof.txt` has the five commands verbatim on main (all `ok`) and on the branch (each refused
with its reason). The page saw no click on the three refused controls and no key in any case
(`rf1-coder/integration.txt`, checks 106-111). Icons that focus their field 30 or 150 ms after the click, with or
without `tabindex`, now type in full 3/3. Before rf1 they were refused, and main typed part of the text into `<body>`
and printed `ok`. An icon that focuses nothing is still refused (`rf1-coder/main-vs-branch.txt`). t_abx checks
112-113 pin this. Main vs branch on the same `t_abx.py`: no check passes on main and fails on the branch
(`r1-coder/main-vs-branch.txt`, `rf1-coder/integration.txt`: 0 FAIL).

**Decisions made without you** (DECISIONS.md, "#164"): the after-click check refuses a list (body, native non-text
controls, key-activated ARIA roles) instead of the issue's "anything not editable", so combobox/listbox widgets,
closed-shadow fields and editor iframes still get the keys as on main. ARIA-role controls are not refused before the
click (a search icon may focus a field), so one is clicked before being refused. The after-click read waits about
0.5 s for focus to reach an editable element. A refusal after the click therefore arrives about 0.6 s later than in
r1 (`rf1-coder/timings.txt`).

**Unproven / not-exercised.** Focus checks (screen locked). A plain focusable `div tabindex=0` with no listed role
still gets the keys, as on main (C3). Focus that arrives more than about 0.5 s after the click is still refused. A
click that navigates gives `error: stale ref, run snapshot` with no key sent, although the click happened (verifier
nit V2, `r1-verifier/hunt-branch.txt`). An earlier version of this report said a raw `CDPError`, which was wrong.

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
