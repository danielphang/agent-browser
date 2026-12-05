# Issue #3 — snapshot: surface open dialogs/modals first

**Goal:** when a page has an open dialog (AX role `dialog`/`alertdialog`, or the AX `modal` property from
`aria-modal="true"`), `abx snapshot` lists that dialog and its contents right after the header line, then a line saying
the rest of the page is behind it, then the rest of the page. Truncation (`--max`) still applies to the whole output,
so a long page can no longer push the modal and its close button past the cap.

**Out of scope:** new CDP methods (the AX tree from `Accessibility.getFullAXTree` already carries the role and the
`modal` property); iframes; `abx text`; changing the cap default; real websites (Baylands is not re-run here).

**Done when / proof:**
- Unit tests in `abx/tests/test_snapshot.py` (red before, green after): a fixture with ~2000 buttons then an
  aria-modal dialog at the end of the tree; `format_snapshot(..., max_chars=2000)` puts the dialog line and its
  `button "Close modal"` right after the header, followed by the "rest of the page is behind it" line; dialog contents
  are not listed twice; a hidden (ignored) dialog is not hoisted; pages without a dialog are unchanged.
- Local page `stealth-check/www/dialog.html` (long content + aria-modal dialog last in the DOM + a closed `<dialog>`):
  a real `abx snapshot --max 2000` on a throwaway Chrome shows the modal and its close button (raw transcript saved),
  plus a new check in `stealth-check/t_abx.py` that asserts the same in the integration run.

**Tier:** small (one function in `abx/abx/page.py`, no new CDP method, easy to undo).
