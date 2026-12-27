# #312 intent (r1 coder)

- **Goal.** When the page shows a date or time `<input>` and hides every part of it (for example
  `::-webkit-datetime-edit{display:none}`, as some custom date pickers do), `abx type <field ref> <text>` exits 1
  with `error: cannot type into <ref> (date or time field shows no part)` before any mouse or key input. On main it
  clicks the field's box, the keys reach no part, the value stays the same, and abx prints `ok`.
- **Out of scope.** A field where the page hides only some parts (`type` already clicks the first shown part, #283).
  A field the page hides as a whole, which keeps the click's `not clickable (hidden)`. A field whose parts Chrome
  does not list (no `role=spinbutton` in its user-agent tree), which keeps main's click on the box. Typing into one
  part's own `spinbutton` ref. The read-back of month and datetime-local fields (#311, PR #406).
- **Done when / proof.**
  - Unit (`abx/tests/test_type.py`, the fake Chrome of the date-field tests, #283): a date field and a time field
    whose parts are all hidden are refused with that message, with and without `--clear`, and Chrome gets no
    `Input.*` event.
  - Integration (`stealth-check/t_abx.py`, throwaway Chrome, local `hiddendate.html`): `type <Date ref> "02/16/2029"
    --clear` and `type <InputTime ref> "11:30 PM" --clear` on fields with `::-webkit-datetime-edit{display:none}` each
    exit 1 with that line; the probe sees no mousemove, mousedown or key; `snapshot --all` still shows 2027-01-02 and
    10:05. The date-field checks (#283) still pass.
  - Main vs branch on the issue's page (`Noedit date`, 3 runs each): main prints `ok` and leaves 2027-01-02; the
    branch exits 1 with the refusal and leaves 2027-01-02.
  - `skills/browser/SKILL.md` lists the refusal and what to do instead.
- **Tier.** small (one helper in `page.py`, one line in `cmd_type`; no new CDP method).
