# #355 A ref from before a list redraw refuses, or presses the item it named

**Goal.** When a results page redraws its list in place after a filter (no new page load), a ref from the snapshot
taken before the redraw either refuses or presses the item the snapshot named. abx never presses another item and
prints ok. A new local fixture, `stealth-check/www/rerender.html`, lists 10 product links and a "Waterproof" filter.
After a 500 ms fake fetch, the filter either replaces every row node (`?mode=replace`) or keeps the row nodes and
rewrites their text and href (`?mode=reuse`). `stealth-check/t_abx.py` gets a section for both modes. On main, the
reuse mode presses the product that now shows in the old row, and #358's calendar shows the same defect
(`evidence/issues/358-popup-calendar/r1-coder/old-ref-head.txt`), so abx gets a fix: the snapshot keeps the name it
printed for each ref, and a ref act first checks, in the abx isolated world, that the ref's node still shows that
name. `skills/browser/SKILL.md` says to snapshot again after a redraw.

**Out of scope.** A new CDP method. Lists that move rows without changing their text (the node still shows the name
the agent chose). Names abx cannot read in the page (a closed shadow root, a browser-made button label). Real
websites.

**Done when / proof.**
- Red first: unit tests in `abx/tests/test_stale_ref.py` and the new t_abx.py section, committed alone, fail on
  main's abx where it presses the rewritten row (`r1-coder/red.txt`, `r1-coder/red-integration.txt`).
- `mode=replace`: snapshot, toggle the filter, `abx click` the old ref of "Product 3": exit 1 with `stale ref`, and
  the probe sees no mousedown, 3 of 3 fresh loads.
- `mode=reuse`: the same steps refuse, or press a node whose text is still "Product 3", 3 of 3 fresh loads.
- #358's old-ref check on the calendar (`old_ref.py`) passes on the branch.
- A ref whose node still shows its snapshot name still acts: the full t_abx.py run passes, and a scratch page with
  names taken from aria-label, alt, labels, aria-labelledby, CSS content, hidden and aria-hidden text, and
  uppercase text clicks every control after an unrelated act (`r1-coder/names-branch.txt`).
- Unit suite green. `skills/browser/SKILL.md` says what to do after a redraw.

**Tier.** standard: two modules (`cli.py`, `page.py`), the snapshot state gains the printed names, and every ref act
gains one isolated-world read before any input. No new CDP method.
