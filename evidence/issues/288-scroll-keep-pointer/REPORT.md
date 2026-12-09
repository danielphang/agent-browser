# #288 report: `abx scroll` wheels where `hover` left the pointer

## What changed
- `abx hover` saves the point where it left the pointer, as agent state `"hovered"`.
- `abx scroll` wheels from that point with no move while the pointer still rests there on the same document. So
  `hover <row>` then `scroll` scrolls a list in its own pane, and the map beside it sees no wheel.
- Every other scroll is main's. It moves to a random point in the viewport's central half and wheels there: with no
  saved pointer, after a click, `type` or `select`, and on a page loaded since the hover.
- Code: `abx/abx/cli.py` (`cmd_hover` +1 line, `cmd_scroll` +2 lines and a docstring). Docs: `DESIGN-abx.md`,
  `skills/browser/SKILL.md` (scroll command, lazy lists), `TELLS.md` C7, the `scroll` help text, `DECISIONS.md`.
  Tests: `abx/tests/test_move.py` (4 cases), t_abx.py check "scroll: `hover` on a result in a list in its own pane",
  page `stealth-check/www/panes.html`.

## Proof it works
- Integration Chrome (t_abx.py at the fix commit, 3 fresh loads): list 1500, rows 40, zoom 10, map 0 wheels in each
  (`r1-coder/integration.txt`). On main's code: list 0, rows 20, map 15-16 wheels in each (`r1-coder/integration-red.txt`).
- Headless 1200x800, two scrolls after the hover: branch list 1500 then 3000, rows 40 then 60, map 0 wheels; main
  list 0, map 15 then 31 wheels (`r1-coder/repro-branch.txt`, `repro-main.txt`).
- A plain scroll still moves the page: t_abx "scroll command: wheel steps" passes; keys.html with no saved pointer
  scrolls to 2000 on both.
- No regression: none of 212 gating t_abx checks passes on main and fails here (`r1-coder/regression-main-vs-branch.txt`).

## Decisions made without you (DECISIONS.md, "#288")
- **Not the issue's proposed fix.** Wheeling wherever the pointer rests did worse than main, 3 of 3 runs each
  (`r1-coder/after-act-keep-pointer.txt` against `after-act-main.txt`):
  - After `click` on a section of a fixed scrolling sidebar, `scroll down 2000` scrolled the sidebar, not the
    article.
  - After `type 12` into a number field, `scroll down 600` stepped the field to 5 or 6 while abx printed `ok`.

  With the hover rule, both pages give main's output (`r1-coder/after-act-branch.txt`).
- A page loaded since the hover counts as no hover. No viewport check on the hovered point.
- The unpushed tests commit was redone twice: once for the design change, once because panes.html's 60 px rows fit
  the integration window's 1419 px pane (`r1-coder/panes-probe-a7bebfb0.txt`). Red runs are at the final tests
  commit cd129630.

## Unproven or not exercised
- Focus and frontmost checks: not exercised (screen locked, `r1-coder/screen-state.txt`). This change touches no
  launch or focus code.
- Real sites: none run. Whether a given site's results pane scrolls this way after `hover` is unmeasured.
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
