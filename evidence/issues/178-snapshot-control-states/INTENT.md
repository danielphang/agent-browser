# Issue #178 — default snapshot: states of grid/menu/tree/summary controls, visible text inside labelled controls

**Goal.** In the default `abx snapshot`, a date grid's cells, a menu's checkbox and radio items, a tree's items and a
`<details>` summary (Chrome's `DisclosureTriangle`) get their own `- <role> "<name>" … [eN]` line with their states
(`(disabled)`, `(selected)`, `(checked)`, `(expanded)`), instead of a bare `StaticText` line. A text line inside a
control is kept when that control's line does not already say it: a link named "View details" by `aria-label` keeps
its visible `$45 · 2:30 PM · 4 spots` on a line under it. Text the control's name or value already says is still not
repeated. `format_snapshot` stays a pure function over the AX nodes abx already fetches; no new CDP method.

**Out of scope.** Roles the issue does not name (row, columnheader, treegrid, tree/grid/menu containers); printing
"false" states (a collapsed summary or unticked item shows no state, as #105 decided); `--find` matching states;
`abx text`; click/type behaviour.

**Done when / proof.**
- Unit tests on an AX tree captured from real Chrome 158 (headless, throwaway profile) of the new local page
  `stealth-check/www/roles.html` (`abx/tests/ax_roles.json`): a disabled gridcell prints `(disabled)`, a checked
  menuitemcheckbox / menuitemradio `(checked)`, an expanded treeitem and open summary `(expanded)`, collapsed ones
  their own line with no state, and each aria-labelled link keeps its visible text on the line under it.
- `test_named_static_text_kept_but_not_duplicated_inside_controls` passes unchanged; a filled field's text (which
  Chrome puts in a StaticText under the field) is not listed again under its ` = "<value>"` line.
- Integration (`t_abx.py`, lane A): on `roles.html` the default snapshot shows those states and the links' texts, and
  after `abx click` on the closed summary the next snapshot shows it `(expanded)` with its checkbox now listed.

**Tier.** small: one function in `page.py`, output formatting only, no new CDP method, undone by one revert.
