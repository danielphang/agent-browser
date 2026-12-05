# Report: #105, snapshot shows field values and states

Closes #105

## What changed
`abx snapshot` lines now show a field's current value and its set states between the name and the ref:
`- textbox "Date" = "12/07/2026" [e132]`, `- checkbox "Twilight" (checked) [e139]`. States are checked/mixed, selected,
pressed, expanded, disabled, focused, and they print only when set. Values have whitespace collapsed and are cut at 100
chars. All of it comes from the AX nodes `Accessibility.getFullAXTree` already returns. `_extra()` in
`abx/abx/page.py` is a pure helper with a one-line call site, so there is no new CDP method and no new tell
(`r1-review/cdp-check.txt`). Docs were updated in `skills/browser/SKILL.md`, `DESIGN-abx.md` and `abx/tests/CONTRACT.md`.
New local page: `stealth-check/www/fields.html`.

## Proof
- End to end with real abx on a throwaway Chrome (9335) and local `fields.html`, the snapshot shows
  `textbox "Date" = "12/07/2026"`, `checkbox "Twilight" (checked)` and the password masked as `•••••••`. After
  `abx type e133 hello`, the next snapshot shows `textbox "Empty box" = "hello"`
  (`r1-verifier/it-branch/transcript.txt` lines 498-557).
- Main vs branch: the same `t_abx.py` passes 67 gating checks on each. The only differences are the two new #105
  checks, which FAIL on main and PASS on the branch. Main does better on none (`r1-verifier/main-vs-branch.txt`).
- The new unit tests were red on main's code (`r1-verifier/red-on-main.txt`) and the suite is green on the branch (255 passed).
- Gates: coder, verifier and reviewer all `pass` (`gates.txt`).

## Test changes
The tests commit 830edd5 changed two existing lines: the `REF` regex in `stealth-check/t_abx.py` and the
`format_snapshot` row in `abx/tests/CONTRACT.md`. The r1 verifier ruled both **accepted** in `DECISIONS.md`. No test
line changed after the tests commit (`r1-verifier/tests-untouched.txt`).

## Unproven / not-exercised
- **The focus/frontmost checks** (launch restore, no focus steal, restore after new-tab click) were not exercised. The
  screen was locked (`r1-verifier/screen-state.txt` = `com.apple.loginwindow`). The diff touches no launch or focus
  code, only snapshot formatting in page.py.

## Deferred
- V2: native date/time inputs show only sub-spinbuttons with doubled names, and the whole value shows only with
  `--all`. This predates #105. Tracked in #134.
- V1 (nit): values print unescaped, so a value containing `"` or `[eN]` can look ambiguous. The ref is still the
  last `[eN]` on the line. Tracked in #135.
- C1 (coder, about the test-change ruling) is resolved by the verifier's ruling.

## Decisions made without you
- Only set states print. `pressed` is shown even though the issue's list leaves it out. Values are cut at 100 chars.
  `--find` still matches role and name only (`DECISIONS.md`, #105 section).
- Merged after one round with only nits open (V1, V2) instead of spending a fix wave on them. Both are deferred to
  #134 and #135 (`DECISIONS.md`).

---

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration run t_abx.py incl. new checks 64/65 on fields.html", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: new tests red at the tests commit for the missing suffix (5 failed, 250 passed) | pass | `r1-coder/red.txt` |
| unit suite green on the branch (255 passed) | pass | `r1-coder/unit.txt` |
| tests untouched after the tests commit (git diff <tests-commit> -- abx/tests stealth-check/t_abx.py is empty) | pass | `r1-coder/tests-diff.txt` |
| issue proof (unit level): format_snapshot on an AX tree captured from real Chrome shows value/state lines, password masked | pass | `r1-coder/real-tree-render.txt` |
| integration run t_abx.py incl. new checks 64/65 on fields.html | not-exercised | Not run by the coder: this brief did not assign lane A (t_abx.py's fixed ports are lane A only) and the change is output formatting, not browser behaviour. The verifier owns this run. |
| main-vs-branch regression run | not-exercised | Verifier's check; not a coder step. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch 7c3b633: 255 passed | pass | `r1-verifier/unit.txt` |
| tests untouched after tests commit 830edd5 (empty diff on abx/tests, t_abx.py, www); the two changed test lines in 830edd5 (REF regex, CONTRACT.md row) ruled accepted in DECISIONS.md | pass | `r1-verifier/tests-untouched.txt` |
| integration t_abx.py on branch: 64 PASS, only FAILs are the 3 lock-forced NOT EXERCISED focus/frontmost checks | pass | `r1-verifier/integration-branch.txt` |
| issue proof end to end (real abx, throwaway Chrome 9335, local fields.html): snapshot shows `textbox "Date" = "12/07/2026"`, `checkbox "Twilight" (checked)`, mixed/selected/expanded/disabled/pressed/focused, password `•••••••`; after `abx type` + `abx click` the next snapshot shows `= "hello"` and `(checked, focused)` | pass | `r1-verifier/it-branch/transcript.txt` |
| issue proof on more field kinds (edge.html: number/email/search/date/time spinbuttons, multi-select, switch, tab, aria-pressed=mixed, contenteditable, disabled field, type into placeholder-only box then snapshot --find) | pass | `r1-verifier/edge-branch.txt` |
| main-vs-branch regression: same t_abx.py on main 1121ed6 and branch; 67 gating checks each, only differences are the 2 new #105 checks (main FAIL, branch PASS); main better on none | pass | `r1-verifier/main-vs-branch.txt` |
| main-vs-branch on edge.html: main prints no values/states for the same page | pass | `r1-verifier/edge-main.txt` |
| new unit tests red on main code (5 failed, 250 passed) | pass | `r1-verifier/red-on-main.txt` |
| focus/frontmost checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt and screen-state-main-run.txt show bundleID=com.apple.loginwindow; t_abx.py forced these to FAIL ... NOT EXERCISED on both main and branch. The diff touches no launch or focus code (page.py formatting only). |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["focus/frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on branch HEAD adc8441, run by the reviewer: 255 passed | pass | `r1-review/unit.txt` |
| tests untouched since tests commit 830edd5 (empty diff on abx/tests, t_abx.py, www); the only removed/changed test lines (REF regex, CONTRACT.md format_snapshot row) are ruled accepted by the r1 verifier in DECISIONS.md; test_allowlist.py and TELLS.md untouched | pass | `r1-review/tests-diff.txt` |
| no CDP method added: production diff (abx/abx) contains no send() call and no Domain.method string; _extra reads only nodes getFullAXTree already returned | pass | `r1-review/cdp-check.txt` |
| issue proof (Done-when) read from the verifier's raw integration transcript: on fields.html snapshot shows textbox "Date" = "12/07/2026", checkbox "Twilight" (checked), (mixed), combobox "Course" = "South", option (selected), button (expanded)/(disabled)/(pressed), password •••••••; after `abx type e133 hello` + `abx click e140` the next snapshot shows = "hello" and (checked, focused) | pass | `r1-review/../r1-verifier/it-branch/transcript.txt` |
| main-vs-branch regression (verifier's run, re-read): 67 gating checks each; only the two new #105 checks differ (main FAIL, branch PASS); main better on none | pass | `r1-review/../r1-verifier/main-vs-branch.txt` |
| no stray values on non-field lines: in the real-Chrome capture of fields.html, index.html (the probe page) and showmodal.html, only textbox/combobox/slider nodes carry a non-empty AX value, so headings, links and StaticText lines keep their old shape | pass | `r1-review/ax-values.txt` |
| focus/frontmost checks | not-exercised | reviewer ran no integration (lane A belongs to the verifier); verifier's screen-state.txt shows com.apple.loginwindow. The diff touches no launch or focus code (page.py formatting only). |
