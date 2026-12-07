# #182 — click wheels a strip sideways to reach an item scrolled out of it

Coder round 1 draft; the gatekeeper completes it after the verifier and reviewer rounds.

## What changed
`Tab.click_node` (abx/abx/page.py) no longer hit-tests a click point outside the on-screen part of the element's
strip: its nearest ancestor with `overflow-x` auto|scroll and more to scroll, on its containing-block chain (new
isolated-world `STRIP_JS`). Once nothing cuts the point off vertically, `_wheel_across` moves the pointer onto the
strip on the point's row and wheels it with deltaX steps (`human.scroll_steps`, deltaY 0) toward the middle of its
on-screen part, then re-measures. The page itself is never wheeled sideways, so an element off screen with no strip
keeps `off-screen` (D9). `hover`, `type` and `upload` share the path. No new CDP method. Docs: SKILL.md,
DESIGN-abx.md, TELLS.md (C7, C11), DECISIONS.md. New fixture `stealth-check/www/strip.html`, five `strip:` checks in
t_abx.py, 10 unit tests in `abx/tests/test_strip_click.py`.

## Proof
- Done-when, integration (`r1-coder/integration.txt`, `r1-coder/integration-run2.txt`): `Dec 8` (past the strip's
  edge), `Dec 25` (past the viewport's edge; the page shows `picked 25`) and `Dec 3` (then left of the strip) are
  clicked after abx's own sideways wheel with the page's dy unchanged; `Away button` (off screen, no scroller) is
  refused `off-screen` with no mousedown and no sideways wheel; a position:fixed menu item beside the strip is clicked
  with no sideways wheel; `probe: no scroll without wheel (C7/C11)` passes. Run 1's only FAIL is open flake #149
  (`r1-coder/flakes.txt`); run 2 is 141 PASS, 0 FAIL.
- Main vs branch, same script (`r1-coder/repro-main.txt`, `r1-coder/repro-branch.txt`): main refuses Dec 8, Dec 25, a
  strip below a pane's fold, a scroll-snap card and an RTL strip item; the branch clicks all five kinds.
- Unit suite 675 passed (`r1-coder/unit.txt`); seven mutants each fail a test (`r1-coder/mutants.txt`); tests diff
  since the tests commit is added lines only (`r1-coder/tests-untouched.txt`).

## Unproven / not-exercised
- The 5 focus checks: screen locked (`r1-coder/screen-state.txt`). The diff does not touch launch or focus code.
- Real sites: none used. Whether a detector scores deltaX wheels without momentum is unmeasured (TELLS.md C7).
- Left as on main (`r1-coder/gaps-branch.txt`): slotted cards in a shadow-DOM carousel, a strip around an `<iframe>`,
  a fixed button inside a vertical pane shown outside it.

## Gates
### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal, front restored after new-tab clicks)"], "blocking": 0, "should_fix": 0, "nit": 6, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: 24f540f adds abx/tests/test_strip_click.py (8 tests), stealth-check/www/strip.html and 5 t_abx.py strip checks; red at main's page.py: the 5 strip-click tests fail as the issue reports (`covered by body` past the strip's edge, `off-screen` past the viewport's edge, below the fold, in a pane), the 3 refusal guards pass. c5bfaa9 adds 2 tests (a strip wider than the viewport, a strip inside an iframe), red on main too (red-added.txt) | pass | `r1-coder/red.txt` |
| full unit suite (cd abx && uv run pytest -q) at 82833ab: 675 passed | pass | `r1-coder/unit.txt` |
| issue proof (Done-when), integration at f73fc05: `Dec 8` (past the strip's edge), `Dec 25` (past the viewport's edge, page shows `picked 25`) and `Dec 3` (then left of the strip) clicked after abx's own sideways wheel, page dy unchanged; `Away button` (off screen, no scroller) refused `off-screen` with no mousedown and no sideways wheel; the fixed menu item beside the strip clicked with no sideways wheel; `probe: no scroll without wheel (C7/C11)` PASS. Same in both runs | pass | `r1-coder/integration.txt` |
| integration t_abx.py (lane A, screen locked), two runs on the same code: run 1 140 PASS / 1 FAIL (#34 wait-popup, open flake #149, same 5.6 s signature), run 2 141 PASS / 0 FAIL; 5 not exercised each | pass | `r1-coder/flakes.txt` |
| main-vs-branch regression run, same repro.py (throwaway Chrome 9335, 1200x1459): main refuses Dec 8 (`covered by body`), Dec 25, a strip below a pane's fold, a scroll-snap card and an RTL strip item (`off-screen`); the branch clicks all of them with scrollNoWheel=0; both refuse the off-screen button and both click the fixed menu item and an absolute dropdown that escapes its strip (no sideways wheel on the branch) | pass | `r1-coder/repro-branch.txt` |
| tests-untouched diff: git diff 24f540f -- abx/tests stealth-check/t_abx.py = 83 added lines (c5bfaa9), 0 removed or changed | pass | `r1-coder/tests-untouched.txt` |
| mutants: each of 7 rules broken alone (deltaY instead of deltaX, no vertical-first rule, the strip's whole box instead of its on-screen part, no frame origin offset, no on-screen guard, no pointer move onto the strip, press while cut off) fails at least one test; unmutated 10 passed | pass | `r1-coder/mutants.txt` |
| focus checks (front restored after launch, no focus steal, front restored after new-tab clicks) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before every run; t_abx.py printed NOT-EXERCISED for these 5 checks in both runs. The diff does not touch launch or focus code. |
