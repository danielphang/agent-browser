Fixes #346: a click on a native range input now presses the input's thumb, so the value stays. Before this change, `click_node` took its press point from the input's whole box, which is a point on the track, and Chrome moved the thumb there. On `rangethumb.html`, main changed the value in 23 of 25 clicks.

### Change (`abx/abx/page.py`)

- `click_node` now takes its press point from the thumb's box. `Tab.thumb` finds the thumb, the `DIV id="thumb"` in the input's user-agent shadow tree, with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input. When something covers the input, the error still names the cover, as on main. `_spinbuttons` becomes `_parts(node, name, value)`, which `first_part` and `Tab.thumb` share.
- The round 1 verifier reported finding V346-1 about a custom thumb larger than its range and cropped by an `overflow:hidden` box. Such a thumb got a press point in the cropped part. Chrome hit-tested that point to `<body>`, so click and hover failed with:

  ```
  NotClickable: covered by body
  ```

  The point now comes from the part of the thumb's box that lies inside the input's box. If the two boxes don't overlap, it comes from the thumb's box.
- The round 1 code review reported finding R346-1: `_parts` tested the node it was given before that node's shadow tree, so the input itself could be taken for its own part:
  - `<input type=range id=thumb>` stood in for its own thumb. In real Chrome the value moved in 9 of 10 clicks, while abx printed:

    ```
    ok
    ```

  - A click on `<input type=date role=spinbutton>` pressed the input's own box instead of its first part.

  `_parts` now yields only nodes below the one it is given, which fixes both callers.

### Docs

- The first fix updates `DECISIONS.md` (+52), `DESIGN-abx.md` and `TELLS.md` C3 for the change.

### Tests

- `abx/tests/test_range_click.py` uses a fake Chrome. It checks that the press lands inside the thumb's box for the low end, the high end, a vertical range and a custom thumb larger than its range. It also checks that abx still refuses a click on a range under a named dialog and names the dialog.
- Tests for cropped thumbs and for an input whose own attributes match a part were added across `abx/tests/test_range_click.py` and `abx/tests/test_type.py` (+18).
- Outside this PR's diff: checks 219-221 in `stealth-check/t_abx.py` run on `stealth-check/www/rangethumb.html`. They verify that the value is unchanged with no input/change event, that the range is focused, and that there is one trusted mousedown inside the thumb's box. `probe.js` logs each mousedown's `isTrusted`.
- Each follow-up fix (for V346-1 and for R346-1) came with its own tests, which were red on the unfixed `page.py` before that fix: 24 of 40 for cropped thumbs, 21 of 21 for own attributes.
- The commit messages do not record a passing run of the unit tests after the fixes, or the results of stealth checks 219-221. The gatekeeper report, with gates and a rebased unit run, is under `evidence/` in commit `0fabc19f`; this description does not state its results.
