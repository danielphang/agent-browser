# #353: the snapshot says which way a table column is sorted

**Goal.** When a column or row header sets `aria-sort` to `ascending`, `descending` or `other`, the default snapshot
prints `sorted ascending`, `sorted descending` or `sorted other` among the states of the line it shows for that
header: the header's own line when the snapshot lists it (`--all`), else the first line listed inside the header (the
button that sorts the column, or the header's text). `none`, a missing attribute and any other value print nothing.
An agent that clicks a header button can then read which way the column is now sorted.

**Out of scope.** Tables inside iframes: their headers print as on main. The virtualized-grid row range (#354) and
any change to `text`. No new CDP method.

**Done when / proof.**
- Unit: on a real-Chrome AX capture of `stealth-check/www/table.html` and a fake read of the page's `aria-sort`
  values, the Points header's line ends in `(sorted descending)`; a header with `aria-sort="none"` or none at all
  prints as on main; the read itself is one isolated-world call plus one `DOM.describeNode`; a page whose AX tree has
  no header makes no extra call.
- Integration (`stealth-check/t_abx.py`, new section): on 3 of 3 fresh loads of `table.html`, after one click on
  the Points header button the snapshot's Points line shows `(sorted ascending)` and no other header line shows a
  sort state; after the second click it shows `(sorted descending)`; the rows `text` prints are in that order.
- The extra CDP calls one snapshot of `table.html` makes, counted on main and on the branch against a throwaway
  Chrome: at most one isolated-world call.
- `skills/browser/SKILL.md` and `DESIGN-abx.md` list the sort state.

**Plan.** Issue mode, tier small (snapshot formatting in `abx/abx/page.py`, one read in `cli.py`, an existing CDP
read path). Tests first, then the change. Lane A ports (CDP 9335/9340-9349, web 8771-8799).
