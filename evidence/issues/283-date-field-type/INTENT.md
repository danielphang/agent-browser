# #283: `type` on a native date field's ref starts at the field's first part

**Goal.** `abx type <ref of an <input type=date|time|month|week|datetime-local>> "<text>"` clicks the field's first
part (Month in an en-US date field, Hours in a time field), so the keys fill the parts in order and the date typed is
the date set. Today the click lands at a random point 20-80% across the input's box: on the Day or Year part the
keys start there (`02/16/2029` set `162029-01-02`), on the picker icon it opens the picker, and abx prints `ok`
(severity (b)). Reproduced on main: `r1-coder/main-repro.txt`, 2 of 5 runs wrong, each `ok`, exit 0.

**Data shape.** The node `type` clicks: the ref's node, except for a date or time `<input>` (`DATE_JS`, run in the
abx world like `NO_TEXT_JS`), where it is the first element with `role="spinbutton"` in the input's user-agent
shadow tree, read with `DOM.describeNode(depth -1, pierce)` (already allowlisted, read-only, not page-visible; the
parts carry `role=spinbutton` and the picker `role=button`: `r1-coder/probe-describe.txt`). The click on that part
keeps every guard of `click_node` (hidden, covered, disabled, wheel into view). Focus and end-key reads stay on the
ref's node (they read the document's focused element).

**Out of scope.** #134 (listing the Date line in the default snapshot); the order a locale shows the parts in (the
SKILL recipe's `MM/DD/YYYY` assumes an en-US Chrome); `click`/`hover` on a date field; custom (non-native) date
pickers.

**Done when / proof.**
1. Unit (`abx/tests/test_type.py`): with a fake date and time field whose parts have their own boxes, `type` on the
   field's ref presses inside the first part's box and then types every key; on main the press is in the middle of
   the input's box (red run `r1-coder/red.txt`).
2. `stealth-check/t_abx.py` on `stealth-check/www/dates.html`: `type <Date "Tee date" ref from snapshot --all>
   "MM/DD/YYYY" --clear` sets that date in 5 of 5 runs (fresh load each); typing into the `spinbutton "Month Month"`
   ref still sets the full date, with and without `--clear`.
3. Main fails the same reproduction: `r1-coder/main-repro.txt` (2 of 5 runs wrong date, `ok`).

**Tier.** High by the rule (it changes where an input command clicks), small in code (one module each in `page.py`
and `cli.py`). No new CDP method. Docs: `skills/browser/SKILL.md` (type, date fields), `DESIGN-abx.md` (type),
`DECISIONS.md`.

**Plan.** Issue mode, coder round 1: tests commit (unit + integration check), red run, fix, unit and integration runs
(screen locked at start, `r1-coder/screen-state.txt`: focus checks recorded not-exercised).
