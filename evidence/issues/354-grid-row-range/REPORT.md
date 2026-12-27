# #354: the snapshot says which rows of a long grid are drawn

## What changed

A `grid`, `treegrid` or `table` of the page that sets `aria-rowcount` now gets a line in the default snapshot, and
its contents move one level under it. The line's states end in the rows the grid has drawn and its total:
`- grid "Players" (rows 1-30 of 500) [e167]`. The drawn rows print as runs of their `aria-rowindex` values, so a
grid whose header row stays drawn while its body scrolls reads `(rows 1, 64-92 of 500)`. A grid drawn in a cell of
another grid keeps its rows when it sets its own `aria-rowcount`: the outer grid's range leaves them out. A count of
-1 prints `of unknown`; rows with no index leave `(500 rows)`; any other count prints nothing, as on main. `text` is
unchanged, and grids inside iframes print as on main.

Chrome 159's AX tree carries neither attribute (`r1-coder/capture.txt`). When the AX tree has a grid, treegrid or
table, `Tab.rows` runs the script `Tab.sorts` already used (renamed `HOLDER_JS` and given the attribute's name) in
the abx isolated world, then reads the counts and row indexes with one `DOM.describeNode` of the node it returns. No
new CDP method. `skills/browser/SKILL.md`, `DESIGN-abx.md`, `TELLS.md` (B13) and `DECISIONS.md` describe it. The
fixture `stealth-check/www/table.html` gains a second table: a `role=grid` "Players" with `aria-rowcount=500` that
draws its header row and 29 player rows, each with `aria-rowindex`, and draws them again as it scrolls.

## Proof

- Integration check 297, 3 of 3 fresh loads of table.html: the default snapshot's grid line reads
  `rows 1-30 of 500`. Check 298, same loads: after `abx hover` on the grid's cell "1" and `abx scroll down 1500`,
  it reads `rows 1, 64-92 of 500`, and the page's own line says it drew player rows 64-92. Both pass at the first
  commit (`r1-coder/integration.txt` lines 227 and 228) and at the last code commit b9179860
  (`r2-verifier/integration.txt` lines 227 and 228; 295 PASS, 0 FAIL).
- The verifier's own harness reads the page's `aria-rowindex` values in the main world and compares them with the
  real CLI's output: `rows 1-30 of 500` on 3 of 3 fresh loads, `rows 1, 64-92 of 500` after hover and scroll, and
  `rows 1, 472-500 of 500` scrolled to the end, each equal to the DOM (`r2-verifier/proof-branch/results.jsonl`).
- Main and the branch run the same reproduction on table.html, nested.html, nested2.html, kinds.html and
  framed.html. With each range line undone, every snapshot, `--find Ada` and `text` equals main's (0 mismatches,
  `r2-verifier/main-vs-branch.txt`).
- One snapshot of table.html makes 12 CDP calls on main and 15 on the branch: one more isolated-world call and one
  `DOM.describeNode` (36.7 KB). slider.html makes 9 calls on both (`r1-coder/calls-main.txt`,
  `r1-coder/calls-branch.txt`).
- 10 unit tests on a real Chrome 159 capture of table.html failed before the change (`r1-coder/red.txt`). The
  nested-grid test failed before its fix (`rf1-coder/red.txt`).
- A master/detail page from the verifier (nested.html) holds a detail grid of 1000 rows in a cell of an outer grid
  of 100. Before the fix the real CLI printed the outer grid as `rows 1-5, 900-902 of 100`
  (`r1-verifier/proof-branch/results.jsonl`). After it, the outer grid reads `rows 1-5 of 100` and the detail grid
  `rows 900-902 of 1000`. On nested2.html (three levels, plus a grid in a cell's open shadow root) each of the four
  grids reads only its own rows (`r2-verifier/main-vs-branch.txt`).
- No test line was removed or changed after the tests commit bfb36eec; the branch has no merge commit
  (`r1-review/tests-diff.txt`).
- After `git merge origin/main` (already up to date at 70db86eb), the full unit suite passes on macOS: 1118 passed
  (`rebased-tests.txt`). Every verdict's gate is in `gates.txt`: the last verifier and the reviewer pass.

## Decisions made without you

Recorded in `DECISIONS.md`, in the entry for this issue: the grid gets its own line in the default snapshot; the
drawn rows print as runs where the issue asked for the first and last index, because the header row stays drawn
after a scroll; -1 and rows with no index each print a form of their own; the read reuses the sort read's script
plus one `DOM.describeNode`; grids inside iframes print as on main; a grid's range leaves out the rows of a grid
inside it that sets its own `aria-rowcount`.

The gatekeeper merged with nits open, before the loop cap, and moved them to one follow-up issue (#445). It dropped
the coder's nit C354-3 from that issue, because the fix for V354-1 closed it. It corrected the PR body's test count
(reviewer nit R354-1).

## Unproven or not exercised

- 23 focus and frontmost checks: not exercised in any integration run, screen locked (`r1-coder/screen-state.txt`,
  `rf1-coder/screen-state.txt`, `r2-verifier/screen-state.txt`). The diff touches no launch or focus code.
- The first coder round's full integration run failed one check, the wait-popup check (#34), a known flake (#340).
  It passed 3 of 3 alone on the same ports (`r1-coder/flake34/repeats.txt`), and the later runs have 0 FAIL.
- The reviewer did not run the integration test; the code it read equals b9179860, where the r2 verifier ran it
  (`r1-review/since-verified.txt`).

## Deferred

Follow-up issue #445 holds the open nits:

- Grids inside iframes show no range (C354-1).
- `DOM.describeNode` reads the whole subtree of the node that holds every grid: 36.7 KB on table.html, 77.5 KB with
  a second grid in a shadow root (C354-2, V354-2).
- A grid nested in another grid's cell that sets no `aria-rowcount` of its own still lends its rows to the outer
  grid's range (C354-4, `rf1-coder/nested-no-count.txt`).
- The SKILL.md scroll recipe gives no stopping rule for `of unknown` (R354-2).
- `Tab.rows` passes `_attrs`' `stop` argument by position (R354-3).

## Gatekeeper checks

| check | result | evidence file |
|---|---|---|
| gate.py on every verdict.json: r1-coder pass, r1-verifier pass-with-fixes, rf1-coder pass, r2-verifier pass, r1-review pass | pass | `gates.txt` |
| full unit suite after `git merge origin/main` (already up to date), macOS: 1118 passed | pass | `rebased-tests.txt` |

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at aa362ae1: 1117 passed, 0 failed (the 10 new tests included) | pass | `r1-coder/unit.txt` |
| integration t_abx.py at aa362ae1, lane A ports 9346/8786, screen locked: 294 PASS, 1 FAIL, 23 not exercised (every one lock-forced), exit 1. The FAIL is the #34 wait-popup check (line 229; known flake, #340). waitpopup.html has no grid, treegrid or table, so the diff makes no extra call there; check_wait_popup alone on the same ports passed 3 of 3 (flake34/repeats.txt, load { 10.43 7.70 5.96 } to { 8.81 7.54 5.96 }). The #353 table-sort checks 294-296 still pass with the grid on table.html | pass | `r1-coder/integration.txt` |
| issue proof, check 297 (integration.txt line 227): on 3 of 3 fresh loads of table.html (grid0, grid1, grid2) the default snapshot's grid line reads `rows 1-30 of 500` and the page says it drew player rows 2-30; open and snapshot exit 0 | pass | `r1-coder/integration.txt` |
| issue proof, check 298 (integration.txt line 228): on each load, after `hover` on gridcell "1" and `scroll down 1500`, the grid line reads `rows 1, 64-92 of 500` and the page says `Drawn: rows 64-92`; all 5 commands per load exit 0 | pass | `r1-coder/integration.txt` |
| issue proof, unit: 10 new tests in test_snapshot.py (real Chrome 159 AX capture of table.html plus a fake aria-rowcount read: the grid line and its indented contents, runs after a scroll, -1 and rows with no index, a grid or table without a usable count prints as on main, table and treegrid, --all, the order after other states, a grid inside an iframe, Tab.rows sends one isolated-world call then one DOM.describeNode, cmd_snapshot reads once and not at all with no grid, treegrid or table) fail before the implementation (10 failed, 1107 passed) and pass after | pass | `r1-coder/red.txt` |
| main-vs-branch regression run, same pages in one throwaway Chrome: a snapshot of table.html makes 12 CDP calls on main 70db86eb and 15 on the branch (one more isolated-world call and one DOM.describeNode, 36.7 KB); main lists no grid line, the branch lists `rows 1-30 of 500`, then `rows 1, 64-92 of 500` after the grid scrolls (page: `Drawn: rows 64-92`); the Points sort state prints the same on both; with aria-rowcount removed the branch makes 14 calls and lists no grid line, as main; a -1 treegrid in an open shadow root prints `rows 7-8 of unknown`; slider.html makes 9 calls on both | pass | `r1-coder/calls-branch.txt` |
| premise: Chrome 159's AX tree for table.html carries no aria-rowcount or aria-rowindex (no property name, no substring); grid properties are multiselectable and readonly only; after scrollTop = 1500 the page draws rows 1 and 64-92 | pass | `r1-coder/capture.txt` |
| tests-untouched: `git diff bfb36eec -- abx/tests stealth-check/t_abx.py` is empty at aa362ae1; the tests commit removes no line (the #353 cli test's fake tab gains a rows() method, added lines only) | pass | `r1-coder/tests-diff.txt` |
| allowlist: abx/abx/*.py names the same CDP methods as main 70db86eb (test_allowlist.py passes in unit.txt); the probe-wide checks (B3 and the rest) pass over the six table.html grid loads in integration.txt | pass | `r1-coder/cdp-methods.txt` |
| docs: SKILL.md says what the range means and how to read the rest (hover a cell, scroll, snapshot again); DESIGN-abx.md describes the line and the read; TELLS.md B13 names the new DOM.describeNode use; DECISIONS.md records five choices | pass | `r1-coder/code-and-docs-diff.txt` |
| focus and frontmost checks in the integration run | not-exercised | screen locked (screen-state.txt: com.apple.loginwindow); 23 checks reported NOT-EXERCISED by t_abx.py. The diff touches no launch or focus code. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at be7e50d7: 1117 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at be7e50d7, lane ports CDP 9348 / web 8775, screen locked (screen-state.txt, loadavg.txt): 295 PASS, 0 FAIL, 23 not exercised (all 23 say screen locked), exit 0. Grid checks 297 and 298 pass (lines 227-228); table-sort checks 224-226 and probe-wide B3 (line 277) pass | pass | `r1-verifier/integration.txt` |
| tests untouched: git diff bfb36eec HEAD -- abx/tests stealth-check/t_abx.py is empty; the tests commit adds 805 lines and removes none; no merge commits, so no test line needs a ruling in DECISIONS.md | pass | `r1-verifier/tests-diff.txt` |
| issue proof, Done-when 1 and 2, with the real abx CLI and an oracle independent of abx (the page's own aria-rowindex values inside #players, read by the harness in the main world): on 3 of 3 fresh loads of table.html the grid line reads `rows 1-30 of 500` and the DOM holds 1-30; after `hover` on gridcell "1" and `scroll down 1500` it reads `rows 1, 64-92 of 500` and the DOM holds 1, 64-92 (scrollTop 1500); scrolled to the end it reads `rows 1, 472-500 of 500`, as the DOM holds; every command exits 0 | pass | `r1-verifier/proof-branch/results.jsonl` |
| issue proof, Done-when 3: a grid without aria-rowcount prints as on main: the unit test test_a_grid_or_table_without_a_row_count_prints_as_on_main passes (unit.txt), and on kinds.html the Plain grid, the hidden grid and the iframe copy in framed.html print the same on main and the branch | pass | `r1-verifier/main-vs-branch.txt` |
| issue proof, Done-when 4: SKILL.md says what the range means (rows drawn, of unknown, N rows, the header row after a scroll) and how to read the rest (hover a cell, scroll down, snapshot again until the range reaches the last row) | pass | `r1-verifier/skill-doc.txt` |
| main-vs-branch regression run, same reproduction (proof.py) with main 70db86eb's abx and the branch's, same pages: every command exits 0 on both; with each range line undone as main prints it, all 10 snapshots, --find Ada and text are identical to main's (mismatches: 0); main shows no range anywhere | pass | `r1-verifier/main-vs-branch.txt` |
| no CDP method added: the set of quoted CDP method names in abx/abx/*.py is the same on main 70db86eb and HEAD; test_allowlist.py passes in unit.txt | pass | `r1-verifier/cdp-methods.txt` |
| focus and frontmost checks in the integration run | not-exercised | screen locked (screen-state.txt: com.apple.loginwindow); 23 checks reported NOT-EXERCISED by t_abx.py. The diff touches no launch or focus code. |

Findings:
- **V354-1** (should-fix) A grid that holds another grid in one of its cells (a master/detail grid) takes the inner grid's row indexes into its own range: on nested.html the outer grid draws rows 1-5 of 100 and prints `rows 1-5, 900-902 of 100`, naming rows a 100-row grid does not have. The inner grid prints correctly. This is the coder's C354-3, now reproduced. An agent told rows 900-902 are drawn may stop scrolling early or report the grid as covered. — proof-branch/results.jsonl (step nested.html); page www/nested.html

### rf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red first: the new unit test test_a_grid_in_a_cell_of_another_grid_keeps_its_row_indexes_to_itself, committed alone at d30f774f, fails before the fix for the reported reason: the outer grid reads ['1', '2', '3', '900', '901', '902', ...] where it should read ['1', '2', '3', '4', '5'] | pass | `rf1-coder/red.txt` |
| full unit suite at 1c138461 (the fix commit): 1118 passed (1117 before plus the new test) | pass | `rf1-coder/unit-head.txt` |
| integration t_abx.py at 1c138461, lane ports CDP 9344 / web 8781, screen locked (screen-state.txt, loadavg.txt): 295 PASS, 0 FAIL, 23 not exercised (all 23 say screen locked), exit 0. The #354 grid checks pass (lines 228-229: rows 1-30 of 500 on 3 of 3 fresh loads, then rows 1, 64-92 of 500 after hover and scroll down 1500, as the page reports); probe-wide B3 passes (line 278) | pass | `rf1-coder/integration.txt` |
| fix proof for V354-1 with the real abx CLI on a throwaway Chrome (CDP 9344, the verifier's www served on 8790): on nested.html the outer grid reads `rows 1-5 of 100` (before the fix `rows 1-5, 900-902 of 100`) and the inner one `rows 900-902 of 1000`, the rows the page's own DOM gives each grid (read by the harness in the main world); kinds.html and framed.html print the same as before the fix (0 differing lines, refs aside); every command exits 0 | pass | `rf1-coder/nested-vs-r1.txt` |
| tests untouched: git diff bfb36eec HEAD -- abx/tests stealth-check/t_abx.py adds 23 lines in test_snapshot.py and removes or changes none; no merge commits, so no test line needs a ruling | pass | `rf1-coder/tests-diff.txt` |
| no CDP method added: the quoted CDP method names in abx/abx/*.py are the same 29 on main 70db86eb and HEAD 1c138461 | pass | `rf1-coder/cdp-methods.txt` |
| focus and frontmost checks in the integration run | not-exercised | screen locked (screen-state.txt: com.apple.loginwindow); 23 checks reported NOT-EXERCISED by t_abx.py, each citing the lock. The diff touches no launch or focus code. |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at b9179860: 1118 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at b9179860, lane ports CDP 9346 / web 8783, screen locked (screen-state.txt), load average 9.33 5.82 4.89 (loadavg.txt): 295 PASS, 0 FAIL, 23 not exercised (each cites the screen lock), exit 0. The #354 grid checks pass at lines 227-228 | pass | `r2-verifier/integration.txt` |
| tests untouched: git diff bfb36eec HEAD -- abx/tests stealth-check/t_abx.py adds 23 lines (the rf1 test in test_snapshot.py) and removes or changes 0; no merge commits on the branch, so no test line needs a ruling in DECISIONS.md | pass | `r2-verifier/tests-diff.txt` |
| issue proof, real abx CLI, oracle = the page's own aria-rowindex values read by the harness in the main world: on 3 of 3 fresh loads of table.html the grid line reads `rows 1-30 of 500` and the DOM holds 1-30; after hover on gridcell "1" and `scroll down 1500` it reads `rows 1, 64-92 of 500`, as the DOM holds; scrolled to the end `rows 1, 472-500 of 500`, as the DOM holds; every command exits 0 | pass | `r2-verifier/proof-branch/results.jsonl` |
| V354-1 fix: on nested.html the outer grid reads `rows 1-5 of 100` (r1: `rows 1-5, 900-902 of 100`) and the inner `rows 900-902 of 1000`; on the new nested2.html (three levels, plus a grid in an open shadow root of a cell) each grid reads only its own rows: Orders `rows 1-4 of 50`, Lines `rows 10-11 of 200`, Parts `rows 7-8 of 9`, Shadowed `rows 40-41 of 60`, each equal to the oracle (nearest aria-rowcount ancestor in the composed tree, computed by the harness in the main world) | pass | `r2-verifier/main-vs-branch.txt` |
| main-vs-branch regression run, same reproduction (proof.py) with main 70db86eb's abx and the branch's, same pages: every command exits 0 on both sides; with each range line undone as main prints it, all snapshots, --find Ada and text equal main's on table.html, nested.html, nested2.html, kinds.html and framed.html (mismatches: 0) | pass | `r2-verifier/main-vs-branch.txt` |
| no CDP method added: the quoted CDP method names in abx/abx/*.py are the same 29 on main 70db86eb and HEAD; the fix wave's added lines contain no method name | pass | `r2-verifier/cdp-methods.txt` |
| focus and frontmost checks in the integration run | not-exercised | screen locked (screen-state.txt: com.apple.loginwindow); 23 checks reported not exercised by t_abx.py, each citing the lock. The fix wave touches no launch or focus code. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration t_abx.py at HEAD"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD 408c8ffe: 1118 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests untouched: git log -p --first-parent --no-merges bfb36eec..HEAD -- abx/tests stealth-check/t_abx.py removes or changes 0 lines (the rf1 test commit d30f774f only adds); no merge commits on the branch, so no ruling is needed | pass | `r1-review/tests-diff.txt` |
| integration t_abx.py at HEAD | not-exercised | not run by the reviewer: the r2 verifier ran it at b9179860 (r2-verifier/integration.txt: 295 PASS, 0 FAIL, 23 lock-forced not exercised; grid checks 297-298 PASS at lines 227-228), and HEAD differs from b9179860 only under evidence/ (since-verified.txt: empty non-evidence diff) |
