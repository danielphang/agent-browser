# Judge packet 4

For each task: the TASK exactly as the writers got it (a Context line that says what to write and for whom, a Source line, then the material), then candidate drafts labelled A–G in random order. Every candidate was written from that material alone.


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


## P1 candidate B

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


## P1 candidate C

A click on a native range input now presses the input's thumb, so the click leaves the value unchanged (#346). On main, `click_node` took its press point from the input's whole box, a point on the track, and Chrome moved the thumb there: the value changed in 23 of 25 clicks on `rangethumb.html`.

### Changes in `abx/abx/page.py` (43 lines)

- **Thumb press point (51929195).** The point comes from the thumb's box, the `DIV id="thumb"` in the input's user-agent shadow tree. `thumb` finds it with the allowlisted `DOM.describeNode`, as `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main. `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`.
- **Cropped thumb (f8c89109, verifier finding V346-1).** A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with "covered by body". The point now comes from the part of the thumb's box inside the input's box, or from the thumb's box when the two do not overlap.
- **Input's own attributes (2d6db984, review finding R346-1).** `_parts` tested the node it was given before that node's shadow tree, so `<input type=range id=thumb>` stood in for its own thumb and the click pressed anywhere on the track. In real Chrome the value moved in 9 of 10 clicks while abx printed ok. Through the same walk, `<input type=date role=spinbutton>` was pressed in its box instead of its first part. `_parts` now yields only nodes below the one it is given, which fixes both callers.

### Tests

`abx/tests/test_range_click.py` (195 lines, new) runs against a fake Chrome. `abx/tests/test_type.py` gains 18 lines. The tests cover:

- The press lands inside the thumb's box at the low end, at the high end, on a vertical range, and on a custom thumb larger than its input.
- A range under a named dialog is still refused, naming the dialog.
- Click and hover on a cropped thumb get a point where the thumb shows. Before f8c89109, 24 of 40 tests failed with `NotClickable: covered by body`.
- An input whose own attributes match a part is not taken for that part. Before 2d6db984, 21 of 21 tests failed (`rvf1-coder/red.txt`).

The verifier, code review and gatekeeper reports are in the `evidence/` commits.

### Docs

`DECISIONS.md` (+52), `DESIGN-abx.md` and `TELLS.md` (C3).

### Mismatch to check

The commit messages also name `stealth-check/t_abx.py` checks 219-221, `stealth-check/www/rangethumb.html`, `probe.js` and `skills/browser/SKILL.md`. The diff summary outside `evidence/` lists none of these files.


## P1 candidate D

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


## P1 candidate E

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

Fixes #346: a click on a native range input now presses the input's thumb, so the value stays where it was.

### Why

`click_node` took its press point from the input's whole box, which is a point on the track, and Chrome moved the thumb there. On main, clicks on `rangethumb.html` changed the value in 23 of 25 clicks.

### What changed (`abx/abx/page.py`)

- The press point comes from the thumb's box: the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode` the same way `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- The point is drawn from the part of the thumb's box that lies inside the input's box. If they don't overlap, the point comes from the thumb's box. Without this, a custom thumb larger than its range and cropped by an `overflow:hidden` box got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with `covered by body` (verifier finding V346-1).
- `_spinbuttons` becomes `_parts(node, name, value)`, which `first_part` and `Tab.thumb` share. `_parts` now yields only nodes below the one it is given (review finding R346-1).
  - Before this change, `_parts` tested the given node itself first, so `<input type=range id=thumb>` stood in for its own thumb. In real Chrome the value moved in 9 of 10 clicks while abx printed ok.
  - The same walk pressed `<input type=date role=spinbutton>` in its box instead of its first part.
- Docs: `DESIGN-abx.md`, `TELLS.md` C3, `DECISIONS.md`.

### Tests

- `abx/tests/test_range_click.py` runs against a fake Chrome and covers these cases:
  - The press lands inside the thumb's box at the low end, at the high end, on a vertical range, and with a custom thumb larger than its input.
  - A range under a named dialog is still refused, and the refusal names the dialog.
  - Click and hover work on a cropped thumb.
  - An input whose own attributes match a part is not taken for its part.
- The cropped-thumb tests were red on the branch's earlier `page.py`: 24 of 40 failed with `NotClickable: covered by body`.
- The own-attributes tests were red on the unfixed `page.py`: 21 of 21 failed (`rvf1-coder/red.txt`).
- `stealth-check/t_abx.py` checks 219-221 run on `stealth-check/www/rangethumb.html` and check three things:
  - The value is unchanged and no input or change event fired.
  - The range is focused.
  - Exactly one trusted mousedown landed inside the thumb box. The test reads the thumb box from the user-agent shadow tree.
- `probe.js` logs each mousedown's `isTrusted`.
- The gatekeeper report, the gates and the rebased unit run are in `evidence/` (0fabc19f).

Commits 37b7043c and 51929195 name `stealth-check/t_abx.py`, `stealth-check/www/rangethumb.html`, `probe.js` and `skills/browser/SKILL.md`. None of these four files appears in the branch's diff summary.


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

Loop 5 has six PRs merged on main as of 11:14 (+0800) today, and I need one `t_abx.py` run on main from you with the screen unlocked.

**Why I need it:** #235 merged with 9 focus and frontmost checks not exercised because the screen was locked, so it is still unproven.

**Merged:**
- #197 (PR #367): test that checks SKILL.md's act-command list against the parser
- #313 (PR #368): fixes `type` for a date recipe without a field before it, and for the part lookup after the pacer's wait
- #345 (PR #369): `type --settle` waits for the page after the last key
- #346 (PR #373): `click` now presses a native range input's thumb, so the value stays
- #350 (PR #375): `tabs` lists the agent's own tab chain, with the current tab marked
- #235 (PR #333): abx no longer hands off a page still loading from a slow site as hung

**Deferred at merge:**
- #313: #370 and #371 hold the three nits and the browser proof.
- #345: #372 holds the two verifier nits.
- #350: #377 holds the five nits.
- #235: #378 holds the three nits.

**Lane A2 trial (L5-P1):** I haven't computed the success measures for loop 5 yet, so there is no call yet on keeping it or reverting to a serial lane A.


## P2 candidate B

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


## P2 candidate C

Yes, I need one thing. #235 (PR #333) needs one `t_abx.py` run on main with the screen unlocked. Its 9 focus and frontmost checks weren't exercised because the screen was locked.

Loop 5 status as of 11:14 +0800 today: six PRs are on main.

- #197, PR #367: test that checks SKILL.md's act-command list against the parser
- #313, PR #368: date recipe fix (lane B)
- #345, PR #369: `--settle` (lane A)
- #346, PR #373: range click presses the thumb
- #350, PR #375: `tabs` lists the agent's own tab chain
- #235, PR #333: a slow-loading page is no longer handed off as hung

Deferred nits are filed:

- #313: #370 and #371, which also cover its browser proof
- #345: #372
- #350: #377
- #235: #378

I haven't computed the lane A2 trial measures for loop 5 yet. If they miss any target, lane A goes back to serial.


## P2 candidate D

Loop 5 (burn-down) has six PRs merged on main as of 11:14 +0800 today, and I need one thing from you: PR #333 (#235) needs one `t_abx.py` run on main with the screen unlocked. The screen was locked, so its 9 focus and frontmost checks were not exercised, and #235 is unproven until that run.

Merged, oldest first:

- #197 (PR #367): a test checks SKILL.md's act-command list against the parser.
- #313 (PR #368): date recipe fix for `type`. Three nits and the browser proof are deferred to #370 and #371.
- #345 (PR #369): `type --settle` waits for the page after the last key. Two verifier nits are deferred to #372.
- #346 (PR #373): a click on a native range input presses its thumb, so the value stays.
- #350 (PR #375): `tabs` lists the agent's own tab chain. Five nits are deferred to #377.
- #235 (PR #333): a page still loading from a slow site is not handed off as hung. Three nits are deferred to #378.

I have not yet computed the lane A2 trial (L5-P1) success measures for loop 5, so I can't yet say whether A2 stays or lane A reverts to serial.


## P2 candidate E

**Can you do one unlocked `t_abx.py` run on main?** That's the one thing I need from you. PR #333 (#235) is merged but unproven: the locked screen kept 9 focus and frontmost checks from running.

Loop 5 status as of 11:14 today (+0800): 6 PRs are merged on main.

- PR #367 (`e1c12349`): adds a test that checks `SKILL.md`'s act-command list against the parser (#197)
- PR #368 (`2c4ac472`, lane B): the `type` date recipe works without a field before it. Part lookup now happens after the pacer's wait (#313)
- PR #369 (`3ca93db0`, lane A): `type --settle` waits for the page after the last key (#345)
- PR #373 (`dd3b3f3b`): `click` presses a native range input's thumb, so the value stays (#346)
- PR #375 (`84774172`): `tabs` lists the agent's own tab chain, with the current tab marked (#350)
- PR #333 (`149e4ccf`): a page still loading from a slow site is no longer handed off as hung (#235)

We deferred 13 nits at merge:

- PR #368 (#313): 3 nits, to #370 and #371
- PR #369 (#345): 2 verifier nits, to #372
- PR #375 (#350): 5 nits, to #377
- PR #333 (#235): 3 nits, to #378

We also deferred the browser proof for PR #368 (#313) to #370 and #371.

I haven't computed the lane A2 trial (L5-P1) success measures for loop 5 yet. Computing them settles whether lane A2 stays. It stays only if loop 5 meets all of these:

- wall-hours per counted attempt at least 30% below loop 4's
- zero "SETUP ERROR: port" lines
- at most 2 flake comments on #340
- nothing listening on 9335 or 9350 afterwards

Otherwise we revert to a serial lane A.


## P2 candidate F

Loop 5 has six PRs merged on main as of 11:14 (+0800) today, and one thing is still needed: one `t_abx.py` run on main with the screen unlocked, for the abx fix that stops a page still loading from a slow site being handed off as hung (#235). The report doesn't say who should make that run, so I can't tell you whether it has to be you.

That fix merged with 9 focus and frontmost checks not exercised because the screen was locked, so it is still unproven.

These six changes are merged:

- A new test checks `SKILL.md`'s act-command list against the parser (#197, PR #367).
- A `type` fix covers the date recipe without a field before it, and part lookup after the pacer's wait (#313, PR #368).
- `type --settle` waits for the page after the last key (#345, PR #369).
- A click fix presses a native range input's thumb, so the value stays (#346, PR #373).
- A tabs feature lists the agent's own tab chain, with the current tab marked (#350, PR #375).
- abx no longer hands off a page that is still loading from a slow site as hung (#235, PR #333).

Four of the merges left work for follow-ups:

- The `type` fix (#313) left three nits and the browser proof for follow-ups #370 and #371.
- `type --settle` (#345) left two verifier nits for follow-up #372.
- The tabs feature (#350) left five nits for follow-up #377.
- The abx fix (#235) left three nits for follow-up #378.

I haven't computed the lane A2 trial's (L5-P1) success measures for loop 5 yet, so I can't say whether to keep it or revert to a serial lane A.


## P2 candidate G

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

`cmd_tabs` raises `error: KeyError: 'C'` with exit 1 when the current tab closes between two target lists. It should fail with a plain message instead.

### Where

`abx/abx/cli.py:596-597`. `cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer.

### When it happens

The bug triggers when the current tab closes between attach's target list and `cmd_tabs`'s target list, for example a login popup that closes itself. The agent gets `error: KeyError: 'C'` and exit 1, which tells it nothing. The window is a few milliseconds wide, so this is rare. It reports no false success.

### Reproduction

`evidence/issues/350-tabs-list/r1-review/repro-closed-current.py` uses a fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`. Alternatively, fold this into the follow-up issue.

### Origin

Finding RV350-1 (severity: nit, lens: correctness) comes from code review round 1 of PR #375 for #350 and was deferred at merge. The verdict is in `evidence/issues/350-tabs-list/r1-review/verdict.json`.


## P3 candidate B

`cmd_tabs` in `abx/abx/cli.py` prints a bare `KeyError` as its error and exits 1 if the current tab closes while the command runs. The error tells the agent nothing about what happened or what to do next.

`cmd_tabs` indexes `pages[self.tab.target_id]` at `abx/abx/cli.py:596-597` without checking that the current tab is still in the second `Target.getTargets` answer. If the tab closes between attach's target list and `cmd_tabs`'s, the lookup raises `KeyError`. A login popup that closes itself is one way this happens.

The window is a few milliseconds wide, so this is rare. `cmd_tabs` reports no false success.

The repro uses a fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

The reviewer reproduced it, and `evidence/issues/350-tabs-list/r1-review/repro-closed-current.txt` records the output.

To fix it, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`, when `chain[0]` is not in `pages`. The reviewer also offered folding this into the follow-up issue as an alternative, but the finding does not identify that issue, so make the fix here.

The code reviewer raised this in round 1 of the code review of pull request #375 (for issue #350), and the pull request merged with the finding deferred. `evidence/issues/350-tabs-list/r1-review/verdict.json` records it as finding RV350-1. The reviewer rated its severity as a nit.


## P3 candidate C

### `abx tabs` crashes with `KeyError` if the current tab closes mid-command

`cmd_tabs` (`abx/abx/cli.py:596-597`) indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` target list. The tab can close between attach's target list and `cmd_tabs`'s target list, for example a login popup that closes itself. When that happens, the agent gets `error: KeyError: 'C'` and exit 1, which tells it nothing.

The window is a few milliseconds wide, so this is rare, and it never falsely reports success.

### Reproduction

The repro uses a fake browser whose second target list lacks the current tab `C`.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
```

Script and output: `evidence/issues/350-tabs-list/r1-review/repro-closed-current.py` and `repro-closed-current.txt`.

### Suggested fix

Choose one:

- When the current tab is not in `pages` (the review states this check as `chain[0]` not in `pages`), raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.
- Fold this into the follow-up issue the review mentions (the review does not give its number).

### Origin

This is finding RV350-1 (severity nit, correctness lens) from code review round 1 of PR #375 for #350. PR #375 merged with this finding deferred. Details: `evidence/issues/350-tabs-list/r1-review/verdict.json`.


## P3 candidate D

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


## P3 candidate E

`cmd_tabs` prints `error: KeyError: 'C'` and exits 1 if the current tab closes while the command runs. The error tells the agent nothing about what happened or what to do next.

This is finding RV350-1 from code review round 1 of PR #375 (issue #350), deferred at merge. The reviewer rated its severity as a nit.

`cmd_tabs` indexes `pages[self.tab.target_id]` at `abx/abx/cli.py:596-597` without checking that the current tab is still in the second `Target.getTargets` answer. If the tab closes between attach's target list and `cmd_tabs`'s, the lookup raises `KeyError`. A login popup that closes itself is one way this happens.

The window is a few milliseconds wide, so this is rare. It reports no false success.

The repro uses a fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

The output is saved in `evidence/issues/350-tabs-list/r1-review/repro-closed-current.txt`. The reviewer reproduced it.

The suggested fix is to raise a `Fail` with a plain message, for example `this tab was closed; run the command again`, when `chain[0]` is not in `pages`.


## P3 candidate F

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


## P3 candidate G

`cmd_tabs` exits with `error: KeyError: 'C'` when the current tab closes between attach's target list and its own. It should raise a `Fail` with a plain message instead.

### Cause

`abx/abx/cli.py:596-597` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer. If the tab closes between the two target lists (for example, a login popup that closes itself), the lookup raises `KeyError`.

### Impact

The agent gets exit 1 and an error that tells it nothing about what happened. The window is a few milliseconds wide, so this is rare. The command reports no false success. Severity: nit.

### Reproduction

The script uses a fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

This is finding RV350-1 (correctness) from code review round 1 of PR #375 (issue #350), deferred at merge. The finding is in `evidence/issues/350-tabs-list/r1-review/verdict.json` and the reproduction output is in `repro-closed-current.txt` in the same directory.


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

The two lanes ran in parallel with no port clash recorded, but the A2 run had 2 failing checks in parallel and none when rerun alone. A `grep "SETUP ERROR"` over the three integration files returns 0 lines, and nothing was listening on TCP 9335 or 9336 after the runs. The cause of the 2 failures is not established here.

All raw files are in `evidence/skills-lane-a2/`.

#### Integration runs

The A2 runs used `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

| Run | File | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default ports, in parallel with A2 | `integration-default.txt` | 215 | 0 | 6 | 676 | 0 |
| A2, in parallel with default | `integration-a2.txt` | 213 | 2 | 6 | 676 | 1 |
| A2, same command, alone | `integration-a2-rerun.txt` | 215 | 0 | 6 | 676 | 0 |

#### Ports afterwards

`lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exited 1 (nothing listening) after the parallel runs (`ports-after.txt`) and after the rerun (`ports-after-rerun.txt`). The command did not check web port 8871.

#### Load average

`sysctl -n vm.loadavg` reports the 1, 5 and 15 minute averages.

| File | When | 1 min | 5 min | 15 min |
|---|---|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 | 7.03 | 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 | 6.98 | 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 | 3.53 | 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 | 3.40 | 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 | 3.06 | 3.69 |

#### Other checks

- `cd abx && uv run pytest -q` reported `769 passed in 75.52s (0:01:15)` (`unit.txt`).
- `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exited 0 on node v24.15.0 (`node-check.txt`).

#### Not exercised

The screen was locked during every run (`screen-state.txt` shows `com.apple.loginwindow` frontmost). Each run therefore left 6 focus, launch and prerender checks not exercised.


## P4 candidate C

### Proof

The two lanes ran in parallel with no port setup error, but the A2 run failed 2 checks. Run alone, A2 passed with the default run's counts. The evidence does not show what the 2 failures were. `integration-a2.txt` holds that run.

| Run | Ports | SUMMARY | Exit |
|---|---|---|---|
| Default lane, in parallel with A2 (`integration-default.txt`) | default | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |
| A2, in parallel with default (`integration-a2.txt`) | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2` | 213 PASS, 2 FAIL, 6 not exercised, 676 INFO | 1 |
| A2 rerun alone, same command (`integration-a2-rerun.txt`) | same | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |

These checks bear on port clashes:

- `grep "SETUP ERROR"` over the three integration files returns 0 lines.
- After the parallel runs, `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exited 1, so nothing was listening (`ports-after.txt`). The same check after the rerun also exited 1 (`ports-after-rerun.txt`). These checks covered the two CDP ports only.

The 6 not exercised in each run are focus, launch and prerender checks. They were skipped because the screen was locked (`screen-state.txt`: frontmost `com.apple.loginwindow`).

Load average (`sysctl -n vm.loadavg`, 1/5/15 min):

| File | Time | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

Other checks:

- Unit tests: `cd abx && uv run pytest -q` → `769 passed in 75.52s (0:01:15)`.
- `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` → `exit=0`, run with `node` v24.15.0.


## P4 candidate D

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


## P4 candidate E

### Proof

**The A2 run in parallel with the default lane failed 2 checks.** It ended with 2 FAIL and exit 1, while the default lane beside it passed with 0 FAIL. The same A2 command run alone passed with 0 FAIL. The saved output does not show whether the 2 FAILs come from a port clash. The FAIL lines in `integration-a2.txt` would settle it.

#### Integration runs

The A2 run used `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

`integration-default.txt` (default ports, run in parallel with the A2 run):

```
SUMMARY: 215 PASS, 0 FAIL, 6 not exercised, 676 INFO; exit 0
```

`integration-a2.txt` (A2 ports, in parallel):

```
SUMMARY: 213 PASS, 2 FAIL, 6 not exercised, 676 INFO; exit 1
```

`integration-a2-rerun.txt` (same A2 command, run alone):

```
SUMMARY: 215 PASS, 0 FAIL, 6 not exercised, 676 INFO; exit 0
```

`screen-state.txt` records frontmost `com.apple.loginwindow` (screen locked) and 6 focus, launch and prerender checks per run not exercised. It gives no time and no cause for the unexercised checks.

#### Port checks

- `grep "SETUP ERROR"` over the three integration files returned 0 lines.
- After the parallel runs, `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` gave (`ports-after.txt`):

  ```
  lsof exit=1 (nothing listening)
  ```

- After the A2 rerun, the same command gave (`ports-after-rerun.txt`):

  ```
  lsof exit=1 (nothing listening)
  ```

`lsof` checked only ports 9335 and 9336. It did not check the web ports: 8871 for A2, and the default lane's web port.

#### Load average

Load average from `sysctl -n vm.loadavg` (1/5/15 min):

| File | When | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

The 1-minute load 20 s into the parallel runs (7.14) is lower than before them (7.52), so these figures do not show that the lanes overlapped. The overlap rests only on the "in parallel" note in the integration files.

#### Other checks

- Unit tests (`unit.txt`):

  ```
  $ cd abx && uv run pytest -q
  769 passed in 75.52s (0:01:15)
  ```

- Node check (`node-check.txt`):

  ```
  $ node --version -> v24.15.0
  $ node --check dev-skills/devel-loop-workflow/scripts/burn-down.js -> exit=0
  ```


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
