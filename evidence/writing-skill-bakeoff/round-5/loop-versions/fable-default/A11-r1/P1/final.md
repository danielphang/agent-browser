A click on a native range input now presses its thumb, so the value stays (#346). On main, `click_node` took its press point from the input's whole box, a point on the track, and Chrome moved the thumb there: the value changed in 23 of 25 clicks on `rangethumb.html`.

### What changed

- The press point comes from the thumb's box (51929195). The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so the click names a cover as on main. `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`.
- The point stays inside the input's box (f8c89109, finding V346-1 from `r1-verifier`). A custom thumb larger than its range and cropped by an `overflow:hidden` box got a point in the cropped part, which Chrome hit-tests to `<body>`, so click and hover failed with `covered by body`. The fix draws the point from the part of the thumb's box inside the input's box, or from the thumb's box if there is no overlap.
- An input's own attributes never stand in for its part (2d6db984, code review finding R346-1). `_parts` tested the node it was given before that node's shadow tree, which broke both of its callers:
  - `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track. The value moved 9 of 10 times in real Chrome while abx printed ok.
  - The click pressed `<input type=date role=spinbutton>` in its box, not in its first part.

  `_parts` now yields only nodes below the one it is given. That fixes both callers.

### Tests

- `abx/tests/test_range_click.py` runs against a fake Chrome. The press lands inside the thumb's box at the low end, at the high end, on a vertical range, and on a custom thumb larger than its input. The click still refuses a range under a named dialog and names the dialog.
- `stealth-check/t_abx.py` checks 219-221 on `stealth-check/www/rangethumb.html` assert that the value is unchanged with no input/change event, that the range is focused, and that there is one trusted mousedown inside the thumb box (read test-side from the user-agent shadow tree). `probe.js` logs each mousedown's `isTrusted`. The first tests commit (37b7043c) describes these three files, but this PR's diff changes none of them.
- The cropped-thumb tests for click and hover failed 24 of 40 before the fix that keeps the point inside the input's box, with `NotClickable: covered by body`. Their commit adds lines only.
- The own-attribute tests failed 21 of 21 on the unfixed `page.py` (`rvf1-coder/red.txt`). Their commit adds lines only.
- `abx/tests/test_type.py` gains 18 lines.

The counts above are failures before each fix. Not verified in this description: that the tests pass after the fixes. The last commit, 0fabc19f, adds the gatekeeper report, gates and rebased unit run as evidence for the range-click issue (#346).

### Docs

- This PR updates `DESIGN-abx.md`, `TELLS.md` (C3) and `DECISIONS.md` (+52 lines).
- The first fix commit (51929195) also lists `skills/browser/SKILL.md` among its docs, but this PR's diff does not change that file.
