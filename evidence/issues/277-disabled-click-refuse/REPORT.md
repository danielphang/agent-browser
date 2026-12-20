# #277 `abx click` refuses a natively disabled control

## What changed
- `abx/abx/page.py` `Tab.click_node`: a press on an element that matches `:disabled` is refused before any pointer
  input with `NotClickable("disabled")`. That covers a disabled button or checkbox, a control inside
  `<fieldset disabled>`, and a disabled option or optgroup. The CLI prints it as `error: not clickable (disabled)`
  and exits 1. The change is one clause in the first guard and a one-line `DISABLED_JS`, which runs like the other
  guards through `Runtime.callFunctionOn` in abx's isolated world. No new CDP method, no new tell.
- `hover` (`press=False`) skips the check, so a disabled control's tooltip can still be read. `aria-disabled` is not
  checked: the page decides what that click does, and an aria-disabled link still navigates.
- `upload` clicks through the same guard, so a disabled file input now gets `not clickable (disabled)`. Before, it
  got a pointer press and then `no file chooser opened`.
- `skills/browser/SKILL.md` adds `(disabled)` to click's refusal list with what to do next: look for an empty
  `(required)` or an `(invalid)` field rather than retrying. It also says hover still reaches a disabled control.
  `DESIGN-abx.md` lists the refusal.
- Tests came first in commit dc8d7b1a, added lines only: two cases in `abx/tests/test_click_guard.py` and t_abx
  checks 179-181 on the new `stealth-check/www/disabled.html`.

## Proof it works
- Issue's Done-when, gated integration run at the verified code (`r1-verifier/integration-run2.txt` lines 114-116):
  the disabled button, the disabled checkbox and the button in a disabled fieldset each exit 1
  `error: not clickable (disabled)` with probe mousemoves 0 -> 0 and no mousedown. `hover` on the disabled button
  exits 0 with 0 -> 37 moves. The aria-disabled link lands on page2.html. Full run: 181 PASS, 0 FAIL, 5 not
  exercised (screen lock only), exit 0.
- Main vs branch on the same 14-command page (`r1-verifier/repro-compare.txt`). Main b846c647 prints `ok` for 7
  natively disabled targets, including an iframe, a below-the-fold button, a disabled option and an option in a
  disabled optgroup. The page gets moves and pointerdown/pointerup on each, but no mousedown or click. The branch
  refuses all 7 and the page sees no event. Upload on a disabled file input is refused with no event. The enabled
  cases (first-legend button, aria-disabled button, enabled option) still click on both, and hover still moves.
  Main does better on no row.
- The new unit case fails on main with `DID NOT RAISE` (`r1-coder/red.txt`). The full unit suite passes on the
  final head: 698 passed (`r1-gatekeeper/rebased-tests.txt`; origin/main had not moved, so the merge was a no-op).
- Tests untouched after the tests commit. No branch commit touches `abx/tests` or `stealth-check/t_abx.py`, and the
  tests commit removes 0 lines, so no ruling is needed (`r1-gatekeeper/tests-untouched.txt`).
- Gates: coder, verifier and reviewer all `pass` (`r1-gatekeeper/gates.txt`).

## Unproven or not exercised
- Focus checks (launch frontmost restore, focus steal, new-tab focus restore). The screen was locked
  (`r1-verifier/screen-state.txt`, `com.apple.loginwindow`). The diff touches no launch or focus code: only
  `abx/abx/page.py` `click_node`.
- Not covered, by the issue's scope (C1, nit, not reproduced): `click <x>,<y>` has no element to test, and a
  `StaticText` ref inside a disabled control has no `matches`.

## Nits left open (no follow-up issue; the loop ended below its cap with no should-fix)
- V1: the snapshot marks an aria-disabled control `(disabled)` too, but click refuses only native ones.
  SKILL.md could say so (`r1-verifier/repro-branch.txt`, line e13).
- R1: the guard relies on `and` binding tighter than `or` (`abx/abx/page.py:688-689`). Parentheses would make the
  hover skip obvious.
- R2 (fixed here): the earlier report listed the main-vs-branch run and the upload case as unproven. The verifier
  ran both, and this report cites them.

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

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at d7c260c3: 698 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py run 2 at d7c260c3, nothing else running: 181 PASS, 0 FAIL, 5 not exercised (screen lock only), exit 0. Run 1 (integration.txt) had 1 FAIL, the #164 V1 late-focus type check catching the previous command's trailing keyup ('u','e','latefield'); it ran while my repro drove a second Chrome, the same FAIL is in 5 main-abx runs in evidence, and it is open issue #209 | pass | `r1-verifier/integration-run2.txt` |
| tests-untouched: no branch commit after the tests commit dc8d7b1a touches abx/tests or stealth-check/t_abx.py; the tests commit adds 77 lines and removes 0; no merge commits, so no test ruling is needed in DECISIONS.md | pass | `r1-verifier/tests-untouched.txt` |
| issue proof (Done-when, t_abx checks 179-181, integration-run2.txt lines 114-116): click on the disabled button, disabled checkbox and the button in a disabled fieldset each exit 1 `error: not clickable (disabled)` with probe mousemoves 0 -> 0 and no mousedown; hover on the disabled button exits 0 `ok` with mousemoves 0 -> 37; the aria-disabled link click navigates to page2.html?tag=ariadis | pass | `r1-verifier/integration-run2.txt` |
| main-vs-branch regression on the same reproduction (repro/repro_v277.py, 14 commands on a local page, page's own main-world event counters): main b846c647 prints ok for 7 natively disabled targets (span-child button, checkbox in label, fieldset button, disabled option, option in disabled optgroup, fieldset button in an iframe, button below the fold) while each gets pointerdown/pointerup and mousemoves but no mousedown/click (the below-fold one also 10 wheels); the branch refuses all 7 with `not clickable (disabled)` and the page sees no event. Upload on a disabled file input: main exit 1 `no file chooser opened` after a pointer press, branch exit 1 `not clickable (disabled)` with no event. Unchanged on both: the button in the first <legend> of a disabled fieldset, an aria-disabled button and an enabled option still click (mousedown+click reach the page); select/type on disabled fields refuse as before; hover on a disabled button moves (42 moves, no press). Main does better on no row | pass | `r1-verifier/repro-compare.txt` |
| no new tell: the diff adds no CDP method (allowlist test 5 passed); DISABLED_JS runs through Tab.call in the abx isolated world like STYLE_JS/BLOCKED_JS, and a refused press sends no input at all | pass | `r1-verifier/tells-check.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt and screen-state-2.txt show com.apple.loginwindow; integration-run2.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at 201b249c: 698 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched: no branch commit after the tests commit dc8d7b1a touches abx/tests or stealth-check/t_abx.py, no merge commits, the tests commit adds 77 lines and removes 0; no code change since the verified head d7c260c3; allowlist, TELLS.md and DECISIONS.md untouched; branch is on origin/main b846c647 | pass | `r1-review/tests-untouched.txt` |
