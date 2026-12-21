# #327 report: a plain `abx scroll` wheels from a point where the page itself scrolls

## What changed
- `abx scroll` with no kept hover point used to move to a random point in the viewport's central half and wheel there.
  `Tab.page_wheel_point` (`abx/abx/page.py`) keeps that point when a wheel there scrolls the page itself, else takes
  the first such point of a jittered 5x5 grid over the viewport. A point passes when the focused element's box is
  outside the part of its column that the wheel carries under it, and the hit test (`WHEEL_JS`, #287, with no target)
  finds the page's own content at the point: in this frame, outside a focused element and in no `position:fixed` box.
  Along that column, at most 40 px apart, it must find the page's content or a fixed box, which the page does not
  carry under the pointer.
- `WHEEL_JS` judges a pseudo-element that the hit test returns (a `::before` box, a dialog's `::backdrop`) as its
  element. Before, it threw on one.
- `PAGE_ROOM_JS` reports no room on a page a wheel cannot scroll that way: no room left, overflow hidden or clip on the
  viewport, or no `document.scrollingElement` (quirks mode). The central point then stands, as before.
- `Run.cmd_scroll` (`abx/abx/cli.py`) calls `page_wheel_point` where it called `human.initial_pointer`. The hover path
  (#288) is unchanged.
- Tests: four cases in `abx/tests/test_move.py` on a fake page that scrolls. t_abx.py checks 278 and 279 on the new
  pages `stealth-check/www/bigpanel.html` and `midfield.html`. Checks 280 and 281, added after the first verifier
  round, on `overlaid.html` (a modal over the page, six variants), `quirks.html`, `pseudo.html` and `dockpanel.html`.
- Docs: `skills/browser/SKILL.md` (the `scroll` command, the lazy-list recipe), `DESIGN-abx.md`, `TELLS.md` C7,
  `DECISIONS.md`.

## Proof it works
- Panel at the top of a long page (bigpanel.html), `scroll down 3000`, 3 fresh loads: main gives panel=3000 page=0
  each time, in the integration Chrome (`r1-coder/integration-red.txt`) and headless (`rf1-coder/repro-main.txt`). The
  branch gives page=3000 panel=0 each time (`rf1-coder/integration.txt`, `integration-subset.txt`, `repro-branch.txt`).
- Focused number field mid-page (midfield.html), `type 12` then `scroll down 600`, 3 fresh loads: main steps the
  field (to 7, 6 and 6 headless, `rf1-coder/repro-main.txt`). The branch keeps 12 and scrolls the page 600 px each time.
- The first verifier round found four layouts where the branch did worse than main and one where it paid about 0.5 s
  for nothing (`r1-verifier/verdict.json`). After the fix wave, 13 layouts, 3 runs each, end as on main or better:
  modals in the page and in shadow roots, a quirks page, a `::before` box under the central half, a fixed dock, and
  the r1 coder's modal pages (`rf1-coder/compare.txt`). On the fixed dock page a scroll makes 6 to 14 hit tests, down
  from 206 to 218 (`rf1-coder/count-hits.txt`).
- Unit: 1051 tests pass at the fix (`rf1-coder/unit.txt`). t_abx.py: 279 PASS, 0 FAIL at ea42db28, and every one of
  main's 278 checks is on the branch with none failing (`rf1-coder/integration.txt`,
  `regression-main-vs-branch.txt`). The fix wave's two checks fail at the code before it (`integration-red.txt`).

## Unproven or not exercised
- The screen was locked for every integration run, so the focus and frontmost checks are not exercised
  (`rf1-coder/screen-state.txt`). The change sends the same input kinds as before: one pointer move, then the wheel
  (`rf1-coder/tells.txt`).
- A scroll box above or below the viewport that a long wheel carries under the pointer is not hit-tested. An
  out-of-process iframe is judged as page content, as for far acts (#287). An `aria-modal` dialog in no fixed box over
  a page with no scroll lock is judged as page content. All unmeasured.
- Main already throws on a pseudo-element hit in a click's cover test: `click` on a button filled by its own
  `::before` exits 1 (`rf1-coder/pseudo-other-main.txt`, open issue #124). This branch leaves that path as it is.

## Decisions made without you
Recorded in `DECISIONS.md` under the two #327 sections. Round 1: the central point first, the focused element judged
by its box, samples 40 px apart, the gate for pages a wheel cannot scroll, and the tests commit rewritten twice before
any push. Fix wave: the modal query replaced by the fixed-box test, no room on a page with no `scrollingElement`, and
the `WHEEL_JS` change that also stops main's far clicks from throwing on a `::before` hit
(`rf1-coder/farclick-main.txt`, `farclick-branch.txt`).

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

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": ["main-vs-branch regression run, same pages, Chrome and profile, 3 runs per case: the branch does worse than main on 4 of 9 cases (quirks.html and shadowmodal.html?dialog exit 1 where main scrolls; shadowmodal.html?aria and overlay.html scroll the page behind where main scrolls the modal); equal on longform, panes, footpanel, tall.png, long.txt, doc.pdf and the coder's three light-DOM modal pages"], "not_exercised": ["focus and frontmost checks (launch, focus steal, new-tab focus restore, tabs, prerender)"], "blocking": 4, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at the head b31ff1a4: 1051 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration run, lane A (9335/8771), full t_abx.py at the head b31ff1a4: 277 PASS, 0 FAIL, 12 not exercised (locked screen), exit 0; #327's two checks PASS 3 of 3 runs each; probe: no scroll without wheel (C7/C11) PASS | pass | `r1-verifier/integration.txt` |
| tests untouched: git diff edb991b6 HEAD -- abx/tests stealth-check/t_abx.py is empty, and the tests commit removes or changes 0 lines against main ea107988 (94 + 35 lines added), so no DECISIONS.md ruling is due | pass | `r1-verifier/tests-diff.txt` |
| issue's proof, headless Chrome 159 (1185x713 viewport), 3 fresh loads each: bigpanel.html `scroll down 3000` gives panel=0 page=3000 on the branch (main: panel=3000 page=0); midfield.html `type 12` then `scroll down 600` gives guests=12 page=600 on the branch (main: guests 7, 6, 6 and page 276, 0, 89) | pass | `r1-verifier/repro-branch.txt` |
| main-vs-branch regression run, same pages, Chrome and profile, 3 runs per case: the branch does worse than main on 4 of 9 cases (quirks.html and shadowmodal.html?dialog exit 1 where main scrolls; shadowmodal.html?aria and overlay.html scroll the page behind where main scrolls the modal); equal on longform, panes, footpanel, tall.png, long.txt, doc.pdf and the coder's three light-DOM modal pages | fail | `r1-verifier/repro-branch.txt` |
| focus and frontmost checks (launch, focus steal, new-tab focus restore, tabs, prerender) | not-exercised | screen locked (com.apple.loginwindow) for the integration run: screen-state.txt; the 12 NOT-EXERCISED lines in integration.txt |

Findings:
- **V327-1** (blocking) On a quirks-mode page (no doctype) with html,body{overflow-x:hidden}, document.scrollingElement is null, PAGE_ROOM_JS throws, and a plain `abx scroll down 600` exits 1 with `error: CDPError: TypeError: Cannot read properties of null (reading 'scrollTop')`, 3 of 3 runs. Main scrolls the page 600 px, exit 0, 3 of 3. Every plain scroll fails on such a page (Severity a: main does better). — repro-main.txt and repro-branch.txt, case `== Q quirks` (page=600 scrollingElement=null mode=BackCompat on main; exit=1 and page=0 on the branch); page www-extra/quirks.html
- **V327-2** (blocking) With a <dialog> opened by showModal() inside an open shadow root, the `:modal` gate does not see it (querySelectorAll does not enter shadow roots). The central point is over the dialog, which scrolls, so the search goes on to grid points over the dialog's ::backdrop. DOM.getNodeForLocation returns the ::backdrop pseudo-element, DOM.resolveNode gives a CSSPseudoElement with no getRootNode, WHEEL_JS throws, and `abx scroll down 600` exits 1 with `error: CDPError: TypeError: this.getRootNode is not a function`, 3 of 3. Main scrolls the dialog 600 px, 3 of 3 (Severity a). — repro-main.txt and repro-branch.txt, case `== SD shadowmodal?dialog` (main modal=600; branch exit=1 modal=0); diag-backdrop.txt (hits at x=60 and x=1140: nodeName=::backdrop, className=CSSPseudoElement, typeof getRootNode undefined); page www-extra/shadowmodal.html?dialog
- **V327-3** (blocking) This is the coder's own modal.html case (aria-modal dialog, no scroll lock), which DECISIONS.md says the gate fixed, with the dialog inside an open shadow root as web-component libraries build it. The gate does not see it, so the branch wheels from a grid point over the overlay and scrolls the page behind 600 px with the dialog at 0, 3 of 3, exit 0. Main scrolls the dialog 600 px, 3 of 3 (Severity a). abx reports ok while the visible dialog did not move. — repro-main.txt and repro-branch.txt, case `== SA shadowmodal?aria` (main modal=600 page=0; branch modal=0 page=600, pointer x 1015-1078 of 1185); page www-extra/shadowmodal.html?aria
- **V327-4** (blocking) An overlay modal with no role=dialog or aria-modal and no scroll lock (coder's modal.html with those attributes removed). The branch scrolls the page behind 600 px and leaves the dialog at 0, 3 of 3, exit 0. Main scrolls the dialog 600 px, 3 of 3. DECISIONS.md and REPORT.md list this layout as an unmeasured residual. Measured here, main does better (Severity a), on the same grounds the coder used to gate the aria-modal version (repro-modal-prototype.txt). — repro-main.txt and repro-branch.txt, case `== O overlay` (main modal=600 page=0; branch modal=0 page=600, pointer x 1044-1122 of 1185); page www-extra/overlay.html
- **V327-5** (should-fix) The column model treats every on-screen box below the point as content the page carries under the pointer, but a position:fixed box stays put. On footpanel.html (a fixed dock that scrolls, over the bottom 16% of the viewport) every candidate's column reaches the dock, all 26 candidates fail, and the search falls back to main's point after about 209 hit-test samples (computed from the code's path list with the measured viewport). The plain `scroll down 600` took 2.13-2.38 s on the branch against 1.59-1.84 s on main (3 runs each, uv startup included on both sides). About 0.5 s more over about 209 samples gives about 2.4 ms per sample (inferred), against the coder's measured 0.7-1.4 ms in-process. Outcome equal to main (dock=0 page=600). Inferred, not reproduced: on a page with such a dock and a bigpanel-like panel, the #327 fix would never apply. — repro-main.txt and repro-branch.txt, case `== K footpanel` (time= lines); count-samples.txt and count_samples.py (203-220 samples per scroll, 0 passing paths); diag-viewport.txt (viewport 1185x713, dock top 597.9, WHEEL_JS answers the dock's rect at (586,700)); page www-extra/footpanel.html

### rf1-coder — coder (fix wave after verify r1; folder rf1-coder) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (fix wave after verify r1; folder rf1-coder)", "failed_checks": [], "not_exercised": ["focus and frontmost checks (launch, focus steal, new-tab focus restore, tabs, prerender)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at the fix (b6d1c9a1 + the fix, committed unchanged as ea42db28): 1051 passed, exit 0 | pass | `rf1-coder/unit.txt` |
| red before the fix: the two t_abx checks this wave adds (280, 281) fail at 5842846b, 0 of 2 pass: four overlaid.html variants scroll the page or exit 1, quirks.html and pseudo.html exit 1, dockpanel.html gives panel=3000 page=0 | pass | `rf1-coder/integration-red.txt` |
| full integration t_abx.py at ea42db28, lane A (9335/8771), screen locked: 279 PASS, 0 FAIL, 12 not exercised, exit 0; checks 278 to 281 (#327) PASS; probe: no scroll without wheel (C7/C11) PASS | pass | `rf1-coder/integration.txt` |
| issue proof (Done-when): bigpanel.html page=3000 panel=0 and midfield.html guests=12 page=600, 3 of 3 each, in the full run, the subset run and headless (main: panel=3000 page=0; guests 7, 6, 6) | pass | `rf1-coder/integration-subset.txt` |
| verifier findings on their own reproductions, headless Chrome 159, 3 fresh loads each: quirks.html page=600 exit 0 (V327-1), shadowmodal.html?dialog modal=600 exit 0 (V327-2), shadowmodal.html?aria modal=600 (V327-3), overlay.html modal=600 (V327-4), footpanel.html page=600 with 6 to 14 hit tests per scroll against 206 to 218 at 5842846b (V327-5, count-hits.txt) | pass | `rf1-coder/compare.txt` |
| main vs branch, headless, the same Chrome, pages and profile, 13 layouts x 3 runs (the verifier's 9, the r1 coder's 3 modal pages, pseudo.html): the branch ends as main or better in every run, better on bigpanel.html and midfield.html; scroll wall times overlap main's | pass | `rf1-coder/compare.txt` |
| main vs branch, integration: all 278 of main's t_abx checks are on the branch; on the branch 274 PASS and 4 not exercised (locked screen), none FAIL; main's code passes check 280 and fails 281 (integration-main.txt) | pass | `rf1-coder/regression-main-vs-branch.txt` |
| tests untouched: git diff b6d1c9a1 HEAD -- abx/tests stealth-check/t_abx.py is empty; since the issue's tests commit edb991b6 t_abx.py gains 38 lines and loses 0, abx/tests is unchanged; no ruling due | pass | `rf1-coder/tests-diff.txt` |
| no new automation tell: the diff against main adds no CDP method name and no input event; test_allowlist.py passes in the unit suite; the probe counts no scroll without a wheel | pass | `rf1-coder/tells.txt` |
| focus and frontmost checks (launch, focus steal, new-tab focus restore, tabs, prerender) | not-exercised | screen locked (com.apple.loginwindow) for every integration run: screen-state.txt, screen-state-red.txt, screen-state-subset.txt, screen-state-main.txt; the 12 NOT-EXERCISED lines in integration.txt |
