# #354: the snapshot says which rows of a long grid are drawn

## What changed

A `grid`, `treegrid` or `table` of the page that sets `aria-rowcount` now gets a line in the default snapshot, and
its contents move one level under it. The line's states end in the rows the grid has drawn and its total:
`- grid "Players" (rows 1-30 of 500) [e167]`. The drawn rows print as runs of their `aria-rowindex` values, so a
grid whose header row stays drawn while its body scrolls reads `(rows 1, 64-92 of 500)`. A count of -1 prints
`of unknown`; rows with no index leave `(500 rows)`; any other count prints nothing, as on main. `text` is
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

## Decisions made without you

Recorded in `DECISIONS.md`, in the entry for this issue: the grid gets its own line in the default snapshot; the drawn rows print as
runs where the issue asked for the first and last index, because the header row stays drawn after a scroll; -1 and
rows with no index each print a form of their own; the read reuses the sort read's script plus one
`DOM.describeNode`; grids inside iframes print as on main.

## Unproven or not exercised

- 23 focus and frontmost checks: not exercised, screen locked (`r1-coder/screen-state.txt`). The diff touches no
  launch or focus code.
- The full integration run failed one check, the wait-popup check (#34), a known flake (#340). It passed 3 of 3
  alone on the same ports (`r1-coder/flake34/repeats.txt`). waitpopup.html has no grid or table, so the diff makes no
  extra call there.
- Grids inside iframes, a grid nested in another grid's cell, and the `DOM.describeNode` answer size on a large real
  grid (coder nits C354-1 to C354-3).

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
