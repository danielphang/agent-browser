# Judge packet 1

For each task: the TASK exactly as the writers got it (a Context line that says what to write and for whom, a Source line, then the material), then candidate drafts labelled A–I in random order. Every candidate was written from that material alone.


---

# P1

## P1 TASK

Context: Task: write the description (body) of the pull request that merges this branch. Readers: the project owner, who reviews it in under a minute. The material is the branch's commit list, the messages of its code and test commits, and the diff summary of the files outside evidence/.
Source: PR #373 commits and `git show --stat dd3b3f3b` (agent-browser)

Branch commits, oldest first:

```
37b7043c tests for #346
51929195 fix(click): press a native range input's thumb, so the value stays (#346)
b52c5c4a evidence for #346: round 1 coder
e6eaaee4 evidence for #346: round 1 verifier
c0d1d2fc tests for #346 fix wave 1: click and hover on a range whose thumb is cropped
f8c89109 fix(click): keep a range's press point inside the input's box (#346)
9f1b76a5 evidence for #346: fix wave 1 coder
91f5b48d evidence for #346: round 2 verifier
b29c6ce5 evidence for #346: round 1 code review
d568f582 tests for #346 review fix wave 1: an input whose own attributes match a part
2d6db984 fix(click): never take a range or date input's own attributes for its part (#346)
8d914cf2 evidence for #346: review fix wave 1 coder
eb459472 evidence for #346: review fix wave 1 verifier
ceee08d8 evidence for #346: round 2 code review
0fabc19f evidence for #346: gatekeeper report, gates and rebased unit run
```

37b7043c tests for #346:
A click on a native range input must press its thumb, so the value stays.
- abx/tests/test_range_click.py: with a fake Chrome, the press lands inside the thumb's box (low end, high end, vertical, a custom thumb larger than its input); a range under a named dialog is still refused naming it.
- stealth-check/t_abx.py checks 219-221 on stealth-check/www/rangethumb.html: value unchanged with no input/change event, range focused, one trusted mousedown inside the thumb box (read test-side from the UA shadow tree).
- probe.js logs each mousedown's isTrusted.

51929195 fix(click): press a native range input's thumb, so the value stays (#346):
click_node took its press point from the input's whole box, a point on the track, and Chrome moved the thumb there: main changed the value in 23 of 25 clicks on rangethumb.html. The point now comes from the thumb's box (the DIV id="thumb" in the input's user-agent shadow tree, found with the allowlisted DOM.describeNode as first_part finds date parts). Every guard and hit test still judges the input, so a cover is named as on main.
_spinbuttons becomes _parts(node, name, value), shared by first_part and thumb.
Docs: DESIGN-abx.md, skills/browser/SKILL.md, TELLS.md C3, DECISIONS.md.

c0d1d2fc tests for #346 fix wave 1: click and hover on a range whose thumb is cropped:
A custom thumb larger than its range, cropped by an overflow:hidden box, must get a point where the thumb shows (r1-verifier V346-1). Added lines only. Red on the branch's page.py: 24 of 40 fail with NotClickable: covered by body.

f8c89109 fix(click): keep a range's press point inside the input's box (#346):
A custom thumb larger than its range, cropped by an overflow:hidden box, got a point in the cropped part, which Chrome hit-tests to <body>: click and hover failed 'covered by body' (r1-verifier V346-1). Draw the point from the part of the thumb's box inside the input's box; with no overlap, the thumb's box.

d568f582 tests for #346 review fix wave 1: an input whose own attributes match a part:
R346-1: Tab.thumb walks the range input's describeNode tree with _parts, which tests the input's own attributes first, so <input type=range id="thumb"> stands in for its own thumb and the click presses anywhere on the track. first_part shares the walk, so a date input with role=spinbutton on itself is pressed in its box, not its first part. Added lines only; 21 of 21 red on the unfixed page.py (rvf1-coder/red.txt).

2d6db984 fix(click): never take a range or date input's own attributes for its part (#346):
_parts tested the node it was given before that node's shadow tree, so <input type=range id=thumb> stood in for its own thumb and the click pressed anywhere on the track (value moved 9 of 10 in real Chrome, abx printed ok). first_part shares the walk: <input type=date role=spinbutton> was pressed in its box instead of its first part. _parts now yields only nodes below the one it is given, which fixes both callers.

Diff summary outside evidence/:

```
 DECISIONS.md                  |  52 +
 DESIGN-abx.md                 |  10 +-
 TELLS.md                      |   2 +-
 abx/abx/page.py               |  43 +-
 abx/tests/test_range_click.py | 195 +
 abx/tests/test_type.py        |  18 +
```


## P1 candidate A

A click on a native range input now presses the input's thumb, so the value stays (#346). On main, the click changed the value in 23 of 25 clicks on `rangethumb.html`.

### Changes in `abx/abx/page.py`

- The press point now comes from the thumb's box. `click_node` took it from the input's whole box, a point on the track, and Chrome moved the thumb there. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode` as `first_part` finds date parts.
- Every guard and hit test still judges the input, so a cover is named as on main.
- The press point stays inside the input's box. A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed `covered by body` (r1-verifier V346-1). The point now comes from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box.
- A range or date input's own attributes never count as its part (R346-1). `_parts` tested the node it was given before that node's shadow tree. `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track: the value moved 9 of 10 in real Chrome while abx printed ok. `first_part` shares the walk, so `<input type=date role=spinbutton>` was pressed in its box and the press missed its first part. `_parts` now yields only nodes below the one it is given, which fixes both callers.
- `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`.

### Tests

- `abx/tests/test_range_click.py` uses a fake Chrome. The press lands inside the thumb's box (low end, high end, vertical, a custom thumb larger than its input). A range under a named dialog is still refused, naming it.
- The cropped-thumb tests cover click and hover. On the branch's `page.py` before the fix, 24 of 40 fail with `NotClickable: covered by body`.
- The tests for an input whose own attributes match a part are 21 of 21 red on the unfixed `page.py` (`rvf1-coder/red.txt`).
- Both later test commits add lines only.
- The diff adds 195 lines to `abx/tests/test_range_click.py` and 18 to `abx/tests/test_type.py`.

### Docs

The diff changes `DECISIONS.md` (+52), `DESIGN-abx.md` (10 lines) and `TELLS.md` (2 lines, C3).

### Files the commits name that the diff summary lacks

The commit messages describe changes to files that the diff summary outside `evidence/` does not list:

- `stealth-check/t_abx.py` checks 219-221 on `stealth-check/www/rangethumb.html`: value unchanged with no input/change event, range focused, one trusted mousedown inside the thumb box (read test-side from the UA shadow tree).
- `probe.js` logs each mousedown's `isTrusted`.
- `skills/browser/SKILL.md` is in the fix commit's docs list.

### Evidence

The evidence commits under `evidence/` hold the coder and verifier evidence for round 1 and each fix wave, and two rounds of code review. The last one holds the gatekeeper report, the gates and the rebased unit run (0fabc19f).


## P1 candidate B

Fixes #346.

A click on a native range input now presses the thumb, so the value stays. On main, `click_node` took its press point from the input's whole box, which is a point on the track, and Chrome moved the thumb there. The value changed in 23 of 25 clicks on `rangethumb.html`.

### Changes

All code changes are in `abx/abx/page.py`.

- **Press point.** The point comes from the thumb's box. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, as `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- **Cropped thumb (r1-verifier V346-1).** A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part, which Chrome hit-tests to `<body>`. Click and hover failed with `covered by body`. The point is now drawn from the part of the thumb's box inside the input's box. With no overlap, it's drawn from the thumb's box.
- **Input's own attributes (R346-1).** `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`. `_parts` tested the node it was given before that node's shadow tree, so `<input type=range id=thumb>` stood in for its own thumb and the click pressed anywhere on the track. In real Chrome, the value moved in 9 of 10 clicks while abx printed `ok`. `_parts` now yields only nodes below the one it's given.

The `_parts` change also affects date inputs. `<input type=date role=spinbutton>` was pressed in its box instead of its first part, and the same change fixes it.

### Tests

Tests are in `abx/tests/test_range_click.py` and `abx/tests/test_type.py`. With a fake Chrome, they cover the following cases:

- The press lands inside the thumb's box: low end, high end, vertical, and a custom thumb larger than its input.
- A range under a named dialog is still refused, and the refusal names the dialog.
- Click and hover on a range whose thumb is cropped. Before `f8c89109`, 24 of 40 failed with `NotClickable: covered by body`.
- An input whose own attributes match a part. On the unfixed `page.py`, 21 of 21 were red (`rvf1-coder/red.txt`).

### Docs and evidence

- `DECISIONS.md`, `DESIGN-abx.md`, and `TELLS.md` (C3) are updated.
- `evidence/` holds the coder and verifier runs, two rounds of code review, and the gatekeeper report with the gates and the rebased unit run.

### Check before merging

The messages of the first two commits also name `stealth-check/t_abx.py` checks 219-221, `probe.js`, and `skills/browser/SKILL.md`. The diff summary outside `evidence/` doesn't list those files.


## P1 candidate C

A click on a native range input now presses its thumb, so the value stays (#346). On main, `click_node` took its press point from the input's whole box, a point on the track, and Chrome moved the thumb there: the value changed in 23 of 25 clicks on `rangethumb.html`.

### What changed

All code changes are in `abx/abx/page.py`.

- **Press point comes from the thumb's box** (51929195). The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main. `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`.
- **The point stays inside the input's box** (f8c89109, r1-verifier V346-1). A custom thumb larger than its range and cropped by an `overflow:hidden` box got a point in the cropped part, which Chrome hit-tests to `<body>`, so click and hover failed with `covered by body`. The point is now drawn from the part of the thumb's box inside the input's box, or from the thumb's box if there is no overlap.
- **An input's own attributes never stand in for its part** (2d6db984, review R346-1). `_parts` tested the node it was given before that node's shadow tree. This fixes both callers, because `_parts` now yields only nodes below the one it is given:
  - `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track. The value moved 9 of 10 times in real Chrome while abx printed ok.
  - `<input type=date role=spinbutton>` was pressed in its box when the press belonged on its first part.

### Tests

- `abx/tests/test_range_click.py` (new) runs against a fake Chrome. The press lands inside the thumb's box at the low end, at the high end, on a vertical range, and on a custom thumb larger than its input. A range under a named dialog is still refused, naming the dialog.
- The cropped-thumb tests for click and hover failed 24 of 40 before the fix that keeps the press point inside the input's box (f8c89109), with `NotClickable: covered by body`.
- The own-attribute tests failed 21 of 21 on the unfixed `page.py` (`rvf1-coder/red.txt`).
- `abx/tests/test_type.py` gains 18 lines.

The commit messages record these red runs but do not quote the passing ones. The last commit on the branch (0fabc19f) adds the gatekeeper report, gates and rebased unit run under `evidence/`.

### Worth a glance

- `DECISIONS.md` gains 52 lines; `DESIGN-abx.md` and `TELLS.md` (C3) are updated.
- The commit messages also name `skills/browser/SKILL.md`, `stealth-check/t_abx.py` checks 219-221, `stealth-check/www/rangethumb.html` and a `probe.js` change. None of these appear in the diff summary outside `evidence/`.


## P1 candidate D

A click on a native range input now presses its thumb, so the value stays (#346). Before, `click_node` took its press point from the input's whole box, a point on the track, and Chrome moved the thumb there: main changed the value in 23 of 25 clicks on `rangethumb.html`.

### Changes in `abx/abx/page.py`

- **Press point from the thumb.** The point comes from the thumb's box: the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, as `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- **Point kept inside the input's box** (r1-verifier V346-1). A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part, which Chrome hit-tests to `<body>`, so click and hover failed "covered by body". The point is now drawn from the part of the thumb's box inside the input's box; with no overlap, from the thumb's box.
- **An input is never its own part** (review R346-1). `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`. It tested the node it was given before that node's shadow tree, with two effects:
  - `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track. The value moved 9 of 10 in real Chrome while abx printed ok.
  - `<input type=date role=spinbutton>` was pressed in its box instead of its first part.

  `_parts` now yields only nodes below the one it is given, which fixes both callers.

### Tests

`abx/tests/test_range_click.py` (+195) and `abx/tests/test_type.py` (+18), with a fake Chrome:

- The press lands inside the thumb's box: low end, high end, vertical, and a custom thumb larger than its input.
- A range under a named dialog is still refused, naming the dialog.
- Click and hover on a range whose thumb is cropped: 24 of 40 failed with `NotClickable: covered by body` before the fix.
- An input whose own attributes match a part: 21 of 21 red on the unfixed `page.py` (`rvf1-coder/red.txt`).

### Docs

`DECISIONS.md` (+52), `DESIGN-abx.md`, `TELLS.md` (C3).

### One thing to check

The first two commit messages also name `stealth-check/t_abx.py` checks 219-221 on `stealth-check/www/rangethumb.html`, a `probe.js` change, and `skills/browser/SKILL.md`. The diff summary outside `evidence/` lists none of those files.


## P1 candidate E

A click on a native range input now presses the thumb, so the value stays (#346).

On main, `click_node` took its press point from the input's whole box, a point on the track, and Chrome moved the thumb there. The value changed in 23 of 25 clicks on `rangethumb.html`.

### Changes in `abx/abx/page.py`

- **Press point from the thumb's box.** The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree. `thumb` finds it with the allowlisted `DOM.describeNode`, as `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- **Press point inside the input's box.** The point is drawn from the part of the thumb's box inside the input's box. With no overlap, it is drawn from the thumb's box. Before this fix, a custom thumb larger than its range and cropped by an `overflow:hidden` box got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with `covered by body` (r1-verifier V346-1).
- **Part lookup below the input only.** `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`. `_parts` now yields only nodes below the one it is given. Before this fix, `<input type=range id=thumb>` stood in for its own thumb and the click pressed anywhere on the track. The value moved in 9 of 10 clicks in real Chrome while abx printed ok. Through the same walk, `<input type=date role=spinbutton>` was pressed in its box; it is now pressed in its first part (code review finding R346-1).

### Tests

- `abx/tests/test_range_click.py` (new, 195 lines) uses a fake Chrome. The press lands inside the thumb's box at the low end, at the high end, on a vertical range, and with a custom thumb larger than its input. A range under a named dialog is still refused, and the refusal names the dialog.
- The cropped-thumb tests for click and hover failed 24 of 40 on the branch's `page.py` before the fix, with `NotClickable: covered by body`.
- The tests for an input whose own attributes match a part were 21 of 21 red on the unfixed `page.py` (`rvf1-coder/red.txt`).
- `abx/tests/test_type.py` gains 18 lines.

### Docs and evidence

- `DESIGN-abx.md`, `TELLS.md` (C3), and `DECISIONS.md` are updated.
- `evidence/` holds the coder and verifier evidence, both code reviews, and the gatekeeper report with the gates and the rebased unit run.


## P1 candidate F

A click on a native range input now presses its thumb, so the value stays (#346). On main, `click_node` took its press point from the input's whole box, a point on the track, and Chrome moved the thumb there: the value changed in 23 of 25 clicks on `rangethumb.html`.

### What changed

All code changes are in `abx/abx/page.py`.

- **Press point comes from the thumb's box** (51929195). The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main. `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`.
- **The point stays inside the input's box** (f8c89109, r1-verifier V346-1). A custom thumb larger than its range and cropped by an `overflow:hidden` box got a point in the cropped part, which Chrome hit-tests to `<body>`, so click and hover failed with `covered by body`. The point is now drawn from the part of the thumb's box inside the input's box, or from the thumb's box if there is no overlap.
- **An input's own attributes never stand in for its part** (2d6db984, review R346-1). `_parts` tested the node it was given before that node's shadow tree. This fixes both callers, because `_parts` now yields only nodes below the one it is given:
  - `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track. The value moved 9 of 10 times in real Chrome while abx printed ok.
  - `<input type=date role=spinbutton>` was pressed in its box instead of its first part.

### Tests

- `abx/tests/test_range_click.py` (new) runs against a fake Chrome. The press lands inside the thumb's box at the low end, at the high end, on a vertical range, and on a custom thumb larger than its input. A range under a named dialog is still refused, naming the dialog.
- The cropped-thumb tests for click and hover failed 24 of 40 before f8c89109, with `NotClickable: covered by body`.
- The own-attribute tests failed 21 of 21 on the unfixed `page.py` (`rvf1-coder/red.txt`).
- `abx/tests/test_type.py` gains 18 lines.

The commit messages record these red runs but do not quote the passing ones. The last commit, 0fabc19f, adds the gatekeeper report, gates and rebased unit run under `evidence/`.

### Worth a glance

- `DECISIONS.md` gains 52 lines; `DESIGN-abx.md` and `TELLS.md` (C3) are updated.
- The commit messages also name `skills/browser/SKILL.md`, `stealth-check/t_abx.py` checks 219-221, `stealth-check/www/rangethumb.html` and a `probe.js` change. None of these appear in the diff summary outside `evidence/`.


## P1 candidate G

Fixes #346: a click on a native range input moved its value. abx pressed the middle of the input's box, which is a point on the track, and Chrome moved the thumb there. On `rangethumb.html`, main changed the value in 23 of 25 clicks.

### Change (`abx/abx/page.py`)

- **Press the thumb.** `click_node` now takes its press point from the thumb's box. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main. `_spinbuttons` becomes `_parts(node, name, value)`, which `first_part` and the thumb lookup share.
- **Cropped thumbs (fix wave 1, r1-verifier V346-1).** A custom thumb larger than its range and cropped by an `overflow:hidden` box got a point in the cropped part. Chrome hit-tested that point to `<body>`, so click and hover failed with "covered by body". The point is now drawn from the part of the thumb's box that lies inside the input's box. If the two boxes don't overlap, the thumb's whole box is used.
- **Input's own attributes (review fix wave 1, R346-1).** `_parts` tested the node it was given before that node's shadow tree, so the input itself could be taken for its own part:
  - `<input type=range id=thumb>` stood in for its own thumb. In real Chrome the value moved in 9 of 10 clicks while abx printed ok.
  - `<input type=date role=spinbutton>` was pressed in its own box instead of its first part.

  `_parts` now yields only nodes below the one it is given, which fixes both callers.

### Tests

- `abx/tests/test_range_click.py` (new) uses a fake Chrome. It checks that the press lands inside the thumb's box for the low end, the high end, a vertical range and a custom thumb larger than its input. It also checks that a range under a named dialog is still refused with the dialog named, and it covers cropped thumbs and an input whose own attributes match a part.
- `abx/tests/test_type.py` gets tests for the same own-attributes case.
- Each test wave was red on the unfixed `page.py` before its fix: 24 of 40 for cropped thumbs, 21 of 21 for own attributes.

### Docs

`DESIGN-abx.md`, `TELLS.md` (C3), `DECISIONS.md`.


## P1 candidate H

A click on a native range input now presses the input's thumb, so the value stays (#346).

### What was wrong

`click_node` took its press point from the input's whole box, a point on the track, and Chrome moved the thumb there. On main, the value changed in 23 of 25 clicks on `rangethumb.html`.

### What changes

- **The press point comes from the thumb's box.** The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree. `Tab.thumb` finds it with the allowlisted `DOM.describeNode`, as `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main (51929195).
- **The press point stays inside the input's box.** A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part, which Chrome hit-tests to `<body>`. Click and hover failed with "covered by body". The point is now drawn from the part of the thumb's box inside the input's box. With no overlap, it is drawn from the thumb's box (verifier finding V346-1, f8c89109).
- **An input's own attributes never match its part.** `_parts` tested the node it was given before that node's shadow tree. So `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track. In real Chrome the value moved 9 of 10 times while abx printed ok. `first_part` shares the walk, so `<input type=date role=spinbutton>` was pressed in its own box and its first part was missed. `_parts` now yields only nodes below the one it is given, which fixes both callers (review finding R346-1, 2d6db984).
- **`_spinbuttons` becomes `_parts(node, name, value)`.** `first_part` and `thumb` share it.

### Tests

- `abx/tests/test_range_click.py` runs against a fake Chrome. The press lands inside the thumb's box at the low end, at the high end, on a vertical range, and on a custom thumb larger than its input. A range under a named dialog is still refused, and the refusal names the dialog.
- The cropped-thumb tests cover click and hover. On the branch's `page.py` before the fix, 24 of 40 failed with `NotClickable: covered by body`.
- The tests for an input whose own attributes match a part were 21 of 21 red on the unfixed `page.py` (`rvf1-coder/red.txt`).
- `stealth-check/t_abx.py` checks 219-221 run on `stealth-check/www/rangethumb.html`. They check that the value is unchanged with no input/change event, that the range is focused, and that one trusted mousedown lands inside the thumb box. The test reads the thumb box from the UA shadow tree. `probe.js` logs each mousedown's `isTrusted`.

### Files outside `evidence/`

```
 DECISIONS.md                  |  52 +
 DESIGN-abx.md                 |  10 +-
 TELLS.md                      |   2 +-
 abx/abx/page.py               |  43 +-
 abx/tests/test_range_click.py | 195 +
 abx/tests/test_type.py        |  18 +
```

The commit messages also name `skills/browser/SKILL.md`, `probe.js` and the stealth-check files. This diff summary does not list them.

The `TELLS.md` change is in section C3.

### Evidence

`evidence/` holds the coder and verifier records for round 1, fix wave 1 and review fix wave 1. It also holds two code review rounds and the gatekeeper report with the gates and the rebased unit run.


## P1 candidate I

A click on a native range input now presses the input's thumb, so the value stays (#346).

`click_node` took its press point from the input's whole box, which is a point on the track, and Chrome moved the thumb there. On main the value changed in 23 of 25 clicks on `rangethumb.html`.

### Changes

All code changes are in `abx/abx/page.py`.

1. **The press point comes from the thumb's box.** The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, as `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main. `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`.
2. **The point stays inside the input's box** (verifier finding V346-1). A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with "covered by body". The point is now drawn from the part of the thumb's box inside the input's box, or from the thumb's box when the two don't overlap.
3. **`_parts` yields only nodes below the one it is given** (review finding R346-1). It used to test the given node before that node's shadow tree, so `<input type=range id=thumb>` stood in for its own thumb and the click pressed anywhere on the track. The value moved 9 of 10 in real Chrome while abx printed ok. `first_part` shares the walk, so `<input type=date role=spinbutton>` was pressed in its box instead of its first part. This one change fixes both callers.

### Tests

- `abx/tests/test_range_click.py` uses a fake Chrome to check that the press lands inside the thumb's box: low end, high end, vertical, and a custom thumb larger than its input. A range under a named dialog is still refused, with the dialog named.
- The tests for changes 2 and 3 were committed before each fix and were red without it. For the cropped thumb, 24 of 40 failed with `NotClickable: covered by body`. For an input whose own attributes match a part, 21 of 21 failed on the unfixed `page.py` (`rvf1-coder/red.txt`).

### Files outside `evidence/`

```
 DECISIONS.md                  |  52 +
 DESIGN-abx.md                 |  10 +-
 TELLS.md                      |   2 +-
 abx/abx/page.py               |  43 +-
 abx/tests/test_range_click.py | 195 +
 abx/tests/test_type.py        |  18 +
```

The commit messages also name `stealth-check/t_abx.py` checks 219-221, `stealth-check/www/rangethumb.html`, `probe.js` and `skills/browser/SKILL.md`. The diff summary above does not list those files.

The coder, verifier, code review and gatekeeper evidence is in the branch's evidence commits.


---

# P2

## P2 TASK

Context: Task: write a reply to the owner, who asked in chat: "Where's loop 5 at, and do you need anything from me?" Readers: the owner, one person, reading on a phone. The material is the coordinator's raw notes.
Source: loop-5 notes assembled from `git log` on main, DECISIONS.md and evidence/INDEX.md row L5-P1

```
loop 5 (burn-down), notes as of 2026-12-19 11:14 +0800
merged on main (commit, time +0800, title, issue, PR):
  e1c12349 01:23 test(abx): check SKILL.md's act-command list against the parser (#197) PR #367
  2c4ac472 02:19 fix(type): date recipe without a field before it, part lookup after the pacer's wait (#313) PR #368, lane B
  3ca93db0 03:05 feat(type): --settle waits for the page after the last key (#345) PR #369, lane A
  dd3b3f3b 07:18 fix(click): press a native range input's thumb, so the value stays (#346) PR #373
  84774172 09:39 feat(tabs): list the agent's own tab chain, current tab marked (#350) PR #375
  149e4ccf 11:14 fix(abx): a page still loading from a slow site is not handed off as hung (#235) PR #333
deferred at merge:
  #313: three nits and the browser proof -> #370, #371
  #345: two verifier nits -> #372
  #350: five nits -> #377
  #235: three nits -> #378
#235 unproven: 9 focus and frontmost checks not exercised (screen locked). Report says this PR needs one unlocked t_abx.py run on main.
lane A2 trial (L5-P1) success measures: wall-hours per counted attempt at least 30% below loop 4's; zero "SETUP ERROR: port" lines; at most 2 flake comments on #340; nothing listening on 9335 or 9350 afterwards. Otherwise revert to a serial lane A.
  not computed yet for loop 5.
```


## P2 candidate A

Loop 5 has six fixes merged on main as of 11:14 +0800 today. I need one thing from you: the slow-site fix (#235) needs one `t_abx.py` run on main with the screen unlocked. The screen was locked, so 9 focus and frontmost checks were not exercised and that fix is unproven.

Merged, times in +0800:

- 01:23: a test checks SKILL.md's act-command list against the parser (#197, PR #367)
- 02:19: the date recipe works without a field before it, and the part lookup runs after the pacer's wait (#313, PR #368, lane B)
- 03:05: `--settle` waits for the page after the last key (#345, PR #369, lane A)
- 07:18: a click on a native range input presses its thumb, so the value stays (#346, PR #373)
- 09:39: `tabs` lists the agent's own tab chain with the current tab marked (#350, PR #375)
- 11:14: a page still loading from a slow site is no longer handed off as hung (#235, PR #333)

Deferred at merge:

- Date recipe: three nits and the browser proof (#370, #371)
- `--settle`: two verifier nits (#372)
- Tab list: five nits (#377)
- Slow-site fix: three nits (#378)

The lane A2 trial (L5-P1) has no result yet. Its success measures are not computed for loop 5. The measures are:

- wall-hours per counted attempt at least 30% below loop 4's
- zero "SETUP ERROR: port" lines
- at most 2 flake comments on #340
- nothing listening on 9335 or 9350 afterwards

If any of them fails, lane A reverts to serial.


## P2 candidate B

Six PRs are merged on main as of 11:14 +0800, and I need one thing from you: the screen unlocked for one `t_abx.py` run on main.

That run is for #235 (PR #333). Its 9 focus and frontmost checks were not exercised because the screen was locked, so it is merged but unproven.

Merged, oldest first:

- #197 (PR #367): test that checks SKILL.md's act-command list against the parser.
- #313 (PR #368): date recipe without a field before it, and part lookup after the pacer's wait. Three nits and the browser proof are deferred to #370 and #371.
- #345 (PR #369): `--settle` waits for the page after the last key. Two verifier nits are deferred to #372.
- #346 (PR #373): a click presses a native range input's thumb, so the value stays.
- #350 (PR #375): tabs lists the agent's own tab chain, with the current tab marked. Five nits are deferred to #377.
- #235 (PR #333): a page still loading from a slow site is not handed off as hung. Three nits are deferred to #378.

The lane A2 trial (L5-P1) is not scored yet. Its success measures have not been computed for loop 5, so whether A2 stays or we revert to a serial lane A is still open.


## P2 candidate C

Loop 5 has six PRs merged on main as of 11:14 (+0800) today, and I need one thing from you.

**What I need:** one `t_abx.py` run on main with the screen unlocked. The slow-site loading fix (issue #235, PR #333) merged with 9 focus and frontmost checks not exercised because the screen was locked, so it is still unproven.

**Merged:**
- Test that checks SKILL.md's act-command list against the parser (issue #197, PR #367)
- Date recipe fix for `type` (issue #313, PR #368)
- `type --settle` (issue #345, PR #369)
- Range-input click fix (issue #346, PR #373)
- Tabs list (issue #350, PR #375)
- A page still loading from a slow site is no longer handed off as hung (issue #235, PR #333)

**Deferred at merge:**
- Date recipe fix (issue #313): three nits and the browser proof → follow-ups (#370, #371)
- `type --settle` (issue #345): two verifier nits → follow-up (#372)
- Tabs list (issue #350): five nits → follow-up (#377)
- Slow-site loading fix (issue #235): three nits → follow-up (#378)

**Lane A2 trial (L5-P1):** the success measures aren't computed yet for loop 5, so there is no call yet on keeping it or reverting to a serial lane A.


## P2 candidate D

Loop 5 has six PRs merged on main as of 11:14 (+0800) today, and I need one thing from you.

**What I need:** one `t_abx.py` run on main with the screen unlocked. #235 merged with 9 focus and frontmost checks not exercised because the screen was locked, so it is still unproven.

**Merged:**
- #197 (PR #367): test that checks SKILL.md's act-command list against the parser
- #313 (PR #368): date recipe fix for `type`
- #345 (PR #369): `type --settle`
- #346 (PR #373): range-input click fix
- #350 (PR #375): tabs list
- #235 (PR #333): a page still loading from a slow site is no longer handed off as hung

**Deferred at merge:**
- #313: three nits and the browser proof → #370, #371
- #345: two verifier nits → #372
- #350: five nits → #377
- #235: three nits → #378

**Lane A2 trial (L5-P1):** the success measures aren't computed yet for loop 5, so there is no call yet on keeping it or reverting to a serial lane A.


## P2 candidate E

Loop 5 status as of 11:14 today (+0800): 6 PRs are merged on main.

- #367: SKILL.md's act-command list is checked against the parser (#197)
- #368: date recipe fix (#313)
- #369: `--settle` for type (#345)
- #373: range click presses the thumb (#346)
- #375: tabs lists the agent's own tab chain (#350)
- #333: a slow-loading page is no longer handed off as hung (#235)

I deferred the nits to follow-up issues: #370, #371, #372, #377 and #378. #313's browser proof is also deferred, to #370/#371.

There's one thing that might need you. #235 isn't proven yet: 9 focus and frontmost checks weren't exercised because the screen was locked. Its report says it needs one unlocked `t_abx.py` run on main.

The lane A2 trial (L5-P1) hasn't been scored for loop 5 yet, so there's no keep-or-revert call on it so far.


## P2 candidate F

Six PRs are merged on main as of 11:14 today (+0800). I need one thing from you: a `t_abx.py` run on main with the screen unlocked.

That run is for #235 (PR #333). The screen was locked, so 9 focus and frontmost checks were not exercised and the fix is unproven. Its report says one unlocked run on main is what it needs.

Merged, in order:

- #197 (PR #367): test that checks SKILL.md's act-command list against the parser
- #313 (PR #368): type, date recipe without a field before it, part lookup after the pacer's wait
- #345 (PR #369): type, `--settle` waits for the page after the last key
- #346 (PR #373): click presses a native range input's thumb, so the value stays
- #350 (PR #375): tabs lists the agent's own tab chain, current tab marked
- #235 (PR #333): a page still loading from a slow site is not handed off as hung

Deferred at merge:

- #313: three nits and the browser proof, now #370 and #371
- #345: two verifier nits, now #372
- #350: five nits, now #377
- #235: three nits, now #378

The lane A2 trial (L5-P1) is not judged yet. I haven't computed its success measures for loop 5. If they aren't met, we revert to a serial lane A.


## P2 candidate G

Loop 5 (burn-down) has six PRs merged on main as of 2026-12-19 11:14 +0800. I need one thing from you.

**The ask:** the slow-site fix (#235) is unproven. The screen was locked, so 9 focus and frontmost checks were not exercised. The report says this PR needs one unlocked `t_abx.py` run on main.

Merged, oldest first:

- 01:23: a test checks SKILL.md's act-command list against the parser (#197, PR #367)
- 02:19: date recipe without a field before it, and part lookup after the pacer's wait (#313, PR #368, lane B)
- 03:05: `--settle` waits for the page after the last key (#345, PR #369, lane A)
- 07:18: a click presses a native range input's thumb, so the value stays (#346, PR #373)
- 09:39: `tabs` lists the agent's own tab chain, with the current tab marked (#350, PR #375)
- 11:14: a page still loading from a slow site is no longer handed off as hung (#235, PR #333)

Deferred at merge:

- Date recipe (#313): three nits and the browser proof, now in #370 and #371
- `--settle` (#345): two verifier nits, now in #372
- Tab list (#350): five nits, now in #377
- Slow site (#235): three nits, now in #378

The lane A2 trial (L5-P1) is not scored yet. None of its four success measures has been computed for loop 5. If any measure misses, lane A reverts to serial.


## P2 candidate H

Loop 5 (burn-down) has six PRs merged on main as of 2026-12-19 11:14 +0800.

Yes, one thing: the slow-site fix needs one unlocked `t_abx.py` run on main, per its report (#235, PR #333). That fix is unproven. Its 9 focus and frontmost checks were not exercised because the screen was locked.

**Merged** (times +0800)

- 01:23 A test checks SKILL.md's act-command list against the parser (#197, PR #367)
- 02:19 `type` fix: date recipe without a field before it, part lookup after the pacer's wait (#313, PR #368, lane B)
- 03:05 `type --settle` waits for the page after the last key (#345, PR #369, lane A)
- 07:18 A click presses a native range input's thumb, so the value stays (#346, PR #373)
- 09:39 Tabs: list the agent's own tab chain, current tab marked (#350, PR #375)
- 11:14 A page still loading from a slow site is not handed off as hung (#235, PR #333)

**Deferred at merge**

- Date recipe fix: three nits and the browser proof (#370, #371)
- `--settle`: two verifier nits (#372)
- Tab chain list: five nits (#377)
- Slow-site fix: three nits (#378)

**Lane A2 trial (L5-P1)**

The success measures are not computed yet for loop 5. The measures are:

- wall-hours per counted attempt at least 30% below loop 4's
- zero `SETUP ERROR: port` lines
- at most 2 flake comments on #340
- nothing listening on 9335 or 9350 afterwards

Otherwise, revert to a serial lane A.


## P2 candidate I

Six PRs are merged on main as of 11:14 +0800, and I need one thing from you.

**What I need:** #235 (PR #333) merged unproven. Its 9 focus and frontmost checks weren't exercised because the screen was locked. The report says it needs one `t_abx.py` run on main with the screen unlocked.

**Merged:**

- #197 (PR #367): test that checks SKILL.md's act-command list against the parser
- #313 (PR #368): date recipe fix for `type`
- #345 (PR #369): `type --settle`
- #346 (PR #373): range input click fix
- #350 (PR #375): `tabs` lists the agent's own tab chain
- #235 (PR #333): a page still loading from a slow site is not handed off as hung

**Deferred at merge:**

- #313: three nits and the browser proof, now #370 and #371
- #345: two verifier nits, now #372
- #350: five nits, now #377
- #235: three nits, now #378

**Lane A2 trial (L5-P1):** I haven't computed the success measures for loop 5 yet, so whether to keep A2 or revert to a serial lane A is still open.


---

# P3

## P3 TASK

Context: Task: write the body of a new GitHub issue for this bug, so a coder agent can pick it up. Readers: the coder agent and the project owner. The material is the code reviewer's finding and its reproduction.
Source: evidence/issues/350-tabs-list/r1-review/verdict.json (finding RV350-1) and repro-closed-current.txt

```
finding: RV350-1   severity: nit   lens: correctness   (code review round 1 of PR #375, issue #350; deferred at merge)
location: abx/abx/cli.py:596-597
claim: cmd_tabs indexes pages[self.tab.target_id] without checking that the current tab is still in the second
  Target.getTargets answer. If the tab closes between attach's target list and cmd_tabs's (a login popup that closes
  itself), the agent gets `error: KeyError: 'C'`, exit 1, which tells it nothing. The window is a few milliseconds
  wide, so this is rare; it reports no false success.
evidence: repro-closed-current.txt (fake browser whose second target list lacks the current tab C: prints
  `error: KeyError: 'C'`, exit 1)
reproduced: true
fix: Raise a Fail with a plain message (for example `this tab was closed; run the command again`) when chain[0] is
  not in pages, or fold it into the follow-up issue.
```

repro-closed-current.txt:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```


## P3 candidate A

`abx tabs` prints `error: KeyError: 'C'` and exits 1 if the current tab closes while the command runs. The error tells the agent nothing about what happened or what to do next.

This is finding RV350-1 from code review round 1 of PR #375 (issue #350), deferred at merge. Severity: nit.

### Cause

`cmd_tabs` indexes `pages[self.tab.target_id]` at `abx/abx/cli.py:596-597` without checking that the current tab is still in the second `Target.getTargets` answer. If the tab closes between attach's target list and `cmd_tabs`'s, the lookup raises `KeyError`. A login popup that closes itself is one way this happens.

### Impact

The window is a few milliseconds wide, so this is rare. It reports no false success: the command fails, but with a useless message.

### Reproduction

The repro uses a fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

The output is saved in `evidence/issues/350-tabs-list/r1-review/repro-closed-current.txt`. The reviewer reproduced it.

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.


## P3 candidate B

### `abx tabs` crashes with `KeyError` if the current tab closes mid-command

`cmd_tabs` (`abx/abx/cli.py:596-597`) indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer. The tab can close between attach's target list and `cmd_tabs`'s list, for example a login popup that closes itself. When that happens, the agent gets this, which tells it nothing:

```
error: KeyError: 'C'
```

and exit 1.

The window is a few milliseconds wide, so this is rare. It reports no false success.

### Reproduction

The repro uses a fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

Script and output: `evidence/issues/350-tabs-list/r1-review/repro-closed-current.py` and `repro-closed-current.txt`.

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

This is finding RV350-1 (severity nit, correctness lens) from code review round 1 of PR #375 for #350. It was deferred at merge. Details: `evidence/issues/350-tabs-list/r1-review/verdict.json`.


## P3 candidate C

`abx tabs` prints `error: KeyError: 'C'` and exits 1 if the current tab closes while the command runs. The error tells the agent nothing about what happened or what to do next.

This is finding RV350-1 from code review round 1 of PR #375 (issue #350), deferred at merge. Severity: nit.

### Cause

`cmd_tabs` indexes `pages[self.tab.target_id]` at `abx/abx/cli.py:596-597` without checking that the current tab is still in the second `Target.getTargets` answer. If the tab closes between attach's target list and `cmd_tabs`'s, the lookup raises `KeyError`. A login popup that closes itself is one way this happens.

### Impact

The window is a few milliseconds wide, so this is rare. It reports no false success: the command fails, but with a useless message.

### Reproduction

The repro uses a fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

The output is saved in `evidence/issues/350-tabs-list/r1-review/repro-closed-current.txt`. The reviewer reproduced it.

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.


## P3 candidate D

`cmd_tabs` fails with a bare `KeyError` when the current tab closes while the command runs. The agent sees `error: KeyError: 'C'` and exit 1, which tells it nothing.

### Cause

At `abx/abx/cli.py:596-597`, `cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer. If the tab closes between attach's target list and `cmd_tabs`'s, the lookup fails. A login popup that closes itself is one way this happens.

### Reproduce

The script uses a fake browser whose second target list lacks the current tab `C`.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Severity

Nit. The window is a few milliseconds wide, so this is rare, and it reports no false success.

### Origin

Finding RV350-1 (correctness) from code review round 1 of PR #375, issue #350. The reviewer reproduced it, and it was deferred at merge. The finding is in `evidence/issues/350-tabs-list/r1-review/verdict.json` and the repro output in `repro-closed-current.txt`.


## P3 candidate E

`cmd_tabs` fails with `error: KeyError: 'C'` (exit 1) when the current tab closes between attach's target list and its own.

### What happens

`cmd_tabs` (`abx/abx/cli.py:596-597`) indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer. If the tab closes between attach's target list and `cmd_tabs`'s (for example, a login popup that closes itself), the agent gets a raw `KeyError` and exit 1, which tells it nothing.

### Reproduce

The script uses a fake browser whose second target list lacks the current tab `C`.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Fix wanted

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Severity

Nit (correctness). The window is a few milliseconds wide, so this is rare, and it reports no false success.

### Origin

Finding RV350-1 from code review round 1 of PR #375 (issue #350), reproduced by the reviewer and deferred at merge. See `evidence/issues/350-tabs-list/r1-review/verdict.json` and `repro-closed-current.txt` in the same directory.


## P3 candidate F

When the current tab closes just before `cmd_tabs` lists the targets, the agent gets `error: KeyError: 'C'` and exit 1. That message tells the agent nothing.

### Cause

`cmd_tabs` indexes `pages[self.tab.target_id]` at `abx/abx/cli.py:596-597`. It does not check that the current tab is still in the second `Target.getTargets` answer. If the tab closes between attach's target list and `cmd_tabs`'s target list, the lookup raises `KeyError`. A login popup that closes itself does this.

### Impact

The severity is nit. The window is a few milliseconds wide, so the failure is rare. It reports no false success.

### Reproduce

The repro uses a fake browser whose second target list lacks the current tab `C`.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

The saved output is in `evidence/issues/350-tabs-list/r1-review/repro-closed-current.txt`. The reviewer reproduced the bug.

### Suggested fix

Raise a `Fail` with a plain message when `chain[0]` is not in `pages`. One example message: `this tab was closed; run the command again`.

### Origin

Code review round 1 of the tab list change (PR #375, issue #350) found this under the correctness lens. It was deferred at merge. The finding is RV350-1 in `evidence/issues/350-tabs-list/r1-review/verdict.json`.


## P3 candidate G

`abx tabs` prints `error: KeyError: 'C'` and exits with 1 when the current tab closes while the command runs. The message tells the agent nothing about what happened or what to do next.

### Cause

`cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer (`abx/abx/cli.py:596-597`). If the tab closes between attach's target list and `cmd_tabs`'s target list, the lookup raises `KeyError`. A login popup that closes itself is one way this happens.

### Reproduce

The repro uses a fake browser whose second target list lacks the current tab, `C`.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Severity

Nit. The window is a few milliseconds wide, so the failure is rare, and it reports no false success.

### Origin

Finding RV350-1 from code review round 1 of PR #375 (issue #350), deferred at merge. The finding and its reproduction are in `evidence/issues/350-tabs-list/r1-review/verdict.json` and `repro-closed-current.txt`.


## P3 candidate H

`cmd_tabs` fails with `error: KeyError: 'C'` and exit 1 when the current tab closes between attach's target list and `cmd_tabs`'s own. The message tells the agent nothing.

### Cause

`cmd_tabs` indexes `pages[self.tab.target_id]` at `abx/abx/cli.py:596-597` without checking that the current tab is still in the second `Target.getTargets` answer.

### When it happens

The current tab has to close between the two target lists. A login popup that closes itself does this. The window is a few milliseconds wide, so the failure is rare. It reports no false success.

### Reproduce

The repro runs a fake browser whose second target list lacks the current tab `C`.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

The finding is marked reproduced.

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`. The finding also offers folding this into the follow-up issue.

### Origin

Code review round 1 of the tabs list PR raised this as a nit under the correctness lens, and it was deferred at merge (finding RV350-1, PR #375, issue #350). The evidence is in `evidence/issues/350-tabs-list/r1-review/`: `verdict.json` and `repro-closed-current.txt`.


## P3 candidate I

`cmd_tabs` prints `error: KeyError: 'C'` and exits 1 when the current tab closes between two target lists. The message tells the agent nothing about what happened or what to do next.

### Cause

`cmd_tabs` indexes `pages[self.tab.target_id]` at `abx/abx/cli.py:596-597` without checking that the current tab is still in the second `Target.getTargets` answer. If the tab closes between attach's target list and `cmd_tabs`'s target list, the lookup raises `KeyError`. A login popup that closes itself is one such tab.

### Impact

Severity is nit. The window is a few milliseconds wide, so the failure is rare, and it reports no false success.

### Reproduce

The reproduction uses a fake browser whose second target list lacks the current tab `C`. It reproduced in the code review.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

Code review round 1 of the tab-list PR (PR #375, issue #350) raised this as finding RV350-1 under the correctness lens. It was deferred at merge. The finding is in `evidence/issues/350-tabs-list/r1-review/verdict.json`, and the reproduction output is in `repro-closed-current.txt`.


---

# P4

## P4 TASK

Context: Task: write the "Proof" section of a REPORT.md for a change that adds a second browser lane (A2) with its own integration ports, so two integration runs can share one machine. Readers: the project owner, checking the claim that the two lanes ran at the same time with no port clash. The material is the raw output the runs saved.
Source: evidence/skills-lane-a2/*.txt (raw files)

```
unit.txt:                 $ cd abx && uv run pytest -q
                          769 passed in 75.52s (0:01:15)
node-check.txt:           $ node --version -> v24.15.0
                          $ node --check dev-skills/devel-loop-workflow/scripts/burn-down.js -> exit=0
integration-default.txt:  (default ports, run in parallel with the A2 run)
                          SUMMARY: 215 PASS, 0 FAIL, 6 not exercised, 676 INFO; exit 0
integration-a2.txt:       ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2 (in parallel)
                          SUMMARY: 213 PASS, 2 FAIL, 6 not exercised, 676 INFO; exit 1
integration-a2-rerun.txt: same A2 command, run alone
                          SUMMARY: 215 PASS, 0 FAIL, 6 not exercised, 676 INFO; exit 0
grep "SETUP ERROR" over the three integration files: 0 lines
ports-after.txt:          lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN -> lsof exit=1 (nothing listening)
ports-after-rerun.txt:    same -> lsof exit=1 (nothing listening)
loadavg (sysctl -n vm.loadavg, 1/5/15 min):
  loadavg-before.txt           Fri Dec 18 07:54:12 PST 2026  { 7.52 7.03 5.30 }
  loadavg-during.txt           (20 s into the parallel runs)  { 7.14 6.98 5.32 }
  loadavg-after.txt            Fri Dec 18 08:12:12 PST 2026  { 2.74 3.53 4.33 }
  loadavg-a2-rerun-before.txt  Fri Dec 18 08:12:28 PST 2026  { 2.36 3.40 4.27 }
  loadavg-a2-rerun-after.txt   Fri Dec 18 08:30:25 PST 2026  { 2.58 3.06 3.69 }
screen-state.txt: frontmost com.apple.loginwindow (screen locked); 6 focus, launch and prerender checks per run not exercised
```


## P4 candidate A

### Proof

The default lane and lane A2 ran their integration suites in parallel with no `SETUP ERROR` lines, and nothing was left listening on 9335 or 9336 afterwards. The default run passed. The parallel A2 run failed 2 checks, and the same A2 command passed all of them when run alone. The two failures are not diagnosed here.

Raw files are in `evidence/skills-lane-a2/`.

#### Integration runs

A2 ran with `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

| Run | File | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default ports, in parallel with A2 | `integration-default.txt` | 215 | 0 | 6 | 676 | 0 |
| A2, in parallel with default | `integration-a2.txt` | 213 | 2 | 6 | 676 | 1 |
| A2, alone | `integration-a2-rerun.txt` | 215 | 0 | 6 | 676 | 0 |

- **Port clash:** `grep "SETUP ERROR"` over the three integration files finds 0 lines.
- **Ports afterwards:** `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exited 1 (nothing listening) after the parallel runs (`ports-after.txt`) and after the rerun (`ports-after-rerun.txt`). The check does not cover web port 8871.
- **Not exercised:** in each run, 6 focus, launch and prerender checks were not exercised because the screen was locked. `screen-state.txt` shows frontmost `com.apple.loginwindow`.

#### Machine load

Values are from `sysctl -n vm.loadavg` (1/5/15 min).

| File | When | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

#### Other checks

- **Unit tests** (`unit.txt`): `cd abx && uv run pytest -q` gave 769 passed in 75.52s.
- **Script syntax** (`node-check.txt`): `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exited 0 on node v24.15.0.


## P4 candidate B

### Proof

The default lane and lane A2 ran their integration suites in parallel on one machine. No integration file contains a `SETUP ERROR` line, and nothing was left listening on 9335 or 9336. The parallel A2 run was not clean, though: it had 2 failures and exited 1. The same A2 command run alone passed.

Raw files are in `evidence/skills-lane-a2/`.

#### Integration runs

| File | Run | Result | Exit |
|---|---|---|---|
| `integration-default.txt` | default ports, in parallel with the A2 run | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |
| `integration-a2.txt` | A2, in parallel | 213 PASS, 2 FAIL, 6 not exercised, 676 INFO | 1 |
| `integration-a2-rerun.txt` | same A2 command, run alone | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |

The A2 runs used `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

The summaries above do not say which two checks failed in the parallel A2 run or why.

#### Ports

- `grep "SETUP ERROR"` over the three integration files: 0 lines.
- `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` after the parallel runs (`ports-after.txt`): `lsof exit=1`, nothing listening.
- The same command after the rerun (`ports-after-rerun.txt`): `lsof exit=1`, nothing listening.

The `lsof` check covers 9335 and 9336 only.

#### Load

From `sysctl -n vm.loadavg` (1, 5 and 15 minutes):

| File | When | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

The 1-minute load was 7.52 before the parallel runs and 2.36 before the rerun.

#### Other checks

- Unit (`unit.txt`): `cd abx && uv run pytest -q` gave 769 passed in 75.52s.
- Script syntax (`node-check.txt`): `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` gave exit=0 on node v24.15.0.

#### Not exercised

The screen was locked during the runs (`screen-state.txt`: frontmost `com.apple.loginwindow`). In each run, 6 focus, launch and prerender checks were not exercised.


## P4 candidate C

### Proof

The default lane and lane A2 ran their integration suites in parallel, and none of the three integration files contains a `SETUP ERROR` line. Nothing was listening on 9335 or 9336 after the runs. The parallel A2 run failed 2 checks and exited 1. The same A2 command, run alone, passed 215 checks with 0 FAIL.

All files are in `evidence/skills-lane-a2/`.

#### Integration runs

| Run | Ports | Summary | Exit | File |
|---|---|---|---|---|
| Default lane, in parallel with the A2 run | default | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 | `integration-default.txt` |
| Lane A2, in parallel | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2` | 213 PASS, 2 FAIL, 6 not exercised, 676 INFO | 1 | `integration-a2.txt` |
| Lane A2, same command, run alone | same as above | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 | `integration-a2-rerun.txt` |

The only A2 run made in parallel failed 2 checks. The summary lines do not say which 2 checks failed or why.

In every run, 6 focus, launch and prerender checks were not exercised. The screen was locked: the frontmost app was `com.apple.loginwindow` (`screen-state.txt`).

#### Port checks

- `grep "SETUP ERROR"` over the three integration files finds 0 lines.
- `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1, with nothing listening, in `ports-after.txt` and again in `ports-after-rerun.txt`.

#### Load average

`sysctl -n vm.loadavg` gives the 1, 5 and 15 minute averages.

| File | When | 1 min | 5 min | 15 min |
|---|---|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 | 7.03 | 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 | 6.98 | 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 | 3.53 | 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 | 3.40 | 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 | 3.06 | 3.69 |

#### Unit tests and script check

- `cd abx && uv run pytest -q` reports 769 passed in 75.52s (0:01:15) (`unit.txt`).
- `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 on node v24.15.0 (`node-check.txt`).


## P4 candidate D

### Proof

The default lane and lane A2 ran their integration suites at the same time, and neither run printed a setup error. Afterwards nothing was listening on ports 9335 or 9336. The A2 run failed 2 checks in parallel and passed all of them when rerun alone. The saved output does not say which 2 checks failed or why.

All raw files are in `evidence/skills-lane-a2/`.

#### Integration runs

The A2 runs used `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`. The default run used the default ports.

| Run | File | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default ports, in parallel with A2 | `integration-default.txt` | 215 | 0 | 6 | 676 | 0 |
| A2, in parallel with default | `integration-a2.txt` | 213 | 2 | 6 | 676 | 1 |
| A2, same command, run alone | `integration-a2-rerun.txt` | 215 | 0 | 6 | 676 | 0 |

A grep for `SETUP ERROR` over the three integration files returns 0 lines.

Each run left 6 focus, launch and prerender checks not exercised. The screen was locked: `screen-state.txt` shows `com.apple.loginwindow` frontmost.

#### Ports after the runs

`lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exited 1 after the parallel runs (`ports-after.txt`) and again after the rerun (`ports-after-rerun.txt`). Nothing was listening either time.

#### Machine load

Load averages come from `sysctl -n vm.loadavg` (1, 5 and 15 minutes).

| File | When | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

#### Other checks

- Unit tests: `cd abx && uv run pytest -q` gives 769 passed in 75.52s (`unit.txt`).
- Script syntax: `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 on node v24.15.0 (`node-check.txt`).


## P4 candidate E

### Proof

**The parallel run did not fully pass.** The A2 run alongside the default lane ended with 2 FAIL and exit 1. The same A2 command run alone passed with 0 FAIL. Neither lane logged a port setup error, and no CDP port was left listening afterwards.

#### Integration runs

The A2 run used `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

| File | Run | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| `integration-default.txt` | default ports, in parallel with A2 | 215 | 0 | 6 | 676 | 0 |
| `integration-a2.txt` | A2 ports, in parallel with default | 213 | **2** | 6 | 676 | **1** |
| `integration-a2-rerun.txt` | same A2 command, run alone | 215 | 0 | 6 | 676 | 0 |

The screen was locked during these runs (`screen-state.txt`: frontmost `com.apple.loginwindow`). That is why 6 focus, launch and prerender checks per run were not exercised.

#### No port clash

- `grep "SETUP ERROR"` over the three integration files returned 0 lines.
- After the parallel runs, `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exited 1, meaning nothing was listening (`ports-after.txt`).
- After the A2 rerun, the same command also exited 1 (`ports-after-rerun.txt`).

#### The lanes overlapped

Load average from `sysctl -n vm.loadavg` (1/5/15 min):

| File | When | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

#### Other checks

- Unit tests: `cd abx && uv run pytest -q` gave 769 passed in 75.52s (`unit.txt`).
- `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exited 0 on node v24.15.0 (`node-check.txt`).


## P4 candidate F

### Proof

The default lane and lane A2 ran their integration suites in parallel, and none of the three integration files has a `SETUP ERROR` line. The parallel A2 run had 2 FAIL and exited 1. The same A2 command, run alone, had 0 FAIL. The summary lines don't say which two checks failed or why.

Raw output is in `evidence/skills-lane-a2/`.

#### Integration runs

Lane A2 ran with `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`. The default lane ran on the default ports.

| Run | File | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default ports, in parallel with A2 | `integration-default.txt` | 215 | 0 | 6 | 676 | 0 |
| A2, in parallel | `integration-a2.txt` | 213 | 2 | 6 | 676 | 1 |
| A2, alone | `integration-a2-rerun.txt` | 215 | 0 | 6 | 676 | 0 |

The screen was locked during the runs (`screen-state.txt`: frontmost `com.apple.loginwindow`), so each run left 6 focus, launch, and prerender checks unexercised.

#### Ports

- `grep "SETUP ERROR"` over the three integration files returns 0 lines.
- After the parallel runs, `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1: nothing is listening (`ports-after.txt`).
- After the A2 rerun, the same command exits 1 again (`ports-after-rerun.txt`).

#### Load average

Values come from `sysctl -n vm.loadavg` (1, 5, and 15 minutes).

| File | When | Load average |
|---|---|---|
| `loadavg-before.txt` | 2026-12-18 07:54:12 PST | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | 2026-12-18 08:12:12 PST | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | 2026-12-18 08:12:28 PST | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | 2026-12-18 08:30:25 PST | 2.58 3.06 3.69 |

#### Other checks

- Unit tests: `cd abx && uv run pytest -q` reports `769 passed in 75.52s (0:01:15)` (`unit.txt`).
- Script syntax: under Node `v24.15.0`, `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 (`node-check.txt`).


## P4 candidate G

### Proof

The default lane and lane A2 ran their integration suites in parallel on one machine. Neither run printed a `SETUP ERROR` line, and nothing was listening on ports 9335 or 9336 afterwards. The parallel A2 run had 2 failures, which did not recur when the same command ran alone. The evidence doesn't include a parallel A2 run with 0 failures.

All files are in `evidence/skills-lane-a2/`.

#### Integration runs

The A2 runs used `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

| File | Run | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| `integration-default.txt` | Default ports, in parallel with A2 | 215 | 0 | 6 | 676 | 0 |
| `integration-a2.txt` | A2, in parallel with default | 213 | 2 | 6 | 676 | 1 |
| `integration-a2-rerun.txt` | A2, same command, alone | 215 | 0 | 6 | 676 | 0 |

`grep "SETUP ERROR"` over the three files returns 0 lines.

In each run, 6 focus, launch, and prerender checks were not exercised because the screen was locked. `screen-state.txt` records `com.apple.loginwindow` as frontmost.

#### Ports afterwards

`lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exited with 1 (nothing listening) after the parallel runs (`ports-after.txt`) and after the rerun (`ports-after-rerun.txt`).

#### Load average

Values are from `sysctl -n vm.loadavg`.

| File | Time | 1 min | 5 min | 15 min |
|---|---|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 | 7.03 | 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 | 6.98 | 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 | 3.53 | 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 | 3.40 | 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 | 3.06 | 3.69 |

#### Other checks

- Unit tests (`unit.txt`): `cd abx && uv run pytest -q` reported 769 passed in 75.52s.
- Script syntax (`node-check.txt`): `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exited with 0 on Node v24.15.0.


## P4 candidate H

### Proof

The default lane and lane A2 ran their integration suites in parallel on one machine, and neither reported a setup error. The parallel A2 run was not clean, though: it finished with 2 FAIL and exit 1. The same A2 command run alone passed with 0 FAIL. The cause of those two failures is not established.

All files are in `evidence/skills-lane-a2/`.

#### Integration runs

| Run | File | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default ports, in parallel with A2 | `integration-default.txt` | 215 | 0 | 6 | 676 | 0 |
| A2, in parallel with default | `integration-a2.txt` | 213 | 2 | 6 | 676 | 1 |
| A2, same command, run alone | `integration-a2-rerun.txt` | 215 | 0 | 6 | 676 | 0 |

The A2 runs used `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

#### Ports

- `grep "SETUP ERROR"` over the three integration files: 0 lines.
- `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` after the parallel runs (`ports-after.txt`): lsof exit=1, nothing listening.
- The same command after the A2 rerun (`ports-after-rerun.txt`): lsof exit=1, nothing listening.

#### Load average

From `sysctl -n vm.loadavg` (1/5/15 min):

| File | When | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

#### Not exercised

The screen was locked: `screen-state.txt` shows frontmost `com.apple.loginwindow`. In each run, 6 focus, launch and prerender checks were not exercised.

#### Other checks

- `unit.txt`: `cd abx && uv run pytest -q` gave 769 passed in 75.52s (0:01:15).
- `node-check.txt`: `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` gave exit=0 on node v24.15.0.


## P4 candidate I

### Proof

The default lane and lane A2 ran their integration suites in parallel with no `SETUP ERROR` lines, and nothing was left listening on 9335 or 9336 afterwards. The default run passed. The parallel A2 run failed 2 checks, and the same A2 command passed all of them when run alone. The two failures are not diagnosed here.

Raw files are in `evidence/skills-lane-a2/`.

#### Integration runs

A2 ran with `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

| Run | File | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default ports, in parallel with A2 | `integration-default.txt` | 215 | 0 | 6 | 676 | 0 |
| A2, in parallel with default | `integration-a2.txt` | 213 | 2 | 6 | 676 | 1 |
| A2, alone | `integration-a2-rerun.txt` | 215 | 0 | 6 | 676 | 0 |

- **Port clash:** `grep "SETUP ERROR"` over the three integration files finds 0 lines.
- **Ports afterwards:** `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exited 1 (nothing listening) after the parallel runs (`ports-after.txt`) and after the rerun (`ports-after-rerun.txt`). The check does not cover web port 8871.
- **Not exercised:** in each run, 6 focus, launch and prerender checks were not exercised because the screen was locked. `screen-state.txt` shows frontmost `com.apple.loginwindow`.

#### Machine load

Values are from `sysctl -n vm.loadavg` (1/5/15 min).

| File | When | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

#### Other checks

- **Unit tests** (`unit.txt`): `cd abx && uv run pytest -q` gave 769 passed in 75.52s.
- **Script syntax** (`node-check.txt`): `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exited 0 on node v24.15.0.
