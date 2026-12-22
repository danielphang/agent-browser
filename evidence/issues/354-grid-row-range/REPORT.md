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
  it reads `rows 1, 64-92 of 500`, and the page's own line says it drew player rows 64-92
  (`r1-coder/integration.txt` lines 227 and 228).
- One snapshot of table.html makes 12 CDP calls on main and 15 on the branch: one more isolated-world call and one
  `DOM.describeNode` (36.7 KB). Main lists no grid line. slider.html makes 9 calls on both
  (`r1-coder/calls-main.txt`, `r1-coder/calls-branch.txt`).
- 10 unit tests on a real Chrome 159 capture of table.html fail before the change and pass after
  (`r1-coder/red.txt`, `r1-coder/unit.txt`: 1117 passed).
- A master/detail page from the verifier (nested.html) holds a detail grid of 1000 rows in a cell of an outer grid
  of 100. Before the fix the real CLI printed the outer grid as `rows 1-5, 900-902 of 100`
  (`r1-verifier/proof-branch/results.jsonl`). After it, the outer grid reads `rows 1-5 of 100` and the detail grid
  `rows 900-902 of 1000`, the rows the page's DOM gives each; kinds.html and framed.html print as before
  (`rf1-coder/nested-vs-r1.txt`). A unit test with a nested grid failed before the fix (`rf1-coder/red.txt`); at the
  fix commit 1c138461 the unit suite passes (1118) and the integration run has 0 FAIL
  (`rf1-coder/unit-head.txt`, `rf1-coder/integration.txt`).

## Decisions made without you

Recorded in `DECISIONS.md`, in the entry for this issue: the grid gets its own line in the default snapshot; the drawn rows print as
runs where the issue asked for the first and last index, because the header row stays drawn after a scroll; -1 and
rows with no index each print a form of their own; the read reuses the sort read's script plus one
`DOM.describeNode`; grids inside iframes print as on main; a grid's range leaves out the rows of a grid inside it
that sets its own `aria-rowcount`.

## Unproven or not exercised

- 23 focus and frontmost checks: not exercised, screen locked (`r1-coder/screen-state.txt`,
  `rf1-coder/screen-state.txt`). The diff touches no launch or focus code.
- The first coder round's full integration run failed one check, the wait-popup check (#34), a known flake (#340).
  It passed 3 of 3 alone on the same ports (`r1-coder/flake34/repeats.txt`). waitpopup.html has no grid or table, so
  the diff makes no extra call there.
- Grids inside iframes and the `DOM.describeNode` answer size on a large real grid (coder nits C354-1 and C354-2,
  verifier nit V354-2).
- A grid nested in another grid's cell that sets no `aria-rowcount` of its own still lends its rows to the outer
  grid's range (coder nit C354-4, `rf1-coder/nested-no-count.txt`).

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
