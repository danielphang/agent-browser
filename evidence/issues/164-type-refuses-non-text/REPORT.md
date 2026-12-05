# #164 `abx type` refuses what takes no text

**What changed.** `abx type` used to click the ref and type with no check, so it pressed buttons, sent keys to
`<body>` for a disabled field and changed nothing in a read-only one, printing `ok` each time. Now:

- Before anything is clicked, a native control that takes no text is refused: `error: cannot type into e13 (button)`,
  `(disabled input)`, `(read-only input)`, `(checkbox)`, `(link)`, `(select)`. The test is `:read-write`, which
  real Chrome 158 holds for every text, number and date/time input, textarea and contenteditable
  (`r1-coder/spike-read-write.txt`).
- After the click, before any key (`--clear` included), focus in the ref's document is read. If it is on `<body>`
  (not contenteditable), on such a control, or on a custom control a key activates (`role=button`, `checkbox`,
  `link`, `menuitem*`, `radio`, `switch`, `tab`), nothing is typed: `error: nothing typed (focus is on body)`.
- The snapshot prints `(readonly)`.

No new CDP method (`Runtime.callFunctionOn` in the isolated world, already allowlisted); TELLS.md unchanged.

**Proof.** `r1-coder/proof.txt` has the five commands verbatim on main (all `ok`) and on the branch (each refused
with its reason). The page saw no click on the three refused controls and no key in any case
(`r1-coder/integration.txt`, checks 106-111). Main vs branch on the same `t_abx.py`: no check passes on main and
fails on the branch; 10 go FAIL to PASS (`r1-coder/main-vs-branch.txt`).

**Decisions made without you** (DECISIONS.md, "#164"): the after-click check refuses a list (body, native non-text
controls, key-activated ARIA roles) instead of the issue's "anything not editable", so combobox/listbox widgets,
closed-shadow fields and editor iframes still get the keys as on main. ARIA-role controls are not refused before the
click (a search icon may focus a field), so one is clicked before being refused.

**Unproven / not-exercised.** Focus checks (screen locked). A plain focusable `div tabindex=0` with no listed role
still gets the keys, as on main (C3). A click that navigates makes the after-click read fail as a raw `CDPError`
(C2, not reproduced).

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
