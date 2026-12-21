# #327 report: a plain `abx scroll` wheels from a point where the page itself scrolls

## What changed
- `abx scroll` with no kept hover point used to move to a random point in the viewport's central half and wheel there.
  `Tab.page_wheel_point` (`abx/abx/page.py`) keeps that point when a wheel there scrolls the page itself, else takes
  the first such point of a jittered 5x5 grid over the viewport. A point passes when the focused element's box is
  outside the part of its column that the wheel carries under it, and `_wheel_point` (#287) finds the page's own
  content, in this frame and outside a focused element, at the point and along that column at most 40 px apart.
- `PAGE_ROOM_JS` reports no room on a page a wheel cannot scroll that way: no room left, overflow hidden or clip on the
  viewport, or a `:modal` or `[aria-modal=true]` element on screen. The central point then stands, as before.
- `Run.cmd_scroll` (`abx/abx/cli.py`) calls `page_wheel_point` where it called `human.initial_pointer`. The hover path
  (#288) is unchanged.
- Tests: four cases in `abx/tests/test_move.py` on a fake page that scrolls; t_abx.py checks 278 and 279 on the new
  pages `stealth-check/www/bigpanel.html` and `midfield.html`.
- Docs: `skills/browser/SKILL.md` (the `scroll` command, the lazy-list recipe), `DESIGN-abx.md`, `TELLS.md` C7,
  `DECISIONS.md`.

## Proof it works
- Panel at the top of a long page (bigpanel.html), `scroll down 3000`, 3 fresh loads: main gives panel=3000 page=0
  each time, in the integration Chrome (`r1-coder/integration-red.txt`) and headless (`r1-coder/repro-main.txt`). The
  branch gives page=3000 panel=0 each time (`r1-coder/integration.txt`, `integration-subset.txt`, `repro-branch.txt`).
- Focused number field mid-page (midfield.html), `type 12` then `scroll down 600`, 3 fresh loads: main steps the
  field to 5, 9 and 10 in the integration Chrome and to 5, 8 and 7 headless. The branch keeps 12 and scrolls the page
  600 px each time.
- Unit: the two symptom tests fail at the tests commit edb991b6 (`r1-coder/red.txt`); the suite passes at the head,
  1051 tests (`r1-coder/unit.txt`).
- Nothing does worse than on main. The full t_abx.py run has 0 FAIL, and every one of main's 278 checks is on the
  branch (`r1-coder/regression-main-vs-branch.txt`). A page that does not scroll itself (panes.html) and three modal
  pages wheel as on main (`repro-branch.txt` case A, `repro-modal-branch.txt`).
- Cost: one hit-test sample takes 0.7-1.4 ms (`r1-coder/latency.txt`); `scroll down 600` took 1.4-2.1 s on main and
  on the branch (`r1-coder/timing.txt`).

## Unproven or not exercised
- The screen was locked for every integration run, so the focus and frontmost checks are not exercised
  (`r1-coder/screen-state.txt`). The change sends the same input kinds as before: one pointer move, then the wheel.
- A scroll box above or below the viewport that a long wheel carries under the pointer is not hit-tested. An
  out-of-process iframe is judged as page content, as for far acts (#287). A modal-like overlay with no
  `aria-modal` over a page that does not hold its scroll is judged as page content. All unmeasured.

## Decisions made without you
Recorded in `DECISIONS.md` under "#327: a plain `scroll` wheels from a point where the page itself scrolls": the
central point first, the focused element judged by its box, samples 40 px apart, the gate for pages a wheel cannot
scroll (found on the modal probes), and the tests commit rewritten twice before any push (a taller fixture field;
check numbers after a rebase onto main ea107988).

## Checks
### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks (launch, focus steal, new-tab focus restore, tabs, prerender)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at the head c744b9eb: 1051 passed | pass | `r1-coder/unit.txt` |
| red at the tests commit edb991b6: only the two symptom tests fail (2 failed, 1049 passed) | pass | `r1-coder/red.txt` |
| tests untouched since the tests commit: git diff edb991b6 -- abx/tests stealth-check/t_abx.py is empty; the tests commit adds lines only | pass | `r1-coder/tests-diff.txt` |
| integration run, lane A, full t_abx.py at 5c427f2d (same abx/ tree and pages as the head, same-tree.txt): 273 PASS, 0 FAIL, 12 not exercised (locked screen), exit 0 | pass | `r1-coder/integration.txt` |
| integration subset at the head: main's 4 slider checks and #327's 2 checks, 6 PASS | pass | `r1-coder/integration-subset.txt` |
| issue's proof, integration Chrome, red: on main's code the two new checks (numbered 274 and 275 before the rebase) fail 3 of 3 (panel=3000 page=0; the field 5, 9, 10); at the branch they pass 3 of 3 in integration.txt and integration-subset.txt | pass | `r1-coder/integration-red.txt` |
| issue's proof, headless 1200x800: bigpanel page=3000 panel=0 and midfield 12/600, 3 of 3 each, where main gave panel=3000 page=0 and 5 to 8 | pass | `r1-coder/repro-branch.txt` |
| main-vs-branch regression: all 278 of main's t_abx checks are on the branch; none FAIL on the branch (274 PASS, 4 not exercised on the locked screen); scroll and modal probes match or beat main | pass | `r1-coder/regression-main-vs-branch.txt` |
| focus and frontmost checks (launch, focus steal, new-tab focus restore, tabs, prerender) | not-exercised | screen locked (com.apple.loginwindow) for every integration run: screen-state.txt, screen-state-subset.txt |
