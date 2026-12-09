# #287: a far act wheels the page, not what the pointer rests on

**Goal.** When `click`, `hover` or `type` must wheel a far target into view, the wheel goes from a point where it
moves the target's container (the page, or the target's own scroll box). It never goes to another scroll box under a
resting pointer, and never to the focused field. The far act lands in one command and nothing else on the page moves.

**What was broken.** `Tab._wheel_toward` kept the pointer wherever it rested inside the wheel area (the whole viewport
for a page scroll), or picked a random point, without asking what was under it. After a click in a data grid or a
fixed sidebar, the wheel scrolled that box. The target's box never moved, and `click_node` said `off-screen`. After
`type` into a number field, the wheel stepped its value (12 -> 6 headless, 12 -> 1 in the integration Chrome). A map
that zooms on the wheel ate it the same way.

**Fix.** `Tab._wheel_point` hit-tests each candidate point (`DOM.getNodeForLocation`) and runs `WHEEL_JS` on the node.
A point is used only when the node is in the page's own document, outside the focused element, and its scroll
container (itself included) is the one to move. The candidates are where the pointer rests, then points near the
target's column on rows from the middle out. Both are jittered, never the click's exact x. With no such point, main's
choice stands. A wheel that left the box where it was is tried once more from a point off the node the pointer rests
on, before `off-screen`. No new CDP method, no new input event type, no page-visible script.

**Proof.** On main, 12 of 12 far acts end `off-screen` (`r1-coder/repro-main.txt`), and t_abx.py checks 199-202 fail
(`r1-coder/integration-red.txt`). On the branch, 12 of 12 land (`r1-coder/repro-branch.txt`), and the four checks
pass 3 of 3 runs each in a full run that is 202 PASS, 0 FAIL (`r1-coder/integration.txt`). No gating check passes on
main and fails on the branch (`r1-coder/regression-main-vs-branch.txt`).

**Unproven / not exercised.** The focus and frontmost checks (screen locked, `r1-coder/screen-state.txt`). The map's
zoom stays 11 in the integration Chrome (3 of 3) but moves one burst in a headless 1200x800 window, where the middle
row is over the map. A listener that takes the wheel is invisible without a CDP method off the allowlist (C287-1,
DECISIONS.md "#287"). Targets inside iframes are wheeled as on main.

**Decisions made without the user** (DECISIONS.md "#287"):
- The retry follows any wheel that moved nothing, not only one at a kept pointer.
- The map's zoom is recorded, not promised.
- A focused element of any kind counts as taking the wheel.
- The wheel point is jittered.
- Points in a frame are not judged.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit 92289a1d on main's page.py: the 3 behaviour tests in test_wheel_point.py fail with NotClickable('off-screen') (pane, focused field, map); the keep-the-pointer guard passes on main as intended; 740 others pass | pass | `r1-coder/red.txt` |
| Done-when 'on main the same checks fail': full t_abx.py at the tests commit 92289a1d (main's code): exactly the 4 new checks 199-202 FAIL (grid scrollTop 1022, nav 941 with 1 of 3 runs passing only once the nav hit its end, guests 12 -> 1 or 2, zoom 11 -> 0), 198 PASS, 5 not exercised | pass | `r1-coder/integration-red.txt` |
| reproduction on main, real CLI on a throwaway headless Chrome 158 (1200x800): 12 of 12 far acts `off-screen` (grid=499, nav=499, guests 12 -> 6, zoom 11 -> 5) | pass | `r1-coder/repro-main.txt` |
| full unit suite at the fix commit 3c1bbd51: 743 passed | pass | `r1-coder/unit.txt` |
| issue proof (unit, Done-when): test_wheel_point.py at 3c1bbd51, a fake page whose wheel scrolls a side pane under the resting pointer: the click lands; also the focused number field and the map that eats a wheel; 4 passed | pass | `r1-coder/proof-unit.txt` |
| issue proof (integration, Done-when, t_abx checks 199-202 at 3c1bbd51): grid.html, sidenav.html, longform.html, map.html, 3 of 3 runs each: the far click/type exits 0 in one command, the page scrolled, grid=0, nav=0, guests=12 name=Ana; map zoom stayed 11 in 3 of 3 | pass | `r1-coder/integration.txt` |
| full integration run at 3c1bbd51: 202 PASS, 0 FAIL, 5 not exercised (focus checks, screen locked), exit 0 | pass | `r1-coder/integration.txt` |
| tests untouched after the tests commit: `git diff 92289a1d -- abx/tests stealth-check/t_abx.py` is empty | pass | `r1-coder/tests-diff.txt` |
| main vs branch regression: same t_abx.py, both full runs: 205 gating checks, 4 differ (the #287 checks, FAIL on main, PASS on the branch), 0 PASS on main but not on the branch; the headless repro is 12 of 12 ok on the branch (repro-branch.txt) vs 0 of 12 on main | pass | `r1-coder/regression-main-vs-branch.txt` |
| focus and frontmost checks in t_abx.py | not-exercised | screen locked (frontmost com.apple.loginwindow, screen-state.txt); 5 checks reported NOT-EXERCISED in integration-red.txt and integration.txt |
