# #354: the snapshot says which rows of a long grid are drawn

**Goal.** A `grid`, `treegrid` or `table` that sets `aria-rowcount` gets a line in the default snapshot that ends in
the rows the page has drawn and how many rows the grid has: `- grid "Players" (rows 1-30 of 500) [e12]`. An agent
reading a grid that draws only the rows in view then sees that the grid is partial, and scrolls for the rest.

**Out of scope.** `text` stays as on main. Grids inside iframes print as on main. A grid without `aria-rowcount`
prints as on main. No new CDP method.

**Done when / proof.**
- Integration (`stealth-check/t_abx.py`, new section): table.html gets a second table, a `role=grid` "Players" with
  `aria-rowcount=500` that draws 30 rows with `aria-rowindex` and draws again as it scrolls. On 3 of 3 fresh loads
  the default snapshot shows `(rows 1-30 of 500)` on the grid's line. After `abx hover` on a grid cell and
  `abx scroll down 1500`, the grid's line shows a later range, and that range matches the rows the page reports as
  drawn.
- Unit (`abx/tests/test_snapshot.py`): on a real-Chrome AX capture of the new table.html, the grid's line carries the
  range; a grid without `aria-rowcount` prints as on main; the read is one isolated-world call plus one
  `DOM.describeNode`, and a page whose AX tree has no grid or table makes none.
- `skills/browser/SKILL.md` says what the range means and how to read the rest (hover the grid, then scroll).

**Plan.** Issue mode, tier small: snapshot formatting in `abx/abx/page.py`, one read in `cli.py` on the read path
the sort state uses (#353): `Runtime.evaluate` in the abx world, then `DOM.describeNode`. Tests first, then the
change. Lane A ports (CDP 9335, 9340-9349; web 8771-8799).
