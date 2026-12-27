# #311 intent (r1 coder)

- **Goal.** `abx type <field ref> <text>` on a month or datetime-local input sets the value the text names, in the
  order the field shows its parts: `"03/2028"` sets 2028-03 and `"02/16/2029 10:30 AM"` sets 2029-02-16T10:30. When a
  part of a date or time field does not show what was typed into it, `type` exits 1 with an `error:` line instead of
  printing `ok`.
- **Out of scope.** Typing into one part's own `spinbutton` ref (it still types as before); fields the page draws
  itself (popup calendars); the order of parts in other locales; date fields whose page lays the picker button over
  them (#283's `Stretch date`).
- **Done when / proof.**
  - Unit (abx/tests/test_type.py, a fake Chrome whose parts move on only when full): `03/2028` into a month field and
    `02/16/2029 10:30 AM` into a datetime-local field set every part; a text whose parts fill themselves gets no extra
    key; a part that shows something else, a text with more parts than the field, and a field with no focused part
    each fail with exit 1 and no `ok`.
  - Integration (stealth-check/t_abx.py, throwaway Chrome, local `dates.html`): `type <Season ref> "03/2028" --clear`
    sets 2028-03 and `type <Tee when ref> "02/16/2029 10:30 AM" --clear` sets 2029-02-16T10:30, each `ok`, 3 of 3
    fresh loads; `type <Tee when ref> "021620291030AM" --clear` exits 1 with no `ok`. #283's date checks still pass.
  - Main vs branch on #283's edge page (Season, Local when): main sets the wrong value and prints `ok`; the branch
    sets the typed value.
  - skills/browser/SKILL.md's Date fields sentence says to separate the parts and that `type` fails on a part that
    does not show what was typed.
- **Tier.** small (one command's typing path in `cli.py`, one helper in `page.py`; no new CDP method).
