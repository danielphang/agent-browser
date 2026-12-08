# #277 `abx click` refuses a natively disabled control

## What changed
- `abx/abx/page.py` `Tab.click_node`: for a press only, an element matching `:disabled` (a disabled button or
  checkbox, a control inside `<fieldset disabled>`) is refused before any pointer input with `NotClickable("disabled")`,
  which the CLI prints as `error: not clickable (disabled)` (exit 1). One clause in the first guard and a one-line
  `DISABLED_JS`, run like the other guards through `Runtime.callFunctionOn` in abx's isolated world. No new CDP
  method, no new tell.
- `hover` (`press=False`) skips the check, so a disabled control's tooltip can still be read. `aria-disabled` is not
  checked: the page decides what that click does, and an aria-disabled link still navigates.
- `skills/browser/SKILL.md`: `(disabled)` in click's refusal list, with what to do (look for an empty `(required)` or
  an `(invalid)` field rather than retrying), and hover reaches a disabled control. `DESIGN-abx.md` lists the refusal.
- Tests first (commit dc8d7b1a, added lines only): two cases in `abx/tests/test_click_guard.py` and t_abx checks
  179-181 on the new `stealth-check/www/disabled.html`.

## Proof it works
Same page, same script (`r1-coder/repro277.py`), main b846c647 vs the branch:

| command on disabled.html | main (`r1-coder/repro-main.txt`) | branch (`r1-coder/repro-branch.txt`) |
|---|---|---|
| `click` disabled button | exit 0 `ok`, moves 0 -> 45, no mousedown | exit 1 `not clickable (disabled)`, moves 0 -> 0 |
| `click` disabled checkbox | exit 0 `ok`, moves 45 -> 95, no mousedown | exit 1 `not clickable (disabled)`, moves 0 -> 0 |
| `click` button in disabled fieldset | exit 0 `ok`, moves 95 -> 124, no mousedown | exit 1 `not clickable (disabled)`, moves 0 -> 0 |
| `hover` disabled button | exit 0 `ok`, moves 124 -> 154 | exit 0 `ok`, moves 0 -> 52 |
| `click` aria-disabled link | lands on page2.html | lands on page2.html |

The gated integration run proves the same as checks 179-181 (`r1-coder/integration.txt` lines 114-116): 181 PASS,
0 FAIL, 5 not exercised, exit 0. The new unit case fails on main with `DID NOT RAISE` (`r1-coder/red.txt`) and passes
on the branch, 698 passed (`r1-coder/unit.txt`).

## Unproven or not exercised
- Focus checks: the screen was locked (`r1-coder/screen-state.txt`, `com.apple.loginwindow`). The diff touches no
  launch or focus code.
- The full main-vs-branch regression run is left to the verifier.
- `upload` on a disabled file input goes through the same guard; read from the code path, not run.
- Not covered, by the issue's scope: `click <x>,<y>` and a `StaticText` ref inside a disabled control (C1, nit).

## Decisions made without you
- None beyond the issue's proposed fix.

## Checks
### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit dc8d7b1a with main's page.py, test_disabled_element_is_refused_before_any_pointer_input fails with DID NOT RAISE NotClickable, 697 others pass (the hover case passes on main: it guards against over-refusing) | pass | `r1-coder/red.txt` |
| unit suite on the branch (698 passed) | pass | `r1-coder/unit.txt` |
| issue proof (unit): an element matching :disabled is refused with `disabled` and no Input.dispatchMouseEvent; hover_node on it sends mouseMoved and no mousePressed | pass | `r1-coder/unit.txt` |
| integration t_abx.py at 2db5e7ea: 181 PASS, 0 FAIL, 5 not exercised (screen lock only), exit 0 | pass | `r1-coder/integration.txt` |
| issue proof (integration checks 179-181, integration.txt lines 114-116): on www/disabled.html click on the disabled button, the disabled checkbox and the button in a disabled fieldset each exit 1 `error: not clickable (disabled)` with mousemoves 0 -> 0 and no mousedown; hover on the disabled button exits 0 `ok` with mousemoves 0 -> 33; the aria-disabled link click exits 0 with url=.../page2.html?tag=ariadis | pass | `r1-coder/integration.txt` |
| issue proof (same page, same script, main vs branch): main b846c647 prints ok (exit 0) for all three disabled clicks with the probe's cumulative mousemoves at 45, 95, 124 and no mousedown; the branch exits 1 `not clickable (disabled)` with 0 moves; hover and the aria-disabled link behave the same on both | pass | `r1-coder/repro-branch.txt` |
| tests-untouched: git diff dc8d7b1a -- abx/tests stealth-check/t_abx.py is empty; the tests commit only adds lines (30 + 36 added, 0 removed) | pass | `r1-coder/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt and screen-state-2.txt show com.apple.loginwindow; integration.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |
| main-vs-branch regression run | not-exercised | left to the verifier. The coder ran the full integration on the branch only; repro-main.txt vs repro-branch.txt compares the issue page only. |
