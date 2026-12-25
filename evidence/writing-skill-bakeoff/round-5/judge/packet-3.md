# Judge packet 3

For each task: the TASK exactly as the writers got it (a Context line that says what to write and for whom, a Source line, then the material), then candidate drafts labelled A–H in random order. Every candidate was written from that material alone.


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

A click on a native range input now presses its thumb, so the value stays (issue #346). On main, `click_node` took its press point from the input's whole box, a point on the track, and Chrome moved the thumb there: the value changed in 23 of 25 clicks on `rangethumb.html`.

### What changed

The code change is 43 lines in `abx/abx/page.py`.

- The press point comes from the thumb's box: the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode` as `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- The point is drawn from the part of the thumb's box inside the input's box; with no overlap, from the thumb's box. A custom thumb larger than its range and cropped by an `overflow:hidden` box used to get a point in the cropped part, which Chrome hit-tests to `<body>`, so click and hover failed with `covered by body` (round 1 verifier finding V346-1).
- `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`, and it yields only nodes below the one it is given. It used to test the given node first, so `<input type=range id=thumb>` stood in for its own thumb and the click pressed anywhere on the track (the value moved 9 of 10 in real Chrome while abx printed ok). Through the same walk, `<input type=date role=spinbutton>` was pressed in its own box and its first part was missed (code review finding R346-1).

### Tests

`abx/tests/test_range_click.py` is new (195 lines) and `abx/tests/test_type.py` gains 18.

- With a fake Chrome, the press lands inside the thumb's box at the low end, at the high end, on a vertical range and on a custom thumb larger than its input.
- A range under a named dialog is still refused naming it.
- The two later test commits add lines only, and each was red before its fix. The cropped-thumb tests failed 24 of 40 with `NotClickable: covered by body` on the branch's `page.py`. The own-attribute tests were 21 of 21 red on the unfixed `page.py`.

### Docs and evidence

`DECISIONS.md` (+52), `DESIGN-abx.md` and `TELLS.md` (C3) are updated. `evidence/` holds the coder, verifier and code review rounds, plus the gatekeeper report with the gates and the rebased unit run.

The commit messages also name `skills/browser/SKILL.md`, `stealth-check/t_abx.py` (checks 219-221 on `stealth-check/www/rangethumb.html`) and `probe.js`; the diff summary outside `evidence/` lists none of them.


## P1 candidate B

Fixes #346: a click on a native range input now presses the thumb, so the value stays.

### Why

`click_node` took its press point from the input's whole box. That point was on the track, and Chrome moved the thumb there. On main, 23 of 25 clicks on `rangethumb.html` changed the value.

### What changed

- **Press point.** The point now comes from the thumb's box: the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- **Cropped thumb (verifier finding V346-1).** A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with "covered by body". The point is now drawn from the part of the thumb's box inside the input's box; with no overlap, from the thumb's box.
- **Input matching its own part (review finding R346-1).** `_parts` tested the node it was given before that node's shadow tree. `<input type=range id=thumb>` therefore stood in for its own thumb, and the click pressed anywhere on the track. In real Chrome the value moved 9 of 10 times while abx printed ok. `first_part` shares the walk, so `<input type=date role=spinbutton>` was pressed in its box instead of its first part. `_parts` now yields only nodes below the one it is given, which fixes both callers.
- **Refactor.** `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`.

### Tests

- `abx/tests/test_range_click.py` uses a fake Chrome. It checks that the press lands inside the thumb's box at the low end, at the high end, on a vertical range, and with a custom thumb larger than its input. It also checks that a range under a named dialog is still refused, naming the dialog.
- The tests for the two later fixes are added lines only, and both sets were red before their fix:
  - cropped thumb: 24 of 40 failed with `NotClickable: covered by body`;
  - input matching its own part: 21 of 21 failed.

### Files outside `evidence/`

```
 DECISIONS.md                  |  52 +
 DESIGN-abx.md                 |  10 +-
 TELLS.md                      |   2 +-
 abx/abx/page.py               |  43 +-
 abx/tests/test_range_click.py | 195 +
 abx/tests/test_type.py        |  18 +
```

The commit messages also name `skills/browser/SKILL.md`, `probe.js`, and checks 219-221 in `stealth-check/t_abx.py` on `stealth-check/www/rangethumb.html`. None of these appear in this diff summary.


## P1 candidate C

A click on a native range input now presses the input's thumb, so the value stays (issue #346). On main, `click_node` took its press point from the input's whole box, a point on the track, and Chrome moved the thumb there: the value changed in 23 of 25 clicks on `rangethumb.html`.

### What changed in `abx/abx/page.py`

- The press point comes from the thumb's box: the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, as `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- The point is drawn from the part of the thumb's box inside the input's box; with no overlap, it is drawn from the thumb's box. The round 1 verifier found that a custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with `covered by body`.
- `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`, and it yields only nodes below the one it is given. Code review found that `<input type=range id=thumb>` stood in for its own thumb, so the click pressed anywhere on the track: the value moved 9 of 10 in real Chrome while abx printed ok. The same walk pressed `<input type=date role=spinbutton>` in its own box and missed its first part. The one change fixes both callers.

### Tests

- `abx/tests/test_range_click.py` (new, 195 lines) uses a fake Chrome to check that the press lands inside the thumb's box: low end, high end, vertical, and a custom thumb larger than its input. A range under a named dialog is still refused, naming the dialog.
- The cropped-thumb tests were red before their fix: 24 of 40 failed with `NotClickable: covered by body`.
- The own-attribute tests, including 18 lines added to `abx/tests/test_type.py`, were 21 of 21 red on the unfixed `page.py`.

### Docs and evidence

`DECISIONS.md` (+52), `DESIGN-abx.md` and `TELLS.md` (C3) are updated. `evidence/` holds the coder, verifier and code review rounds, and the gatekeeper report with gates and the rebased unit run.


## P1 candidate D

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


## P1 candidate E

Issue: #346

A click on a native range input now presses the thumb, so the value stays where it was. On main, `click_node` took its press point from the input's whole box, which is a point on the track, and Chrome moved the thumb there. On `rangethumb.html`, main changed the value in 23 of 25 clicks.

### What changed

- **Press point.** The point now comes from the thumb's box: the `DIV id="thumb"` in the input's user-agent shadow tree, found with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- **Cropped thumb (verifier finding V346-1).** A custom thumb larger than its range and cropped by an `overflow:hidden` box got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with `covered by body`. The point is now drawn from the part of the thumb's box inside the input's box, or from the thumb's box if the two do not overlap.
- **Input matching its own part (review finding R346-1).** `_parts` tested the node it was given before that node's shadow tree, so `<input type=range id=thumb>` stood in for its own thumb and the click pressed anywhere on the track. In real Chrome the value moved in 9 of 10 clicks while abx printed ok. `first_part` shares the walk, so `<input type=date role=spinbutton>` was pressed in its box instead of its first part. `_parts` now yields only nodes below the one it is given, which fixes both callers.
- **Refactor.** `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`.

### Tests

`abx/tests/test_range_click.py` is new, and `abx/tests/test_type.py` gains 18 lines. Using a fake Chrome, the tests check that:

- the press lands inside the thumb's box at the low end, at the high end, on a vertical range, and on a custom thumb larger than its input;
- a range under a named dialog is still refused, naming the dialog;
- click and hover on a cropped thumb get a point where the thumb shows (24 of 40 failed before the fix with `NotClickable: covered by body`);
- an input whose own attributes match a part is not taken for that part (21 of 21 failed before the fix).

### Files outside `evidence/`

```
 DECISIONS.md                  |  52 +
 DESIGN-abx.md                 |  10 +-
 TELLS.md                      |   2 +-
 abx/abx/page.py               |  43 +-
 abx/tests/test_range_click.py | 195 +
 abx/tests/test_type.py        |  18 +
```

The commit messages also mention `stealth-check/t_abx.py` checks 219-221, `probe.js` and `skills/browser/SKILL.md`. None of those files appears in this diff summary.

`evidence/` holds the coder and verifier evidence for each round, both code reviews, and the gatekeeper report with the gates and the rebased unit run.


## P1 candidate F

A click on a native range input pressed a point on the track, and Chrome moved the thumb there: on `stealth-check/www/rangethumb.html`, main changed the value in 23 of 25 clicks. This branch fixes the range-click bug in issue #346 by pressing the thumb itself, so the value stays.

### What changed in `abx/abx/page.py`

- `click_node` takes its press point from the thumb's box, the DIV `id="thumb"` in the input's user-agent shadow tree. It finds the thumb with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and the new thumb lookup.
- A custom thumb larger than its range, cropped by an `overflow:hidden` box, used to get a point in the cropped part. Chrome hit-tested that point to `<body>`, and click and hover failed with "covered by body". The point now comes from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box. This came from the round 1 verifier.
- `_parts` used to test the node it was given before that node's shadow tree. As a result, `<input type=range id=thumb>` stood in for its own thumb, and the click landed anywhere on the track. In real Chrome the value moved in 9 of 10 clicks while abx printed ok. The same walk made `<input type=date role=spinbutton>` get pressed in its box when it should have been pressed in its first part. `_parts` now yields only nodes below the one it is given, which fixes both callers. This came from the round 1 code review.

### Tests

- `abx/tests/test_range_click.py` (+195) uses a fake Chrome. It checks that the press lands inside the thumb's box at the low end, at the high end, on a vertical range, and with a custom thumb larger than its input. It also checks that a range under a named dialog is still refused, with the dialog named. The cropped-thumb tests failed 24 of 40 before their fix, and the own-attribute tests failed 21 of 21 before theirs.
- `abx/tests/test_type.py` (+18).
- `stealth-check/t_abx.py` checks 219–221 on `rangethumb.html` verify three things: the value is unchanged with no input or change event, the range is focused, and there is one trusted mousedown inside the thumb box. `probe.js` logs each mousedown's `isTrusted`.

### Docs

`DESIGN-abx.md`, `TELLS.md` C3, `DECISIONS.md`. The commit messages also name `skills/browser/SKILL.md`, `stealth-check/t_abx.py`, `stealth-check/www/rangethumb.html` and `probe.js`. None of these four appear in the diff summary outside `evidence/`.

Coder, verifier, code review and gatekeeper reports for each round are under `evidence/`.


## P1 candidate G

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


## P1 candidate H

A click on a native range input now presses the thumb, so the value stays (fixes #346).

### The bug

`click_node` took its press point from the input's whole box, a point on the track, and Chrome moved the thumb there. On main, the value changed in 23 of 25 clicks on `rangethumb.html`.

### Changes in `abx/abx/page.py`

- **The press point comes from the thumb's box.** The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree. `Tab.thumb` finds it with the allowlisted `DOM.describeNode`, as `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main.
- **The press point stays inside the input's box.** A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with "covered by body" (r1-verifier, V346-1). The point now comes from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box.
- **An input's own attributes never match its part.** `_parts` tested the node it was given before that node's shadow tree (review finding R346-1). `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track. In real Chrome the value moved 9 of 10 times while abx printed ok. `first_part` shares the walk, so `<input type=date role=spinbutton>` was pressed in its own box and its first part was missed. `_parts` now yields only nodes below the one it is given, which fixes both callers.
- **`_spinbuttons` becomes `_parts(node, name, value)`**, shared by `first_part` and `thumb`.

### Tests

- `abx/tests/test_range_click.py` uses a fake Chrome. The press lands inside the thumb's box at the low end, at the high end, on a vertical range and on a custom thumb larger than its input. A range under a named dialog is still refused, and the refusal names the dialog.
- The cropped-thumb tests cover click and hover. On the branch's `page.py` before that fix, 24 of 40 fail with `NotClickable: covered by body`.
- The own-attribute tests were 21 of 21 red on the unfixed `page.py` (`rvf1-coder/red.txt`).
- `stealth-check/t_abx.py` checks 219-221 run on `stealth-check/www/rangethumb.html`. They check that the value is unchanged with no input/change event, that the range is focused, and that one trusted mousedown lands inside the thumb box. The test reads the thumb box from the UA shadow tree. `probe.js` logs each mousedown's `isTrusted`.

### Docs

The commit messages list `DESIGN-abx.md`, `skills/browser/SKILL.md`, `TELLS.md` C3 and `DECISIONS.md`.

### Diff outside `evidence/`

```
 DECISIONS.md                  |  52 +
 DESIGN-abx.md                 |  10 +-
 TELLS.md                      |   2 +-
 abx/abx/page.py               |  43 +-
 abx/tests/test_range_click.py | 195 +
 abx/tests/test_type.py        |  18 +
```

This summary lists no `stealth-check/` files and no `skills/browser/SKILL.md`, although the commit messages name them.

`evidence/` holds the coder, verifier and code review rounds, the gatekeeper report, the gates and the rebased unit run.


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

Six PRs have merged on main in loop 5 as of 11:14 today (+0800), and yes, I need one thing from you.

**What I need:** #235 merged unproven. The screen was locked, so 9 focus and frontmost checks were not exercised. The report says it needs one unlocked `t_abx.py` run on main.

**Merged:**
- #197 SKILL.md's act-command list is checked against the parser (PR #367)
- #313 date recipe fix (PR #368)
- #345 `--settle` waits for the page after the last key (PR #369)
- #346 range click presses the thumb (PR #373)
- #350 tabs list (PR #375)
- #235 a page still loading from a slow site is not handed off as hung (PR #333)

**Deferred at merge:**
- #313: three nits and the browser proof, now #370 and #371
- #345: two verifier nits, now #372
- #350: five nits, now #377
- #235: three nits, now #378

**Still open:** the lane A2 trial (L5-P1). Its success measures are not computed yet for loop 5, so I can't say whether A2 stays or we revert to a serial lane A.


## P2 candidate B

One thing from you: #235 needs one `t_abx.py` run on main with the screen unlocked. The screen was locked, so 9 focus and frontmost checks were not exercised and that fix is still unproven.

As of 11:14, loop 5 has six PRs merged on main:

- #197 (PR #367): test that checks SKILL.md's act-command list against the parser
- #313 (PR #368): date recipe fix
- #345 (PR #369): `--settle` for type
- #346 (PR #373): range input click fix
- #350 (PR #375): tabs list
- #235 (PR #333): a page still loading from a slow site is no longer handed off as hung

Deferred at merge:

- #313: three nits and the browser proof, now #370 and #371
- #345: two verifier nits, now #372
- #350: five nits, now #377
- #235: three nits, now #378

The lane A2 trial (L5-P1) has no result yet, because its success measures haven't been computed for loop 5. Until they are, I can't say whether we keep A2 or revert to a serial lane A.


## P2 candidate C

Six loop 5 PRs are merged on main as of 11:14, and I need one thing from you: a `t_abx.py` run on main with the screen unlocked. The slow-site fix (#235) merged with 9 focus and frontmost checks not exercised because the screen was locked, so it stays unproven until that run.

Merged today (+0800):

- 01:23 – test checking SKILL.md's act-command list against the parser (#197, PR #367)
- 02:19 – date recipe without a field before it, and part lookup after the pacer's wait (#313, PR #368)
- 03:05 – `--settle` waits for the page after the last key (#345, PR #369)
- 07:18 – click presses a native range input's thumb, so the value stays (#346, PR #373)
- 09:39 – tabs lists the agent's own tab chain, current tab marked (#350, PR #375)
- 11:14 – a page still loading from a slow site is no longer handed off as hung (#235, PR #333)

Nits deferred at merge are filed as #370 and #371 (from #313, along with its browser proof), #372 (from #345), #377 (from #350) and #378 (from #235).

The lane A2 trial's success measures are not computed yet for loop 5. If they miss, we revert to a serial lane A.


## P2 candidate D

Six PRs are merged on main, the latest at 11:14 (+0800) today. One thing is needed from you: one unlocked `t_abx.py` run on main. The slow-site fix (PR #333) merged unproven, because the screen was locked and its 9 focus and frontmost checks were not exercised.

Merged so far, oldest first:

- A test checks SKILL.md's act-command list against the parser (#197, PR #367).
- The date recipe works without a field before it, and part lookup comes after the pacer's wait (#313, PR #368).
- `--settle` waits for the page after the last key (#345, PR #369).
- A click presses a native range input's thumb, so the value stays (#346, PR #373).
- `tabs` lists the agent's own tab chain with the current tab marked (#350, PR #375).
- A page still loading from a slow site is no longer handed off as hung (#235, PR #333).

Some nits were deferred at merge:

- Three nits and the browser proof for the date recipe went to #370 and #371.
- Two verifier nits for `--settle` went to #372.
- Five nits for the tabs list went to #377.
- Three nits for the slow-site fix went to #378.

The lane A2 trial (L5-P1) has no verdict yet. Its success measures are not computed for loop 5, so the choice between keeping A2 and reverting to a serial lane A is still open.


## P2 candidate E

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


## P2 candidate F

Loop 5 status as of 11:14 today (+0800): six PRs are merged on main.

- SKILL.md act-command list checked against the parser (#197)
- Date recipe and part lookup fix (#313)
- `--settle` for type (#345)
- Range input click presses the thumb (#346)
- Tab chain listing (#350)
- Slow-loading page no longer handed off as hung (#235)

Nits deferred at merge are filed as #370, #371, #372, #377 and #378.

I need one thing from you. The slow-site fix (#235) is unproven because 9 focus and frontmost checks didn't run with the screen locked. It needs one `t_abx.py` run on main with the screen unlocked.

I haven't computed the lane A2 trial measures for loop 5 yet.


## P2 candidate G

Loop 5 has six fixes merged on main as of 11:14 +0800 today. I need one thing from you: the screen unlocked for one `t_abx.py` run on main.

**Why the run:** the slow-site fix (#235) is unproven. Its 9 focus and frontmost checks were not exercised because the screen was locked. Its report says it needs one unlocked `t_abx.py` run on main.

**Merged, oldest first:**

- 01:23: a test checks SKILL.md's act-command list against the parser (#197, PR #367).
- 02:19: the date recipe works without a field before it, and the part lookup runs after the pacer's wait (#313, PR #368, lane B).
- 03:05: `--settle` waits for the page after the last key (#345, PR #369, lane A).
- 07:18: a click presses a native range input's thumb, so the value stays (#346, PR #373).
- 09:39: `tabs` lists the agent's own tab chain, with the current tab marked (#350, PR #375).
- 11:14: a page still loading from a slow site is not handed off as hung (#235, PR #333).

**Deferred at merge:**

- Date recipe (#313): three nits and the browser proof, now in #370 and #371.
- `--settle` (#345): two verifier nits, now in #372.
- Tab list (#350): five nits, now in #377.
- Slow site (#235): three nits, now in #378.

**Lane A2 trial (L5-P1):** no result yet. The success measures are not computed for loop 5. The trial passes if all of these hold:

- Wall-hours per counted attempt are at least 30% below loop 4's.
- There are zero "SETUP ERROR: port" lines.
- #340 has at most 2 flake comments.
- Nothing is listening on 9335 or 9350 afterwards.

Otherwise lane A reverts to serial.


## P2 candidate H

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

### Problem

`cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer (`abx/abx/cli.py:596-597`). If the tab closes between attach's target list and `cmd_tabs`'s, the agent gets:

```
error: KeyError: 'C'
```

with exit 1. That message tells the agent nothing about what happened or what to do next.

A login popup that closes itself is one way to hit this. The window is a few milliseconds wide, so it is rare, and it reports no false success.

### Reproduction

The script uses a fake browser whose second target list lacks the current tab `C`.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Background

This is finding RV350-1 from code review round 1 of PR #375 (issue #350), with severity nit and lens correctness. The reviewer reproduced it, and it was deferred at merge. The finding is in `evidence/issues/350-tabs-list/r1-review/verdict.json`, and the reproduction output is in `repro-closed-current.txt` in the same directory.


## P3 candidate B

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


## P3 candidate C

`cmd_tabs` fails with `error: KeyError: 'C'`, exit 1, when the current tab closes between attach's target list and `cmd_tabs`'s own. The message tells the agent nothing.

### Cause

`cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer (`abx/abx/cli.py:596-597`).

A login popup that closes itself can trigger this. The window is a few milliseconds wide, so the failure is rare. It reports no false success.

### Reproduce

The repro uses a fake browser whose second target list lacks the current tab C.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

The reviewer reproduced it. The saved output is in `repro-closed-current.txt`, beside the script.

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

Code review round 1 of the tab-list PR (#375, issue #350) raised this as a nit under the correctness lens, and it was deferred at merge. The finding is RV350-1 in `evidence/issues/350-tabs-list/r1-review/verdict.json`.


## P3 candidate D

`cmd_tabs` exits with `error: KeyError: 'C'` when the current tab closes between attach's target list and its own. The message tells the agent nothing about what happened or what to do next.

### Where

`abx/abx/cli.py:596-597`. `cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer.

### When it happens

The tab has to close between the two target lists, as a login popup that closes itself would. The window is a few milliseconds wide, so this is rare. The command reports no false success.

### Reproduction

The script uses a fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

Raise a `Fail` with a plain message when `chain[0]` is absent from `pages`, for example `this tab was closed; run the command again`.

### Origin

Code review round 1 of PR #375 (issue #350) recorded this as finding RV350-1, a correctness nit that was reproduced and then deferred at merge. The verdict is in `evidence/issues/350-tabs-list/r1-review/verdict.json`.


## P3 candidate E

`cmd_tabs` in `abx/abx/cli.py:596-597` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer.

The current tab can close between attach's target list and the one `cmd_tabs` fetches, for example a login popup that closes itself. When that happens, the agent gets this output:

```
error: KeyError: 'C'
```

The command then exits 1, and the message tells the agent nothing. The window is a few milliseconds wide, so this is rare. It reports no false success.

### Reproduction

A fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

The script is `evidence/issues/350-tabs-list/r1-review/repro-closed-current.py`.

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

This was found in round 1 code review of PR #375 (issue #350). It was rated a nit under the correctness lens and deferred at merge. The finding is in `evidence/issues/350-tabs-list/r1-review/verdict.json`.


## P3 candidate F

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


## P3 candidate G

When the current tab closes between attach's target list and `cmd_tabs`'s own, the agent gets `error: KeyError: 'C'` and exit 1, which tells it nothing. A login popup that closes itself is one way to hit this.

### Cause

At `abx/abx/cli.py:596-597`, `cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer.

### Reproduction

The repro script drives a fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

The reviewer reproduced it.

### Suggested fix

Raise a `Fail` with a plain message when `chain[0]` is not in `pages`, for example `this tab was closed; run the command again`.

### Severity

Nit. The window is a few milliseconds wide, so this is rare, and the command reports no false success.

### Origin

This is correctness finding RV350-1 from code review round 1 of PR #375 (issue #350), deferred at merge. The finding is in `evidence/issues/350-tabs-list/r1-review/verdict.json`, and the reproduction output is in `repro-closed-current.txt`.


## P3 candidate H

`cmd_tabs` fails with `error: KeyError: 'C'` and exit 1 when the current tab closes between two target lists. The error tells the agent nothing about what happened.

### Where

`abx/abx/cli.py:596-597`

`cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer.

### When it happens

The tab has to close between attach's target list and `cmd_tabs`'s own, for example a login popup that closes itself. The window is a few milliseconds wide, so this is rare. It does not report a false success.

### Reproduction

The script uses a fake browser whose second target list lacks the current tab `C`.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

Raise a `Fail` with a plain message when `chain[0]` is not in `pages`, for example `this tab was closed; run the command again`.

### Background

This is finding RV350-1 from code review round 1 of PR #375 (issue #350). It was rated a nit under the correctness lens and deferred at merge. The reviewer reproduced it. The finding and reproduction are in `evidence/issues/350-tabs-list/r1-review/` (`verdict.json`, `repro-closed-current.txt`).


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


## P4 candidate B

### Proof

The default lane and lane A2 ran their integration suites at the same time. Lane A2 used `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

| Run | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|
| Default ports, in parallel (`integration-default.txt`) | 215 | 0 | 6 | 676 | 0 |
| A2, in parallel (`integration-a2.txt`) | 213 | 2 | 6 | 676 | 1 |
| A2, same command run alone (`integration-a2-rerun.txt`) | 215 | 0 | 6 | 676 | 0 |

The parallel A2 run had 2 failures. The same command passed with 0 failures when run alone. The saved output does not say what the 2 failures were.

A `grep "SETUP ERROR"` over all three integration files returns 0 lines.

After the parallel runs and again after the rerun, `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exited 1, meaning nothing was listening on either CDP port (`ports-after.txt`, `ports-after-rerun.txt`).

Load average (`sysctl -n vm.loadavg`, 1/5/15 min), Fri Dec 18 2026, PST:

| File | Time | Load |
|---|---|---|
| `loadavg-before.txt` | 07:54:12 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | 08:12:12 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | 08:12:28 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | 08:30:25 | 2.58 3.06 3.69 |

The screen was locked, with frontmost `com.apple.loginwindow` (`screen-state.txt`). For that reason, 6 focus, launch and prerender checks per run were not exercised.

Other checks:

- `cd abx && uv run pytest -q`: 769 passed in 75.52s (`unit.txt`).
- `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exited 0 under node v24.15.0 (`node-check.txt`).


## P4 candidate C

### Proof

The two lanes ran at the same time with no port error and left nothing listening. The A2 run failed 2 checks in parallel and passed all of them when run alone. The saved output does not say which 2 checks failed or why.

All files are in `evidence/skills-lane-a2/`.

#### Integration runs

| Run | File | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default ports, in parallel with the A2 run | `integration-default.txt` | 215 | 0 | 6 | 676 | 0 |
| A2, in parallel | `integration-a2.txt` | 213 | 2 | 6 | 676 | 1 |
| A2, same command, run alone | `integration-a2-rerun.txt` | 215 | 0 | 6 | 676 | 0 |

The A2 runs used `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

Each run left 6 focus, launch and prerender checks unexercised because the screen was locked. `screen-state.txt` shows `com.apple.loginwindow` frontmost.

#### Ports

- A grep for "SETUP ERROR" over the three integration files returns 0 lines.
- Nothing was listening on 9335 or 9336 after the parallel runs. `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exited 1 (`ports-after.txt`).
- The same command exited 1 after the A2 rerun (`ports-after-rerun.txt`).

#### Load

Load averages come from `sysctl -n vm.loadavg` (1, 5 and 15 minutes).

| File | When | 1 min | 5 min | 15 min |
|---|---|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 | 7.03 | 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 | 6.98 | 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 | 3.53 | 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 | 3.40 | 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 | 3.06 | 3.69 |

#### Other checks

- Unit tests: `cd abx && uv run pytest -q` reports 769 passed in 75.52s (`unit.txt`).
- Script syntax: `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 on node v24.15.0 (`node-check.txt`).


## P4 candidate D

### Proof

The default lane and lane A2 ran their integration suites in parallel on one machine. No `SETUP ERROR` line appears in any of the three integration files, and nothing was listening on 9335 or 9336 afterwards. The parallel A2 run did end with 2 FAIL; the same A2 command run alone passed.

| Run | File | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default ports, in parallel with A2 | `integration-default.txt` | 215 | 0 | 6 | 676 | 0 |
| A2, in parallel with default | `integration-a2.txt` | 213 | 2 | 6 | 676 | 1 |
| A2, alone | `integration-a2-rerun.txt` | 215 | 0 | 6 | 676 | 0 |

Both A2 runs used `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

After the parallel runs and again after the rerun, `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exited 1 with nothing listening (`ports-after.txt`, `ports-after-rerun.txt`).

The screen was locked throughout, with `com.apple.loginwindow` frontmost (`screen-state.txt`). The 6 checks not exercised in each run are the focus, launch and prerender checks.

Load averages from `sysctl -n vm.loadavg`:

| File | When | 1 min | 5 min | 15 min |
|---|---|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 | 7.03 | 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 | 6.98 | 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 | 3.53 | 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 | 3.40 | 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 | 3.06 | 3.69 |

Two further checks passed:

- `cd abx && uv run pytest -q` gave 769 passed in 75.52s (`unit.txt`).
- `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exited 0 on node v24.15.0 (`node-check.txt`).

All raw files are in `evidence/skills-lane-a2/`.


## P4 candidate E

### Proof

The default lane and lane A2 ran their integration suites in parallel on one machine. There were no `SETUP ERROR` lines in any integration output, and nothing was left listening on 9335 or 9336 afterwards.

The parallel A2 run did not pass, though: it had 2 failures and exited 1. The same A2 command run alone passed with 0 failures. The summaries recorded here do not say which two checks failed or why.

All raw files are in `evidence/skills-lane-a2/`.

#### Integration runs

Lane A2 ran with `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`. The default lane ran on the default ports.

| Run | File | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default lane, in parallel with A2 | `integration-default.txt` | 215 | 0 | 6 | 676 | 0 |
| Lane A2, in parallel with default | `integration-a2.txt` | 213 | 2 | 6 | 676 | 1 |
| Lane A2, alone | `integration-a2-rerun.txt` | 215 | 0 | 6 | 676 | 0 |

The 6 checks not exercised in each run are focus, launch and prerender checks. The screen was locked, and `screen-state.txt` records the frontmost app as `com.apple.loginwindow`.

#### Ports

- `grep "SETUP ERROR"` over the three integration files finds 0 lines.
- `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exited 1 (nothing listening) after the parallel runs (`ports-after.txt`) and again after the rerun (`ports-after-rerun.txt`).

#### Machine load

Load averages are from `sysctl -n vm.loadavg`.

| File | When | 1 min | 5 min | 15 min |
|---|---|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 | 7.03 | 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 | 6.98 | 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 | 3.53 | 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 | 3.40 | 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 | 3.06 | 3.69 |

#### Other checks

- Unit tests: `cd abx && uv run pytest -q` gave 769 passed in 75.52s (`unit.txt`).
- Script syntax: `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exited 0 on node v24.15.0 (`node-check.txt`).


## P4 candidate F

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


## P4 candidate G

### Proof

The default lane and lane A2 ran their integration suites in parallel with zero `SETUP ERROR` lines and nothing left listening afterwards. The parallel A2 run did not pass clean: it ended with 2 FAIL and exit 1. The same A2 command, run alone, passed all 215 checks. This section records no cause for the two failures.

Lane A2 ran with `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

| Run | File | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default ports, in parallel with A2 | `integration-default.txt` | 215 | 0 | 6 | 676 | 0 |
| A2, in parallel with default | `integration-a2.txt` | 213 | 2 | 6 | 676 | 1 |
| A2, same command, alone | `integration-a2-rerun.txt` | 215 | 0 | 6 | 676 | 0 |

#### Ports

- `grep "SETUP ERROR"` over the three integration files returns 0 lines.
- `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exited 1 (nothing listening) after the parallel runs (`ports-after.txt`) and again after the rerun (`ports-after-rerun.txt`).

#### Machine load

Load averages come from `sysctl -n vm.loadavg`.

| File | When | 1 min | 5 min | 15 min |
|---|---|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 | 7.03 | 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 | 6.98 | 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 | 3.53 | 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 | 3.40 | 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 | 3.06 | 3.69 |

#### Not exercised

The screen was locked (`screen-state.txt`: frontmost `com.apple.loginwindow`), so 6 focus, launch and prerender checks per run were not exercised.

#### Other checks

- `cd abx && uv run pytest -q` gave 769 passed in 75.52s (`unit.txt`).
- `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exited 0 on node v24.15.0 (`node-check.txt`).


## P4 candidate H

### Proof

The two lanes ran at the same time and neither hit a port error. The A2 run failed 2 checks in parallel, then passed all of them when run alone. The saved output does not say which 2 checks failed or why.

All raw files are in `evidence/skills-lane-a2/`.

#### Integration runs

The A2 lane ran with `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

| Run | File | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default ports, in parallel with A2 | `integration-default.txt` | 215 | 0 | 6 | 676 | 0 |
| A2, in parallel with default | `integration-a2.txt` | 213 | 2 | 6 | 676 | 1 |
| A2, same command, run alone | `integration-a2-rerun.txt` | 215 | 0 | 6 | 676 | 0 |

The 6 checks not exercised in each run are focus, launch and prerender checks. The screen was locked, with `com.apple.loginwindow` frontmost (`screen-state.txt`).

#### No port clash

- `grep "SETUP ERROR"` over the three integration files finds 0 lines.
- After the parallel runs, `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exited 1, with nothing listening (`ports-after.txt`).
- The same command after the rerun also exited 1, with nothing listening (`ports-after-rerun.txt`).

#### Load average

From `sysctl -n vm.loadavg` (1, 5 and 15 minutes):

| File | When | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

#### Other checks

- Unit tests: `cd abx && uv run pytest -q` gave 769 passed in 75.52s (`unit.txt`).
- Script syntax: `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exited 0 on node v24.15.0 (`node-check.txt`).
