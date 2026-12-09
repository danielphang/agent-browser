# #288 report: `abx scroll` wheels where `hover` left the pointer, over a pane

## What changed
- `abx hover` saves the point where it left the pointer, as agent state `"hovered"`.
- `abx scroll` wheels from that point with no move while the pointer still rests there on the same document, and only
  when a wheel there scrolls a pane: a scroll container of the page (`SCROLL_BOX_JS`) that does not hold the focused
  element (`OFF_PANE_JS`, fix wave rf1). So `hover <row>` then `scroll` scrolls a list in its own pane, and the map
  beside it sees no wheel.
- Every other scroll is main's: a move to a random point in the viewport's central half, then the wheel there. That
  covers no saved pointer, a click, `type` or `select` since the hover, a page loaded since, a hovered point whose
  wheel would scroll the page itself, a pane holding the focused element, and a point in an iframe.
- Code: `abx/abx/cli.py` (`cmd_hover` +1 line, `cmd_scroll`), `abx/abx/page.py` (`SCROLL_BOX_JS` split out of
  `SCROLLER_JS`, `OFF_PANE_JS`, `Tab.off_pane`). Docs: `DESIGN-abx.md`, `skills/browser/SKILL.md` (scroll command,
  lazy lists), `TELLS.md` C7, the `scroll` help text, `DECISIONS.md`. Tests: `abx/tests/test_move.py` (7 cases),
  three t_abx.py checks, pages `stealth-check/www/panes.html` and `panefield.html`.

## Proof it works
- Done-when, integration Chrome (t_abx.py, 3 fresh loads): list 1500, rows 40, zoom 10, map 0 wheels in each
  (`rf1-coder/integration.txt`, and `r1-coder/integration.txt`). On main's code: list 0, rows 20, map 15-16 wheels
  in each (`r1-coder/integration-red.txt`).
- V288-1 fixed (rf1): after `type 12` into a focused number field, `hover` on it, on the heading above it, or on a
  result above it in the same pane, `scroll down 600` keeps 12, as main does. Integration checks
  "scroll: `type` 12 into a number field (longform.html) …" and "scroll: in a results pane holding a number field
  (panefield.html) …" (`rf1-coder/integration.txt`). Headless, 3 of 3 runs each: branch 12 in every case
  (`rf1-coder/repro-after.txt`), main 12 in every case (`rf1-coder/repro-main.txt`), the r1 code 6/5/6 with the page
  at 0 (`rf1-coder/repro-before.txt`).
- The pane still scrolls after `type` into a field outside it (Search in the top bar): list 600, map 0 wheels, 3 of 3;
  main list 0, map 7 wheels (`rf1-coder/repro-after.txt`, `repro-main.txt` case P3).
- A plain scroll still moves the page: t_abx "scroll command: wheel steps" passes; keys.html with no saved pointer
  scrolls to 2000 on both (`r1-coder/repro-branch.txt`).

## Decisions made without you (DECISIONS.md, "#288" and "#288 rf1")
- **Not the issue's proposed fix.** Wheeling wherever the pointer rests did worse than main, 3 of 3 runs each
  (`r1-coder/after-act-keep-pointer.txt` against `after-act-main.txt`): after a click in a fixed scrolling sidebar,
  `scroll` moved the sidebar; after `type 12` into a number field, `scroll` stepped it to 5 or 6 while abx printed
  `ok`. The pointer is kept only after `hover`.
- **rf1: only over a pane clear of the focused element.** A first rf1 attempt that moved off only when the hovered
  node was inside the focused field still stepped it: the wheel carried the field under the pointer from the heading
  above it (1 of 3) and from a result above it in a pane (2 of 3) (`rf1-coder/repro-firstfix.txt`). A hover over the
  page's own content now keeps nothing, since a wheel there scrolls the page as main's does. Any focused element inside
  the pane counts, so after `type` into a filter box inside the pane the scroll wheels mid-page, as on main.
- A page loaded since the hover counts as no hover. A hovered point in an iframe is not judged: mid-page, as on main.
- The unpushed tests commits were redone before their pushes (r1 twice, rf1 once); every red run is at the pushed
  tests commits cd129630 and 0159e996, and no test line was removed or changed after cd129630
  (`rf1-coder/tests-diff.txt`).

## Unproven or not exercised
- Focus and frontmost checks: not exercised (screen locked, `rf1-coder/screen-state.txt`). This change touches no
  launch or focus code.
- Real sites: none run. Whether a given site's results pane scrolls this way after `hover` is unmeasured.
- A pane at its end chains the wheel to the page, which can carry page content under the pointer. Unmeasured.
- Known flaky t_abx checks seen in these runs, on main's code too: #34's wait-popup check (#149), #164 V1 and RV1's key
  window (#209).

## Checks
### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: unit suite at the tests commit cd129630 on main's code: only test_scroll_after_hover_wheels_where_hover_left_the_pointer fails (main moves the pointer off the hovered row before the wheel); 752 pass, the three mid-page guards among them | pass | `r1-coder/red.txt` |
| the guards catch the issue's proposed fix: test_move.py with keep-pointer-prototype.diff applied: the click and page-loaded-since tests fail, 6 pass | pass | `r1-coder/guard-vs-keep-pointer.txt` |
| Done-when 'on main the pane check fails': full t_abx.py at the tests commit cd129630 on main's code: the panes.html check FAILs 3 of 3 (list 0, rows 20, map 15-16 wheels); its other FAILs are #164 V1, #164 RV1 (key-window flake #209) and #34 (flake #149) | pass | `r1-coder/integration-red.txt` |
| full unit suite at the fix commit 087721ca: 753 passed | pass | `r1-coder/unit.txt` |
| issue proof (integration, Done-when) at 087721ca: panes.html, `hover <Result 3>` then `scroll down 1500`, 3 of 3 fresh loads: list 1500, rows 40, zoom 10, map 0 wheels | pass | `r1-coder/integration.txt` |
| issue proof (Done-when, plain scroll still moves the page): t_abx `scroll command: wheel steps` passes at 087721ca; with no saved pointer, `scroll down 2000` on keys.html gives scrollY=2000 on main and branch | pass | `r1-coder/repro-branch.txt` |
| full integration run at 087721ca: 206 PASS, 1 FAIL, 5 not exercised. The FAIL is #34's wait-popup check, which fails on main's code in integration-red.txt too and is the open flake #149 | pass | `r1-coder/integration.txt` |
| main-vs-branch regression run: of 212 gating t_abx checks, none passes on main and fails on the branch; 3 fail on main and pass on the branch (the pane check, two #209 flakes); #34 fails on both | pass | `r1-coder/regression-main-vs-branch.txt` |
| main-vs-branch, throwaway headless Chrome 158 (1200x800), panes.html, 3 runs each: main list 0, rows 20, map 15 then 31 wheels; branch list 1500 then 3000, rows 40 then 60, map 0 wheels | pass | `r1-coder/repro-branch.txt` |
| main-vs-branch after a click or type (the issue's proposal regressed here, after-act-keep-pointer.txt): sidenav.html click then scroll down 2000 and longform.html type 12 then scroll down 600, 3 runs each: branch output equals main's (nav=0 page=1424; guests=12 page=600) | pass | `r1-coder/after-act-branch.txt` |
| tests untouched after the tests commit: `git diff cd129630 -- abx/tests stealth-check/t_abx.py stealth-check/www/panes.html` is empty | pass | `r1-coder/tests-diff.txt` |
| focus/frontmost checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked (frontmost com.apple.loginwindow, screen-state.txt): t_abx records them NOT-EXERCISED. The change touches no launch or focus code |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-288-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, restore after new-tab click x3)"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD 5e2df86e (cd abx && uv run pytest -q): 753 passed | pass | `r1-verifier/unit.txt` |
| issue proof, unit: the new test_move.py tests on main 9ca14741's cli.py: test_scroll_after_hover_wheels_where_hover_left_the_pointer fails (red), the other 7 pass | pass | `r1-verifier/red-main-code.txt` |
| tests-untouched: no change to abx/tests, t_abx.py or panes.html after tests commit cd129630; the tests commit itself only adds lines (82+22+30, 0 removed), so no DECISIONS.md ruling is needed | pass | `r1-verifier/tests-untouched.txt` |
| integration run on branch HEAD 5e2df86e (205 PASS, 2 FAIL, 5 not exercised): both FAILs are the known flakes #209 (#164 V1, keys open with the previous check's keyup 'latefield') and #149 (#34 wait popup), each failing on main's code too in other runs | pass | `r1-verifier/integration.txt` |
| issue proof, integration: t_abx.py pane check passes on the branch 3 of 3 (list 1500, rows 40, zoom 10, mapwheels 0) and fails on main's code 3 of 3 (list 0, rows 20, mapwheels 15-16); `scroll command: wheel steps` passes on both | pass | `r1-verifier/integration.txt` |
| issue proof, headless repro (Chrome 9389, local pages): A hover Result 3 then scroll down 1500 twice: branch list 1500/3000, rows 40/60, mapwheels 0, 3 of 3; main list 0, mapwheels 15-32. B hover, text, snapshot, scroll: branch scrolls the list 3 of 3. F no saved pointer, keys.html scroll down 2000: scrollY=2000 on both | pass | `r1-verifier/vrepro-branch.txt` |
| main-vs-branch regression, integration (212 gating checks, same names and order): the only checks PASS on main and FAIL on branch are the #209 and #149 flakes; across 6 runs each fails on both codes (main code: #34 2/3, #164V1 1/3; branch: #34 2/3, #164V1 2/3) | pass | `r1-verifier/regression-main-vs-branch.txt` |
| main-vs-branch regression, headless repro cases C (hover, click Result 5, scroll) and D (hover, open again, scroll): branch gives main's output (list 0, mapwheels 15-16), 3 of 3 each | pass | `r1-verifier/vrepro-main.txt` |
| focus/frontmost checks (launch restore, no focus steal, restore after new-tab click x3) | not-exercised | screen locked: frontmost is com.apple.loginwindow (screen-state.txt, screen-state-main.txt); t_abx.py reports them NOT-EXERCISED on both runs |

Findings:
- **V288-1** (blocking) `type <Guests> 12` into longform.html's number field (it keeps focus), then `hover <Guests>`, then `scroll down 600`: the branch wheels over the focused number field, which Chrome steps on each wheel, so Guests becomes 5 or 6 and the page stays at 0, while abx prints ok, 3 of 3 runs. Main moves the pointer mid-page first: Guests stays 12 and the page scrolls 600, 3 of 3. This is the same hazard DECISIONS.md #288 used to reject the issue's keep-pointer proposal, reached through hover instead of type. An agent that submits the form afterwards sends a wrong value it never typed. — vrepro-branch.txt lines 59-72, 126-139, 193-206 (guests=6/5/5 page=0, every exit 0) against vrepro-main.txt lines 69, 136, 203 (guests=12 page=600); script vrepro.sh case E

### rf1-coder — coder (fix wave after verify r1; folder rf1-coder) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (fix wave after verify r1; folder rf1-coder)", "failed_checks": [], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, restore after new-tab click x3)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: test_move.py with the new parametrized case (page, focused, frame) on the r1 code 862c8680: those 3 fail on `assert moves` (scroll sent no mouseMoved, it wheeled where the hover left the pointer), 8 pass | pass | `rf1-coder/red-unit.txt` |
| full unit suite with the fix (code as committed in eb635041): 756 passed | pass | `rf1-coder/unit.txt` |
| full unit suite at 85779abf (the docs commit: abx/abx differs from eb635041 only by OFF_PANE_JS's comment): 756 passed | pass | `rf1-coder/unit-head.txt` |
| full integration run at eb635041 (screen locked): 209 PASS, 0 FAIL, 5 not exercised (the focus/frontmost checks), exit 0 | pass | `rf1-coder/integration.txt` |
| issue proof (Done-when) at eb635041: t_abx panes.html check, `hover <Result 3>` then `scroll down 1500`, 3 of 3 fresh loads: list 1500, rows 40, zoom 10, map 0 wheels; `scroll command: wheel steps` passes | pass | `rf1-coder/integration.txt` |
| V288-1 fixed, integration at eb635041: longform.html `type 12`, `hover` Guests or the heading above it, `scroll down 600`: 12 kept and page 600 in 6 of 6; panefield.html `type 12` into Guests in the pane, `hover` Result 3, scroll: 12 kept 3 of 3; `type x` into Search outside the pane, same hover and scroll: list 600, map 0 wheels 3 of 3 | pass | `rf1-coder/integration.txt` |
| main-vs-branch regression, integration: of 212 gating checks in both runs (main 9ca14741 code from the r1 verifier, branch eb635041), none passes on main and not on the branch; the pane check fails on main and passes here; the 2 checks added in this wave pass | pass | `rf1-coder/regression-main-vs-branch.txt` |
| main-vs-branch, headless Chrome 158 1200x800, repro.sh cases A, E, G, P1, P2, P3, H, X, 3 runs each: the branch keeps 12 wherever main does (E, G, P1, P2), scrolls the pane where main zooms the map (A list 1500 against 0; P3 list 600, map 0 against list 0, map 7), and in an iframe takes main's mid-page move (H, X) | pass | `rf1-coder/repro-after.txt` |
| tests untouched after the tests commit cd129630: `git log -p --first-parent --no-merges cd129630..eb635041 -- abx/tests stealth-check/t_abx.py stealth-check/www`: 0 removed or changed lines, 93 added (0159e996), so no DECISIONS.md ruling is needed | pass | `rf1-coder/tests-diff.txt` |
| focus/frontmost checks (launch restore, no focus steal, restore after new-tab click x3) | not-exercised | screen locked: frontmost com.apple.loginwindow (screen-state.txt); t_abx.py reports them NOT-EXERCISED. The change touches no launch or focus code |
