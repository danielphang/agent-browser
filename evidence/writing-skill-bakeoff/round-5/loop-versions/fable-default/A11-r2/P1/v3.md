A click on a native range input now presses the thumb, so the value stays where it was (#346). On main, `click_node` took its press point from the input's whole box, a point on the track, and Chrome moved the thumb there: the value changed in 23 of 25 clicks on `rangethumb.html`.

The commit messages name three changes that the diff summary outside `evidence/` does not list:
- `skills/browser/SKILL.md`
- `stealth-check/t_abx.py` checks 219-221 on `stealth-check/www/rangethumb.html`
- a `probe.js` change that logs each mousedown's `isTrusted`

The code changes are all in `abx/abx/page.py`. The press point now comes from the thumb's box. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so abx names a cover as it does on main. `_spinbuttons` becomes `_parts(node, name, value)`, which `first_part` and `thumb` share.

The round 1 verifier found that the point could leave the input's box. A custom thumb larger than its range and cropped by an `overflow:hidden` box got a point in the cropped part, which Chrome hit-tests to `<body>`, so click and hover failed with `NotClickable: covered by body`. abx now draws the point from the part of the thumb's box inside the input's box, or from the thumb's box when the two do not overlap.

Code review found that an input's own attributes could stand in for its part. `_parts` tested the node it was given before that node's shadow tree. `<input type=range id=thumb>` therefore stood in for its own thumb and the click pressed anywhere on the track: the value moved 9 of 10 in real Chrome while abx printed ok. `first_part` shares the walk, so abx pressed `<input type=date role=spinbutton>` in its box, not in its first part. `_parts` now yields only nodes below the one it is given, which fixes both callers.

The tests cover each of the three fixes:

- `abx/tests/test_range_click.py` (195 added lines) runs against a fake Chrome. The press must land inside the thumb's box at the low end, at the high end, on a vertical range, and with a custom thumb larger than its input. abx must still refuse a range under a named dialog, and the refusal must name the dialog.
- Checks 219-221 in `stealth-check/t_abx.py` are the only tests the commit messages describe on a real page. They assert that the value is unchanged with no input/change event, that the range is focused, and that there is one trusted mousedown inside the thumb box, which the test reads from the user-agent shadow tree.
- The cropped-thumb tests for click and hover add lines only. 24 of 40 were red on the branch's `page.py` before the fix.
- The own-attribute tests add lines only. They were 21 of 21 red on the unfixed `page.py` (`rvf1-coder/red.txt`).
- `abx/tests/test_type.py` gains 18 lines. The commit messages do not say what these lines test.

The docs change in `DECISIONS.md` (+52), `DESIGN-abx.md` and `TELLS.md` (C3).
