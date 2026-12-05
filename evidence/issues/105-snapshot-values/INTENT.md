# Issue #105 — snapshot: show field values and states

**Goal.** `abx snapshot` lines carry what the verify step needs to see without a screenshot: a field's current
value (`- textbox "Date" = "12/07/2026" [e17]`) and its states (`- checkbox "Twilight" (checked) [e31]`): checked /
mixed, selected, pressed, expanded, disabled, focused. Read from the AX nodes `Accessibility.getFullAXTree` already
returns — `format_snapshot` stays a pure function, no new CDP method.

**Out of scope.** `--find` matching on values; showing "false" states (unchecked, collapsed — absence means not set);
other AX properties (required, invalid, readonly, level); iframes; `abx text`.

**Done when / proof.**
- Unit tests on an AX tree captured from real Chrome (headless throwaway profile, local `stealth-check/www/fields.html`,
  `abx/tests/ax_fields.json`) show each value/state line; a password value stays masked; long values are cut.
- Integration (`t_abx.py`, lane A): on `fields.html` the snapshot shows the value/state lines, and after `abx type` into
  an empty box and `abx click` on an unticked checkbox the next snapshot shows `= "hello"` and `(checked`.
- Existing snapshot tests unchanged and green; t_abx.py's `ref()` still resolves refs on lines that now carry a
  `(focused)` suffix (the showModal dialog focuses its first button — captured in `r1-coder/ax-capture-modal.txt`).

**Tier.** small (one module, pure formatting, no new CDP method). Pressed is added beyond the issue's list because
it is the same mechanism for toggle buttons.
