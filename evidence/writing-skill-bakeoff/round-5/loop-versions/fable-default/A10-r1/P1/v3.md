A click on a native range input now presses its thumb, so the value stays (#346).

On main, `click_node` took its press point from the input's whole box, a point on the track, and Chrome moved the thumb there: the value changed in 23 of 25 clicks on `rangethumb.html`.

### What changed

All of the code change is in `abx/abx/page.py` (43 lines changed).

- The press point comes from the thumb's box (51929195). The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so abx names a cover as on main. `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`.
- The point stays inside the input's box (f8c89109; fixes finding V346-1 from the round 1 verifier). A custom thumb larger than its range and cropped by an `overflow:hidden` box got a point in the cropped part, which Chrome hit-tests to `<body>`, so click and hover failed with `covered by body`. abx now draws the point from the part of the thumb's box inside the input's box, or from the thumb's box if there is no overlap.
- An input's own attributes never stand in for its part (2d6db984; fixes finding R346-1). `_parts` now yields only nodes below the one it is given, which fixes both callers. It used to test the node it was given first and that node's shadow tree second, with two effects:
  - `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track. The value moved 9 of 10 times in real Chrome while abx printed ok.
  - abx pressed `<input type=date role=spinbutton>` in its box instead of its first part.

### Tests

- `abx/tests/test_range_click.py` (new) runs against a fake Chrome. The press lands inside the thumb's box at the low end, at the high end, on a vertical range, and on a custom thumb larger than its input. abx still refuses a range under a named dialog and names the dialog.
- The cropped-thumb tests for click and hover (c0d1d2fc, added lines only) failed 24 of 40 before f8c89109, with `NotClickable: covered by body`.
- The own-attribute tests (d568f582, added lines only) failed 21 of 21 on the unfixed `page.py` (`rvf1-coder/red.txt`).
- `stealth-check/t_abx.py` checks 219-221 run on `stealth-check/www/rangethumb.html`. They assert that the value is unchanged with no input/change event, that the range is focused, and that there is one trusted mousedown inside the thumb box (read test-side from the user-agent shadow tree). `probe.js` logs each mousedown's `isTrusted`.
- `abx/tests/test_type.py` gains 18 lines. The commit messages do not say what these lines test or which commit added them.

The commit messages record these red runs but do not quote the passing ones.

### Files and docs

`DECISIONS.md` gains 52 lines; the branch also updates `DESIGN-abx.md` and `TELLS.md` (C3).

The commit messages name `skills/browser/SKILL.md`, `stealth-check/www/rangethumb.html`, `stealth-check/t_abx.py` and `probe.js`. None of these appear in the branch's diff outside `evidence/`.
