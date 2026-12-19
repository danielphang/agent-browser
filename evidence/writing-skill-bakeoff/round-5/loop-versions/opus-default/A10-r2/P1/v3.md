Fixes #346: a click on a native range input now presses the range input's thumb, so the value stays where it was.

### What changed (`abx/abx/page.py`)

- `click_node` takes a range input's press point from the thumb's box. The thumb is the `DIV id="thumb"` in the range input's user-agent shadow tree. `Tab.thumb` finds it with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts.
- Every guard and hit test still judges the range input. When something covers the range input, abx names the cover the same way main does.
- `_spinbuttons` becomes `_parts(node, name, value)`, which `first_part` and `Tab.thumb` both use.
- Follow-up for V346-1 (from the round 1 verifier report in `evidence/`): `click_node` draws the point from the part of the thumb's box that lies inside the range input's box. If the two boxes don't overlap, `click_node` uses the thumb's box.
- Follow-up for R346-1 (from the round 1 code review in `evidence/`): `_parts` now yields only nodes below the one it is given.

### Why

- `click_node` took its press point from the range input's whole box. That point fell on the track, and Chrome moved the thumb there. On main, the value changed in 23 of 25 clicks on `stealth-check/www/rangethumb.html`.
- V346-1: a custom thumb larger than its range input, cropped by an `overflow:hidden` box, got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with:
  ```
  NotClickable: covered by body
  ```
- R346-1: `_parts` tested the node it was given before that node's shadow tree.
  - `<input type=range id=thumb>` stood in for its own thumb, so the click pressed anywhere on the track. In real Chrome the value moved in 9 of 10 clicks, and abx printed:
    ```
    ok
    ```
  - abx pressed `<input type=date role=spinbutton>` in its box instead of its first part.

### Tests

- `abx/tests/test_range_click.py` (fake Chrome): the press lands inside the thumb's box for the low end, the high end, a vertical range input, and a custom thumb larger than its range input. abx still refuses a range input under a named dialog, and the refusal names the dialog.
- Further tests cover click and hover on a cropped thumb, and a range input or date input whose own attributes match a part. The commit messages don't name the file for these tests; the diff adds tests to `abx/tests/test_range_click.py` and `abx/tests/test_type.py`.
- The cropped-thumb tests were red before the V346-1 fix: 24 of 40 failed. The own-attributes tests were red on the unfixed `page.py`: 21 of 21.
- `stealth-check/t_abx.py` checks 219-221 on `stealth-check/www/rangethumb.html`: the value is unchanged with no input/change event, the range input is focused, and there is one trusted mousedown inside the thumb's box (the test reads the thumb's box from the user-agent shadow tree).
- `probe.js` now logs each mousedown's `isTrusted`.
- `stealth-check/t_abx.py`, `stealth-check/www/rangethumb.html` and `probe.js` don't appear in the diff summary outside `evidence/`.
- The commit messages record no passing run of these tests. The results of the gates and the rebased unit run are in the gatekeeper report under `evidence/`.

Docs: `DESIGN-abx.md`, `TELLS.md` (C3), `DECISIONS.md`.
