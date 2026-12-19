# #288 report: `abx scroll` wheels where `hover` left the pointer, over a pane

## What changed
- `abx hover` saves the point where it left the pointer, as agent state `"hovered"`.
- `abx scroll` wheels from that point with no move while the pointer still rests there on the same document, and only
  when a wheel there scrolls a pane: a scroll container of the page (`SCROLL_BOX_JS`) that holds no focused number
  field (`OFF_PANE_JS`; fix waves rf1 and rf2). So `hover <row>` then `scroll` scrolls a list in its own pane, and the
  map beside it sees no wheel, also after a result in that pane was clicked.
- Every other scroll is main's: a move to a random point in the viewport's central half, then the wheel there. That
  covers no saved pointer, a click, `type` or `select` since the hover, a page loaded since, a hovered point whose
  wheel would scroll the page itself, a pane holding a focused number field, and a point in an iframe.
- Code: `abx/abx/cli.py` (`cmd_hover` +1 line, `cmd_scroll`), `abx/abx/page.py` (`SCROLL_BOX_JS` split out of
  `SCROLLER_JS`, `OFF_PANE_JS`, `Tab.off_pane`). Docs: `DESIGN-abx.md`, `skills/browser/SKILL.md` (scroll command,
  lazy lists), `TELLS.md` C7, the `scroll` help text, `DECISIONS.md`. Tests: `abx/tests/test_move.py` (7 cases),
  four t_abx.py checks, pages `stealth-check/www/panes.html` and `panefield.html`.
- Review fix R288-1 (rvf1): both `SKILL.md` places now say that a list inside an iframe gets main's mid-page
  wheel, and the lazy-list recipe tells the agent to say such a list may be incomplete when its count stops growing.

## Proof it works
- Done-when, integration Chrome (t_abx.py, 3 fresh loads): list 1500, rows 40, zoom 10, map 0 wheels in each
  (`rf2-coder/integration.txt`, and the earlier rounds' `integration.txt`). On main's code: list 0, rows 20, map 15-16
  wheels in each (`r1-coder/integration-red.txt`).
- V288-1 fixed (rf1): after `type 12` into a focused number field, `hover` on it, on the heading above it, or on a
  result above it in the same pane, `scroll down 600` keeps 12, as main does. Integration checks
  "scroll: `type` 12 into a number field (longform.html) …" and "scroll: in a results pane holding a number field
  (panefield.html) …" (`rf2-coder/integration.txt`). Headless, 3 of 3 runs each: 12 in every case on the branch
  (`rf2-coder/repro-after.txt`) and on main (`rf2-coder/repro-main.txt`).
- V288-2 fixed (rf2): `click <Result 5>` (the snapshot then shows it focused), `hover <Result 3>`, `scroll down 1500`
  scrolls the list: list 1500, rows 40, map 0 wheels, 3 of 3, in the integration Chrome (`rf2-coder/green-it-subset.txt`,
  `integration.txt`) and headless (`repro-after.txt` case K). Before: list 0, rows 20, map 15-16 wheels, 3 of 3
  (`red-it-subset.txt`, `repro-before.txt`); main the same (`repro-main.txt`).
- Why only a number field counts: one wheel over each focused kind in Chrome 158 steps a number field (12 to 11) and
  scrolls the pane for every other kind tried, date, time, range, select, button, link, text, textarea and
  `div[tabindex]` among them (`rf2-coder/wheel-kinds.txt`).
- The pane still scrolls after `type` into a field outside it (Search in the top bar): list 600, map 0 wheels, 3 of 3;
  main list 0, map 6-7 wheels (`rf2-coder/repro-after.txt`, `repro-main.txt` case P3).
- A plain scroll still moves the page: t_abx "scroll command: wheel steps" passes; keys.html with no saved pointer
  scrolls to 2000 on both (`rf2-coder/repro-after.txt`, `repro-main.txt` case F).

## Decisions made without you (DECISIONS.md, "#288", "#288 rf1" and "#288 rf2")
- **Not the issue's proposed fix.** Wheeling wherever the pointer rests did worse than main, 3 of 3 runs each
  (`r1-coder/after-act-keep-pointer.txt` against `after-act-main.txt`): after a click in a fixed scrolling sidebar,
  `scroll` moved the sidebar; after `type 12` into a number field, `scroll` stepped it to 5 or 6 while abx printed
  `ok`. The pointer is kept only after `hover`.
- **rf1: only over a pane.** A hover over the page's own content keeps nothing, since a wheel there scrolls the page
  as main's does and can carry a focused number field under the pointer (`rf1-coder/repro-firstfix.txt`).
- **rf2: only a focused number field in the pane counts.** rf1 counted any focused element, so a clicked result
  button turned the feature off (V288-2). Of the kinds measured, only a number field takes the wheel. Residual,
  unmeasured: a page script that handles the wheel only while its own control has focus. #287's `WHEEL_JS` keeps
  its broader rule, where it costs only a pointer move.
- A page loaded since the hover counts as no hover. A hovered point in an iframe is not judged: mid-page, as on main.
- The unpushed tests commits were redone before their pushes (r1 twice, rf1 once). Every red run is at a pushed tests
  commit (cd129630, 0159e996, cb350365). No test line was removed or changed after cd129630 (`rf2-coder/tests-diff.txt`).

## Verify, review and merge
- Verifier r3 (narrowed, on d60740b6): integration 210 PASS, 0 FAIL, 5 not exercised (screen locked); the four #288
  checks pass 3 of 3 each; against main's code, 0 gating checks pass on main and fail here, and the panes check goes
  FAIL to PASS (`r3-verifier/integration.txt`, `regression-main-vs-branch.txt`).
- Review r1: pass-with-fixes. R288-1 (should-fix): SKILL.md recommended hover-then-scroll for any pane, but a list
  inside an iframe gets main's mid-page wheel. Fixed in bbd5824a (rvf1): both SKILL.md places state the exception.
  The rvf1 verifier confirmed the text against the code and the frame repros; unit 756 passed.
- Review r2 read the final code (8e682fe8): pass, two nits. Only evidence commits follow it, and code, tests and pages
  are identical to the r3-verified head (`r1-gatekeeper/spot-check.txt`).
- Gatekeeper: every gate in `r1-gatekeeper/gates.txt`; the last verifier and reviewer pass with no blocking finding and
  no failed check. Test lines since the tests commit cd129630: 91 added, 0 removed or changed, no merges
  (`r1-gatekeeper/tests-untouched.txt`), so nothing needs a ruling. `git merge origin/main` was already up to date at
  9ca14741; the unit suite passes, 756 (`r1-gatekeeper/rebased-tests.txt`).

## Deferred
- #326 (Follow-up to #288): R288-2 (the unit fake answers OFF_PANE_JS with `None`), R2-288-2 (CONTRACT.md:10 wording,
  main too), RVF288-1 (a cross-site iframe inside a scrolling pane keeps the hovered point; read from code, harmless
  direction). Recorded in DECISIONS.md, "#288 merged with open nits deferred to #326".
- #327: a plain `scroll` (no hover) still wheels at a random mid-page point. The issue's "Inner panel" symptom (a large
  inner overflow panel takes two thirds of the wheel) and a focused number field mid-page are outside this PR's
  Done-when and unchanged from main.
- R2-288-1 (the PR body linked an older REPORT.md) is fixed by the PR body written at merge.

## Unproven or not exercised
- Focus and frontmost checks: not exercised in any round (screen locked, `r3-verifier/screen-state.txt`). The diff
  touches no chrome.py launch or focus code and no cli.py flow around `restore_front`.
- Integration, Done-when and main-vs-branch runs were not repeated after bbd5824a, which changed SKILL.md prose only.
- Real sites: none run. Whether a given site's results pane scrolls this way after `hover` is unmeasured.
- A pane at its end chains the wheel to the page, which can carry page content under the pointer. Unmeasured.
- `wheel-kinds.txt` is headless Chrome 158 only; the number-field checks in t_abx.py run headed.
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

### r2-verifier — verifier (narrowed: V288-1 fix wave rf1, regression run, the fix wave's own diff) round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-288-verify", "round": 2, "role": "verifier (narrowed: V288-1 fix wave rf1, regression run, the fix wave's own diff)", "failed_checks": [], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, restore after new-tab click x3)"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD 07a60246 (cd abx && uv run pytest -q): 756 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| tests-untouched: git log -p --first-parent --no-merges cd129630..HEAD -- abx/tests stealth-check/t_abx.py stealth-check/www: one commit (0159e996), 0 removed or changed lines, only additions; the tests commit cd129630 itself removes 0 lines; no merge commits on the branch. No DECISIONS.md ruling needed | pass | `r2-verifier/tests-untouched.txt` |
| integration run on branch HEAD 07a60246 (t_abx.py, port 9335, screen locked): 209 PASS, 0 FAIL, 5 not exercised, exit 0 | pass | `r2-verifier/integration.txt` |
| issue proof (Done-when), integration: panes.html `hover <Result 3>` then `scroll down 1500`, 3 of 3 fresh loads: list 1500, rows 40, zoom 10, mapwheels 0; `scroll command: wheel steps` passes (plain scroll moves the page) | pass | `r2-verifier/integration.txt` |
| issue proof (Done-when), headless Chrome 9391, my own script: case A hover Result 3 then scroll down 1500 twice: branch list 1500/3000, rows 40/60, mapwheels 0, 3 of 3; main list 0, mapwheels 15-16 then 31-32, 3 of 3. Case F (no saved pointer, keys.html, scroll down 2000): scrollY=2000 on both | pass | `r2-verifier/vrepro-branch.txt` |
| V288-1 fixed: headless cases E (type 12 into Guests, hover Guests, scroll 600), G (hover the heading above it), P1 (panefield.html, hover Result 3 above the focused field), P2 (hover the field in the pane): the branch keeps guests=12 in 12 of 12 runs and scrolls the page 600 in E and G, exactly as main (12 of 12); every exit 0. Integration checks for the same sequences (ALL_CHECKS[208], [209]) pass | pass | `r2-verifier/vrepro-branch.txt` |
| main-vs-branch regression, integration: of 212 gating checks run on both (main 9ca14741 code from the r1 verifier run, branch 07a60246 this round), none passes on main and not on the branch; the #288 pane check goes FAIL -> PASS; the 2 checks added in rf1 pass. origin/main is still 9ca14741, the merge base | pass | `r2-verifier/regression-main-vs-branch.txt` |
| main-vs-branch regression, headless (same script, main 9ca14741 abx via git archive): in every case (A, E, G, P1, P2, P3, K, F; 3 runs each) the branch's end state equals main's or improves it (A: list scrolls, map 0 wheels; P3: list 600, map 0 against list 0, map 6-7) | pass | `r2-verifier/vrepro-main.txt` |
| focus/frontmost checks (launch restore, no focus steal, restore after new-tab click x3) | not-exercised | screen locked: frontmost com.apple.loginwindow (screen-state.txt); t_abx.py reports them NOT-EXERCISED. The fix wave touches no launch or focus code |

Findings:
- **V288-2** (should-fix) The rf1 rule 'any focused element inside the pane counts' also fires on a result button the agent clicked: Chrome focuses a clicked <button>. On panes.html, `click <Result 5>` (snapshot then shows it `(focused)`), `hover <Result 3>`, `scroll down 1500` wheels mid-page as on main: list 0, rows 20, map zoomed -5/-6 with 15-16 wheels, every exit 0, 3 of 3 runs. Click a result, then scroll the list for more is the common flow on a list-beside-a-map page, so after any click in the pane the feature is off and the map is zoomed. Not a regression (main gives the same, vrepro-main.txt case K) and the Done-when flow (no prior click) holds. SKILL.md tells agents only 'If a field inside that pane has focus, it wheels mid-page', so an agent that clicked a result is not told why its hover-then-scroll zoomed the map. DECISIONS.md #288 rf1 weighed only a focused filter box inside the pane, not a clicked result. — vrepro-branch.txt lines 89-103, 189-203, 289-303 (case K: focused button Result 5, list=0 zoom=-5/-6 mapwheels=15/16); vrepro-main.txt case K (same end state); script vrepro.sh

### rf2-coder — coder (fix wave after verify r2; folder rf2-coder) round 3

gate: `{"gate": "pass", "stage": "06-code", "round": 3, "role": "coder (fix wave after verify r2; folder rf2-coder)", "failed_checks": [], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, restore after new-tab click x3)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V288-2 reproduced before the fix, headless Chrome 158 on 9397 (repro.sh = r2-verifier/vrepro.sh with this lane's ports), HEAD 65ff853f: case K (click Result 5, which the snapshot shows focused; hover Result 3; scroll down 1500): list 0, rows 20, zoom -5/-6, map 15-16 wheels, every exit 0, 3 of 3 | pass | `rf2-coder/repro-before.txt` |
| new t_abx check ALL_CHECKS[210] (check_scroll_after_click, tests commit cb350365, additions only) is red at cb350365 in the integration Chrome on 9335 (it_subset.py runs it after the full run's first open): FAIL, list 0, rows 20, map 15-16 wheels, Result 5 focused, all exits 0, 3 of 3 | pass | `rf2-coder/red-it-subset.txt` |
| which focused elements take a wheel, headless Chrome 158, one mouseWheel deltaY=100 over each in a scrolling pane, focused and not: only a focused input[type=number] steps (12 to 11) and keeps the pane still; date, time, datetime-local, month, week, range, select, button, link, text, textarea and div[tabindex] scroll the pane 100 px whether focused or not | pass | `rf2-coder/wheel-kinds.txt` |
| full unit suite with the fix (the worktree's code, identical to the fix commit 860ad92a): 756 passed | pass | `rf2-coder/unit.txt` |
| the #288 t_abx checks with the fix (it_subset.py, integration Chrome on 9335): ALL_CHECKS[210] passes (list 1500, rows 40, zoom 10, map 0 wheels, Result 5 focused, 3 of 3), and the Done-when pane check and both V288-1 checks pass | pass | `rf2-coder/green-it-subset.txt` |
| full integration run at 860ad92a (t_abx.py, screen locked): 210 PASS, 0 FAIL, 5 not exercised, exit 0 | pass | `rf2-coder/integration.txt` |
| issue proof (Done-when) at 860ad92a: t_abx panes.html check, hover Result 3 then scroll down 1500, 3 of 3 fresh loads: list 1500, rows 40, zoom 10, map 0 wheels; `scroll command: wheel steps` passes (a plain scroll moves the page) | pass | `rf2-coder/integration.txt` |
| main-vs-branch regression, integration: of 212 gating checks run on both (main 9ca14741 code, r1 verifier run; branch 860ad92a), none passes on main and not on the branch; the pane check goes FAIL to PASS; the 3 checks added since (V288-1 x2, V288-2) pass | pass | `rf2-coder/regression-main-vs-branch.txt` |
| main-vs-branch regression, headless (repro.sh, 3 runs each, main 9ca14741 abx via git archive): every case equals main or beats it. A: list 1500/3000, map 0 (main list 0, map 15-31). K: list 1500, map 0 (main list 0, map 15-16). P3: list 600, map 0 (main list 0, map 6-7). E, G, P1, P2: 12 kept as on main. F: scrollY=2000 on both | pass | `rf2-coder/repro-after.txt` |
| tests untouched after the tests commit cd129630: git log -p --first-parent --no-merges cd129630..860ad92a -- abx/tests stealth-check/t_abx.py stealth-check/www: 0 removed or changed lines, 121 added (0159e996, cb350365), no merge commits, so no DECISIONS.md ruling is needed | pass | `rf2-coder/tests-diff.txt` |
| focus/frontmost checks (launch restore, no focus steal, restore after new-tab click x3) | not-exercised | screen locked: frontmost com.apple.loginwindow before each run (screen-state.txt); t_abx.py reports them NOT-EXERCISED. The fix wave touches no launch or focus code |

### r3-verifier — verifier (narrowed: V288-2 fix wave rf2, regression run, the fix wave's own diff) round 3

gate: `{"gate": "pass", "stage": "issue-288-verify", "round": 3, "role": "verifier (narrowed: V288-2 fix wave rf2, regression run, the fix wave's own diff)", "failed_checks": [], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, restore after new-tab click x3)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD d60740b6 (cd abx && uv run pytest -q): 756 passed, exit 0 (includes test_allowlist.py) | pass | `r3-verifier/unit.txt` |
| tests-untouched: git log -p --first-parent --no-merges cd129630..HEAD -- abx/tests stealth-check/t_abx.py stealth-check/www: commits 0159e996 and cb350365, 0 removed or changed lines, 121 added; tests commit cd129630 removes 0 lines; no merge commits on the branch. No DECISIONS.md ruling needed | pass | `r3-verifier/tests-untouched.txt` |
| integration run on branch HEAD d60740b6 (t_abx.py, port 9335, screen locked): 210 PASS, 0 FAIL, 5 not exercised, exit 0; the four #288 checks pass, ALL_CHECKS[210] (V288-2) among them: Result 5 focused, list 1500, rows 40, zoom 10, mapwheels 0, 3 of 3 | pass | `r3-verifier/integration.txt` |
| issue proof (Done-when), integration: panes.html `hover <Result 3>` then `scroll down 1500`, 3 of 3 fresh loads: list 1500, rows 40, zoom 10, mapwheels 0; `scroll command: wheel steps` passes (plain scroll moves the page). On main's code this pane check FAILs (r1-verifier/it-main, see regression-main-vs-branch.txt) | pass | `r3-verifier/integration.txt` |
| issue proof (Done-when) and V288-2, headless Chrome 9393, vrepro.sh (r2's script, own ports, plus case K2): A hover Result 3, scroll 1500 twice: list 1500/3000, rows 40/60, mapwheels 0, 3 of 3. K click Result 5 (snapshot shows it focused), hover Result 3, scroll 1500: list 1500, rows 40, mapwheels 0, 3 of 3. K2 click Result 5, hover that same focused button, scroll 1500: list 1500, mapwheels 0, 3 of 3. F no saved pointer, keys.html scroll 2000: scrollY=2000. Every exit 0 | pass | `r3-verifier/vrepro-summary.txt` |
| V288-1 still fixed after rf2 narrowed the rule: E, G (longform.html), P1, P2 (panefield.html): guests=12 in 12 of 12 runs, page=600 in E and G, the same as main | pass | `r3-verifier/vrepro-branch.txt` |
| main-vs-branch regression, integration: of 212 gating checks run on both (main 9ca14741 code from the r1 verifier run; origin/main is still 9ca14741; branch d60740b6 this round), none passes on main and not on the branch; the #288 pane check goes FAIL -> PASS; the 3 checks added since (V288-1 x2, V288-2) pass | pass | `r3-verifier/regression-main-vs-branch.txt` |
| main-vs-branch regression, headless (same vrepro.sh, main 9ca14741 abx via git archive, 3 runs each): every case equals main or beats it. A: branch list 1500/3000 map 0, main list 0 map 15-16/31-32. K: branch list 1500 map 0, main list 0 map 15-16. K2: branch list 1500 map 0, main list 0 map 15-16. P3: branch list 600 map 0, main list 0 map 7. E, G, P1, P2: guests=12 on both (P1/P2 map 6-7 wheels on both: the mid-page fallback, unchanged). F: scrollY=2000 on both | pass | `r3-verifier/vrepro-summary.txt` |
| focus/frontmost checks (launch restore, no focus steal, restore after new-tab click x3) | not-exercised | screen locked: frontmost com.apple.loginwindow before the integration run (screen-state.txt); t_abx.py reports them NOT-EXERCISED. The fix wave touches no launch or focus code |

### r1-review — code reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-288-review", "round": 1, "role": "code reviewer", "failed_checks": [], "not_exercised": ["integration run (t_abx.py) by this reviewer"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 9264e79c (cd abx && uv run pytest -q): 756 passed, exit 0, test_allowlist.py included | pass | `r1-review/unit.txt` |
| tests-untouched: git log -p --first-parent --no-merges cd129630..HEAD -- abx/tests stealth-check/t_abx.py: 0 removed or changed lines, 91 added (0159e996, cb350365); the tests commit removes 0; no merge commits. No DECISIONS.md ruling needed | pass | `r1-review/tests-untouched.txt` |
| issue proof (Done-when) and main-vs-branch regression, from the r3 verifier's raw files: HEAD differs from the verified d60740b6 only under evidence/; panes.html check PASS on the branch (list 1500, rows 40, mapwheels 0, 3 of 3) and FAIL on main's code (list 0, rows 20, mapwheels 15-16); `scroll command: wheel steps` PASS on both; 0 checks PASS on main and not on the branch; branch base is origin/main 9ca14741 | pass | `r1-review/evidence-spotcheck.txt` |
| integration run (t_abx.py) by this reviewer | not-exercised | reviewer holds no integration lane; the r3 verifier ran it at d60740b6, the same code as HEAD (evidence-spotcheck.txt, ../r3-verifier/integration.txt: 210 PASS, 0 FAIL, 5 not exercised, screen locked) |

Findings:
- **R288-1** (should-fix) The shipped skill tells agents that after `abx hover <ref>` on an item of a list or pane that scrolls on its own, `scroll` wheels over that item, and recommends hover-then-scroll for any list in its own pane. For a pane inside an iframe the code never does that: Tab.off_pane returns 'frame' for any hit in another frame and scroll takes main's mid-page wheel. DECISIONS.md #288 rf1 records this ("a hovered point in an iframe is not judged"), but SKILL.md does not, so an agent on an iframe-embedded results list follows the recipe, sees the count stop growing and reports a partial list as complete, the exact #288 outcome, now with the skill saying it should have worked. — page.py:843 `return "frame" if frame != self.target_id else await self.call(node, OFF_PANE_JS)`; test_move.py:228 parametrize case "frame" asserts the mid-page move; DECISIONS.md:2810 (#288 rf1); SKILL.md:245 "Right after `abx hover <ref>` on an item of a list or pane that scrolls on its own, it wheels over that item instead" with no iframe exception

### rvf1-coder — coder (fix wave after review r1; folder rvf1-coder) round 1

gate: `{"gate": "pass", "stage": "07-review-fix", "round": 1, "role": "coder (fix wave after review r1; folder rvf1-coder)", "failed_checks": [], "not_exercised": ["integration run (t_abx.py), the issue's proof (Done-when) and the main-vs-branch regression run, not rerun by this wave"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite with the SKILL.md fix (HEAD cc0c26be + this wave's edit): 756 passed, exit 0, test_allowlist.py included | pass | `rvf1-coder/unit.txt` |
| tests untouched: this wave changes no file under abx/tests, stealth-check/t_abx.py or stealth-check/www; since the tests commit cd129630 the branch's own commits remove or change 0 test lines (121 added) and there are no merge commits, so no DECISIONS.md ruling is needed | pass | `rvf1-coder/tests-untouched.txt` |
| integration run (t_abx.py), the issue's proof (Done-when) and the main-vs-branch regression run, not rerun by this wave | not-exercised | this wave changes only prose in skills/browser/SKILL.md: git diff d60740b6 outside evidence/ is that file alone (code-unchanged.txt). The r3 verifier ran all three on d60740b6, the same code, tests and pages (../r3-verifier/integration.txt 210 PASS 0 FAIL 5 not exercised, ../r3-verifier/regression-main-vs-branch.txt). origin/main is still 9ca14741 and in HEAD |

### rvf1-verifier — verifier (re-check after review fix wave 1; folder rvf1-verifier) round 1

gate: `{"gate": "pass", "stage": "07-review-fix-verify", "round": 1, "role": "verifier (re-check after review fix wave 1; folder rvf1-verifier)", "failed_checks": [], "not_exercised": ["integration run (t_abx.py), the issue's Done-when proof and the main-vs-branch regression run at this head"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R288-1 fixed: both SKILL.md places now state that hover-then-scroll does not apply inside an iframe (line 77-78 in the lazy-list recipe, with 'say the list may be incomplete'; line 249 in the `abx scroll` entry). The ref form cited, `f2e5`, is the iframe ref form SKILL.md:174 documents. The claim matches page.py:843 (a hit in another frame returns 'frame', pointer moved mid-page), the unit case [frame], and rf1-coder/repro-after.txt cases H and X: 12 of 12 hovers in a same-origin or cross-site frame gave kept=False | pass | `rvf1-verifier/doc-check.txt` |
| full unit suite at HEAD bbd5824a: 756 passed, exit 0 (test_allowlist.py included) | pass | `rvf1-verifier/unit.txt` |
| frame case and CDP allowlist rerun: test_scroll_after_hover_wheels_mid_page_unless_over_a_pane_clear_of_the_focus[page|focused|frame] and test_allowlist.py, 8 passed | pass | `rvf1-verifier/frame-case.txt` |
| tests untouched: since tests commit cd129630 the branch's own commits add 121 test lines and remove or change 0; no merge commits; this fix wave changes nothing under abx/tests or stealth-check | pass | `rvf1-verifier/tests-untouched.txt` |
| integration run (t_abx.py), the issue's Done-when proof and the main-vs-branch regression run at this head | not-exercised | no browser behaviour changed: git diff d60740b6 HEAD outside evidence/ is skills/browser/SKILL.md prose only, and empty without it (code-unchanged.txt). The r3 verifier ran all three on d60740b6, identical code, tests and pages (../r3-verifier/). origin/main 9ca14741 is an ancestor of HEAD, so no merge was needed |

### r2-review — code reviewer round 2

gate: `{"gate": "pass", "stage": "issue-288-review", "round": 2, "role": "code reviewer", "failed_checks": [], "not_exercised": ["integration run (t_abx.py) by this reviewer"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 8e682fe8 (cd abx && uv run pytest -q): 756 passed, exit 0, test_allowlist.py included | pass | `r2-review/unit.txt` |
| tests-untouched: git log -p --first-parent --no-merges cd129630..HEAD -- abx/tests stealth-check/t_abx.py removes or changes 0 lines and adds 91; the tests commit cd129630 removes 0; no merge commits; origin/main 9ca14741 is an ancestor of HEAD. No CDP method string appears in the abx/abx diff and test_allowlist.py is unchanged. No DECISIONS.md ruling needed | pass | `r2-review/tests-untouched.txt` |
| issue proof (Done-when) and main-vs-branch regression, from the r3 verifier's raw files: HEAD differs from the verified d60740b6 only in skills/browser/SKILL.md prose (abx/ and stealth-check/ identical); panes.html check PASS on the branch (list 1500, rows 40, mapwheels 0, 3 of 3) and FAIL on main's code; `scroll command: wheel steps` PASS; 0 gating checks PASS on main and not on the branch | pass | `r2-review/evidence-spotcheck.txt` |
| integration run (t_abx.py) by this reviewer | not-exercised | the reviewer holds no integration lane, and no code, test or page changed since the r3 verifier's run at d60740b6 (evidence-spotcheck.txt; ../r3-verifier/integration.txt: 210 PASS, 0 FAIL, 5 not exercised, screen locked) |

### r1-gatekeeper — gatekeeper round 1

gate: `{"gate": "pass", "stage": "issue-288-gatekeeper", "round": 1, "role": "gatekeeper", "failed_checks": [], "not_exercised": ["focus/frontmost integration checks on the final code"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| gates: last verifier rvf1-verifier pass, last reviewer r2-review pass; no blocking finding or failed check in either | pass | `r1-gatekeeper/gates.txt` |
| spot-check: the raw files the last verdicts cite say what they claim (unit 756 passed; SKILL.md iframe lines 77 and 249; r3 integration 210 PASS 0 FAIL, #288 checks 129-132 PASS; panes check FAIL on main's code; 0 regressions against main; code at HEAD equals the r3-verified d60740b6) | pass | `r1-gatekeeper/spot-check.txt` |
| tests-untouched: tests commit cd129630 removes 0 lines; cd129630..HEAD adds 91 lines to abx/tests and t_abx.py, removes or changes 0; no merge commits; no ruling needed | pass | `r1-gatekeeper/tests-untouched.txt` |
| full unit suite after git merge origin/main (already up to date at 9ca14741), macOS: 756 passed | pass | `r1-gatekeeper/rebased-tests.txt` |
| focus/frontmost integration checks on the final code | not-exercised | screen locked in every integration run (r3-verifier/screen-state.txt: com.apple.loginwindow); the diff touches no chrome.py launch or focus code and no cli.py flow around restore_front |
