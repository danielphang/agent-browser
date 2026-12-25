A click on a native range input now presses the thumb, so the value stays where it was (#346).

Before merging, please confirm that the branch contains three changes the commit messages name: `skills/browser/SKILL.md`, `stealth-check/t_abx.py` checks 219-221 on `stealth-check/www/rangethumb.html`, and a `probe.js` change that logs each mousedown's `isTrusted`. None of those files appears in the diff summary outside `evidence/`. Checks 219-221 assert that the value is unchanged with no input/change event, that the range is focused, and that one trusted mousedown lands inside the thumb box (read test-side from the user-agent shadow tree).

In `abx/abx/page.py`, the press point now comes from the thumb's box. On main, `click_node` took its press point from the input's whole box, a point on the track, and Chrome moved the thumb there: the value changed in 23 of 25 clicks on `stealth-check/www/rangethumb.html`. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so abx names a cover as it does on main. `_spinbuttons` becomes `_parts(node, name, value)`, which `first_part` and `thumb` share.

The point also stays inside the input's box. abx draws the point from the part of the thumb's box inside the input's box. When the two boxes do not overlap, abx draws it from the thumb's box. Before this change, a custom thumb larger than its range and cropped by an `overflow:hidden` box got a point that Chrome hit-tests to `<body>` (r1-verifier V346-1).

An input's own attributes never stand in for its part. Before this fix, `<input type=range id=thumb>` stood in for its own thumb and the click pressed anywhere on the track: the value moved in 9 of 10 clicks in real Chrome while abx printed ok. The click also pressed `<input type=date role=spinbutton>` in its box instead of its first part. `_parts` now yields only nodes below the one it is given, which fixes both (R346-1).

- `abx/tests/test_range_click.py` (+195) runs against a fake Chrome. The press must land inside the thumb's box at the low end, at the high end, on a vertical range, and with a custom thumb larger than its input. abx still refuses to click a range under a named dialog, and the refusal names the dialog.
- The cropped-thumb tests for click and hover (c0d1d2fc) add lines only. They were red before their fix: 24 of 40 failed with `NotClickable: covered by body`. The commit message does not name the test file.
- The own-attribute tests (d568f582) add lines only. They were 21 of 21 red on the unfixed `page.py` (`rvf1-coder/red.txt`). The commit message does not name the test file.
- `abx/tests/test_type.py` gains 18 lines. The commit messages do not say what those lines test.

The branch also updates `DECISIONS.md` (+52), `DESIGN-abx.md` and `TELLS.md` C3. The commit messages do not say what these docs now state.

Nine of the 15 commits are evidence: three coder runs, three verifier runs, two code reviews, and a gatekeeper report with gates and a rebased unit run (0fabc19f). The commit messages and the diff summary are this description's only sources. They give two findings from those runs: the cropped-thumb failure (r1-verifier V346-1) and the own-attribute match (R346-1). They do not say what the other runs found or whether the tests pass now.
