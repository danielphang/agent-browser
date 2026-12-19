# Judge packet

For each passage: the SOURCE (with its context), then candidate drafts labelled A–F in random order. The SOURCE is the material each candidate was written from.


---

# P1
Context: Task: write the description (body) of the pull request that merges this branch. Readers: the project owner, who reviews it in under a minute. The material is the branch's commit list, the messages of its code and test commits, and the diff summary of the files outside evidence/.

## SOURCE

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

A click on a native range input now presses the input's thumb, so the value stays put (#346).

### Problem

`click_node` took its press point from the input's whole box, which is a point on the track. Chrome moved the thumb to that point. On main, the value changed in 23 of 25 clicks on `rangethumb.html`.

### Change

- **Press point.** The point now comes from the thumb's box. The thumb is the `DIV id="thumb"` in the input's user-agent shadow tree. `page.py` finds it with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts.
- **Guards.** Every guard and hit test still judges the input, so a cover is named as on main.
- **Cropped thumb.** A custom thumb larger than its range, cropped by an `overflow:hidden` box, used to get a point in the cropped part. Chrome hit-tested that point to `<body>`, and click and hover failed with "covered by body". The point is now drawn from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box. The verifier found this in round 1 (V346-1).
- **Own attributes.** `_parts` tested the node it was given before that node's shadow tree. So `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track. In real Chrome the value moved in 9 of 10 clicks while abx printed ok. `first_part` shares the walk, so `<input type=date role=spinbutton>` was pressed in its own box when it should have been pressed in its first part. `_parts` now yields only nodes below the one it is given, which fixes both callers. Code review found this in round 1 (R346-1).
- **Refactor.** `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and the thumb lookup.

### Tests

- `abx/tests/test_range_click.py` uses a fake Chrome. It checks that the press lands inside the thumb's box at the low end, at the high end, on a vertical range, and with a custom thumb larger than its input. It also checks that a range under a named dialog is still refused, with the dialog named.
- The cropped-thumb tests failed on the branch before their fix: 24 of 40 with `NotClickable: covered by body`.
- The own-attribute tests failed on the unfixed `page.py`: 21 of 21 (`rvf1-coder/red.txt`).
- `abx/tests/test_type.py` gains 18 lines.
- `stealth-check/t_abx.py` checks 219–221 run on `stealth-check/www/rangethumb.html`. They check that the value is unchanged with no input or change event, that the range has focus, and that exactly one trusted mousedown lands inside the thumb box. The test reads the thumb box from the UA shadow tree. `probe.js` logs each mousedown's `isTrusted`.

### Docs

`DESIGN-abx.md`, `TELLS.md` (C3) and `DECISIONS.md` are updated. The commit message also names `skills/browser/SKILL.md`.

### Check before merging

The diff summary outside `evidence/` lists six files. It shows no change to `skills/browser/SKILL.md` or to anything under `stealth-check/`, although the commit messages name them.

| File | Lines |
|---|---|
| `DECISIONS.md` | 52 + |
| `DESIGN-abx.md` | 10 +- |
| `TELLS.md` | 2 +- |
| `abx/abx/page.py` | 43 +- |
| `abx/tests/test_range_click.py` | 195 + |
| `abx/tests/test_type.py` | 18 + |

`evidence/` holds the coder, verifier and code-review records for each round, plus the gatekeeper report, the gates and the rebased unit run.


## P1 candidate B

Fixes #346: a click on a native range input moved its value. `click_node` took its press point from the input's whole box, which is a point on the track, and Chrome moved the thumb there. On `rangethumb.html`, main changed the value in 23 of 25 clicks.

### Change (`abx/abx/page.py`)

- **Press the thumb.** The press point now comes from the thumb's box: the `DIV id="thumb"` in the input's user-agent shadow tree. It is found with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main. `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and the thumb lookup.
- **Keep the point inside the input.** A custom thumb that is larger than its range and cropped by an `overflow:hidden` box could get a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with `covered by body`. The point is now drawn from the part of the thumb's box that lies inside the input's box. If the two boxes don't overlap, it falls back to the thumb's box.
- **Never treat the input as its own part.** `_parts` tested the node it was given before that node's shadow tree:
  - `<input type=range id=thumb>` stood in for its own thumb. In real Chrome the value moved in 9 of 10 clicks, and abx printed ok.
  - `<input type=date role=spinbutton>` was pressed in its box instead of its first part.

  `_parts` now yields only nodes below the one it is given, which fixes both callers.

### Tests

- `abx/tests/test_range_click.py` (fake Chrome) checks that the press lands inside the thumb's box. Cases: low end, high end, vertical, a custom thumb larger than its input, and a cropped thumb under click and hover. A range under a named dialog is still refused, and the dialog is named. It also covers an input whose own attributes match a part.
- `abx/tests/test_type.py`: +18 lines.
- `stealth-check/t_abx.py` checks 219–221 on `stealth-check/www/rangethumb.html` check four things: the value is unchanged, no input/change event fires, the range is focused, and there is one trusted mousedown inside the thumb box. The thumb box is read test-side from the UA shadow tree. `probe.js` logs each mousedown's `isTrusted`.
- Red before each fix:
  - Cropped-thumb tests: 24 of 40 failed with `NotClickable: covered by body`.
  - Own-attribute tests: 21 of 21 failed (`rvf1-coder/red.txt`).

### Docs

`DECISIONS.md`, `DESIGN-abx.md`, `TELLS.md` (C3).

`evidence/` holds the coder, verifier and code-review rounds and the gatekeeper report, with gates and a rebased unit run.


## P1 candidate C

A click on a native range input now presses the input's thumb, so the value stays (#346).

### Problem

`click_node` took its press point from the input's whole box. That point lands on the track, and Chrome moved the thumb there. On main, the value changed in 23 of 25 clicks on `rangethumb.html`.

### Changes in `abx/abx/page.py`

- **Press the thumb.** The press point now comes from the thumb's box: the `DIV id="thumb"` in the input's user-agent shadow tree. abx finds it with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as on main. `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and the thumb lookup.
- **Keep the point inside the input's box.** A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with "covered by body". The point now comes from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box. This fixes a round 1 verifier finding (V346-1).
- **Skip the input's own attributes.** `_parts` tested the node it was given before that node's shadow tree. So `<input type=range id=thumb>` stood in for its own thumb, and the click pressed anywhere on the track. In real Chrome the value moved 9 of 10 times while abx printed ok. `first_part` shares the walk, so it pressed `<input type=date role=spinbutton>` in its box when the press belongs on its first part. `_parts` now yields only nodes below the one it is given, which fixes both callers. This fixes a round 1 code review finding (R346-1).

### Tests

- `abx/tests/test_range_click.py` uses a fake Chrome. The press lands inside the thumb's box at the low end, at the high end, on a vertical range, and for a custom thumb larger than its input. A range under a named dialog is still refused, naming the dialog.
- The cropped-thumb tests cover click and hover. On the branch's `page.py` before that fix, 24 of 40 failed with `NotClickable: covered by body`.
- The own-attribute tests were 21 of 21 red on the unfixed `page.py` (`rvf1-coder/red.txt`).
- `stealth-check/t_abx.py` checks 219-221 on `stealth-check/www/rangethumb.html`: the value is unchanged with no input or change event, the range is focused, and one trusted mousedown lands inside the thumb box. The test reads the thumb box from the UA shadow tree. `probe.js` logs each mousedown's `isTrusted`.

### Docs

`DESIGN-abx.md`, `skills/browser/SKILL.md`, `TELLS.md` C3 and `DECISIONS.md`.

### Diff outside `evidence/`

```
 DECISIONS.md                  |  52 +
 DESIGN-abx.md                 |  10 +-
 TELLS.md                      |   2 +-
 abx/abx/page.py               |  43 +-
 abx/tests/test_range_click.py | 195 +
 abx/tests/test_type.py        |  18 +
```

`evidence/` holds the coder and verifier reports for each round, two code reviews, and the gatekeeper report with gates and a rebased unit run.


## P1 candidate D

Fixes #346. A click on a native range input now presses the input's thumb, so the value stays put. Before this branch, `click_node` took its press point from the input's whole box, which is a point on the track, and Chrome moved the thumb there. On main, the value changed in 23 of 25 clicks on `rangethumb.html`.

### Changes in `abx/abx/page.py`

- **Press the thumb.** The press point now comes from the thumb's box: the `DIV id="thumb"` in the input's user-agent shadow tree. `DOM.describeNode` (allowlisted) finds it, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so the error names a cover the same way it does on main. `_spinbuttons` becomes `_parts(node, name, value)`, and `first_part` and the thumb lookup share it.
- **Keep the point inside the input.** A custom thumb larger than its range and cropped by an `overflow:hidden` box got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with "covered by body" (verifier finding V346-1). The point now comes from the part of the thumb's box that lies inside the input's box. With no overlap, it comes from the whole thumb box.
- **Search only below the input.** `_parts` tested the node it was given before that node's shadow tree, so `<input type=range id=thumb>` stood in for its own thumb. The click then pressed anywhere on the track: in real Chrome the value moved 9 of 10 times while abx printed ok. Because `first_part` shares the walk, it pressed `<input type=date role=spinbutton>` in its box and missed its first part (review finding R346-1). `_parts` now yields only nodes below the one it is given, which fixes both callers.

### Tests

- `abx/tests/test_range_click.py` uses a fake Chrome. The press lands inside the thumb's box at the low end, at the high end, on a vertical range, and on a custom thumb larger than its input. A range under a named dialog is still refused, and the error names the dialog.
- The cropped-thumb tests fail on the branch's earlier `page.py`: 24 of 40 fail with `NotClickable: covered by body`.
- The own-attribute tests fail 21 of 21 on the unfixed `page.py` (`rvf1-coder/red.txt`). `abx/tests/test_type.py` gains 18 lines.
- `stealth-check/t_abx.py` checks 219-221 run on `stealth-check/www/rangethumb.html`. They check that the value stays unchanged with no input or change event, that the range has focus, and that exactly one trusted mousedown lands inside the thumb box. The test reads the thumb box from the UA shadow tree. `probe.js` logs each mousedown's `isTrusted`.

### Docs

`DESIGN-abx.md`, `skills/browser/SKILL.md`, `TELLS.md` C3 and `DECISIONS.md`.

The `evidence/` commits hold the coder and verifier reports for each round, both code reviews, and the gatekeeper report with gates and a rebased unit run.


## P1 candidate E

Fixes a click on a native range input moving its value (#346).

### Problem
`click_node` took its press point from the range input's whole box, which is a point on the track. Chrome moved the thumb to that point, so on main a click changed the value in 23 of 25 clicks on `rangethumb.html`.

### Fix (`abx/abx/page.py`)
- **Press the thumb.** The press point now comes from the thumb's box: the `DIV id="thumb"` in the input's user-agent shadow tree. It is found with the allowlisted `DOM.describeNode`, the same way `first_part` finds date parts. Every guard and hit test still judges the input, so a cover is named as it is on main.
- **Shared helper.** `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and the thumb lookup.
- **Cropped thumbs (verifier V346-1).** A custom thumb larger than its range, cropped by an `overflow:hidden` box, could get a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with `covered by body`. The point is now drawn from the part of the thumb's box that lies inside the input's box. If there is no overlap, the thumb's box is used.
- **An input's own attributes (review R346-1).** `_parts` tested the node it was given before that node's shadow tree, which caused two bugs:
  - `<input type=range id=thumb>` stood in for its own thumb, so the click pressed anywhere on the track. In real Chrome the value moved 9 of 10 times while abx printed `ok`.
  - `<input type=date role=spinbutton>` was pressed in its own box instead of its first part.

  `_parts` now yields only nodes below the one it is given, which fixes both callers.

### Tests
- `abx/tests/test_range_click.py` uses a fake Chrome. It checks that the press lands inside the thumb's box at the low end, at the high end, on a vertical range, and with a custom thumb larger than its input. It also checks that a range under a named dialog is still refused, with the dialog named.
- Cropped-thumb tests for click and hover: 24 of 40 failed with `NotClickable: covered by body` before the fix.
- Tests for an input whose own attributes match a part, including `abx/tests/test_type.py`: 21 of 21 failed on the unfixed `page.py`.
- `stealth-check/t_abx.py` checks 219–221 on `stealth-check/www/rangethumb.html` cover three things:
  - The value is unchanged, with no `input` or `change` event.
  - The range is focused.
  - There is one trusted `mousedown` inside the thumb box.

### Docs
`DESIGN-abx.md`, `TELLS.md` (C3), `DECISIONS.md`.


## P1 candidate F

Fixes #346. A click on a native range input now presses the input's thumb, so the value stays where it was.

### What changed

- `click_node` took its press point from the input's whole box, which is a point on the track, and Chrome moved the thumb there. On main, the value changed in 23 of 25 clicks on `rangethumb.html`.
- The press point now comes from the thumb's box: the `DIV id="thumb"` in the input's user-agent shadow tree. The allowlisted `DOM.describeNode` finds it, the same way `first_part` finds date parts.
- Every guard and hit test still judges the input, so a cover is named as on main.
- `_spinbuttons` becomes `_parts(node, name, value)`, shared by `first_part` and `thumb`.

### Fixes from verification and review

- **Cropped thumb** (verifier finding V346-1). A custom thumb larger than its range, cropped by an `overflow:hidden` box, got a point in the cropped part. Chrome hit-tests that point to `<body>`, so click and hover failed with "covered by body". The point now comes from the part of the thumb's box inside the input's box. With no overlap, it comes from the thumb's box.
- **Input's own attributes** (review finding R346-1). `_parts` tested the node it was given before that node's shadow tree. As a result, `<input type=range id=thumb>` stood in for its own thumb and the click pressed anywhere on the track. In real Chrome the value moved 9 of 10 times while abx printed ok. `first_part` shares the walk, so `<input type=date role=spinbutton>` was pressed in its box instead of its first part. `_parts` now yields only nodes below the one it is given, which fixes both callers.

### Tests

- `abx/tests/test_range_click.py` uses a fake Chrome. The press lands inside the thumb's box at the low end, at the high end, on a vertical range, and with a custom thumb larger than its input. A range under a named dialog is still refused, and the error names the dialog.
- The cropped-thumb tests were red on the branch's `page.py` before their fix: 24 of 40 failed with `NotClickable: covered by body`.
- The own-attribute tests were red on the unfixed `page.py`: 21 of 21 failed (`rvf1-coder/red.txt`).
- `stealth-check/t_abx.py` checks 219-221 run on `stealth-check/www/rangethumb.html`. They check that the value is unchanged with no input or change event, that the range has focus, and that one trusted mousedown lands inside the thumb box. The test reads the thumb box from the UA shadow tree. `probe.js` logs each mousedown's `isTrusted`.

### Files

Code and tests: `abx/abx/page.py`, `abx/tests/test_range_click.py`, `abx/tests/test_type.py`. Docs: `DESIGN-abx.md`, `TELLS.md` (C3), `DECISIONS.md`.

The commit messages also name `skills/browser/SKILL.md`, `stealth-check/t_abx.py`, `stealth-check/www/rangethumb.html` and `probe.js`, but the diff summary outside `evidence/` doesn't list them.

`evidence/` holds the coder, verifier and code review reports for each round, plus the gatekeeper report, gates and rebased unit run.


---

# P2
Context: Task: write a reply to the owner, who asked in chat: "Where's loop 5 at, and do you need anything from me?" Readers: the owner, one person, reading on a phone. The material is the coordinator's raw notes.

## SOURCE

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

Yes, one thing needs you. The #235 fix (PR #333) merged, but 9 of its focus and frontmost checks didn't run because the screen was locked. Its report says it needs one `t_abx.py` run on main with the screen unlocked.

As of 11:14 (+0800) on 2026-12-19, loop 5 has merged six changes to main:

- 01:23: a test that checks SKILL.md's act-command list against the parser (#197, PR #367)
- 02:19: the date recipe works with no field before it, and the part lookup runs after the pacer's wait (#313, PR #368, lane B)
- 03:05: `--settle` waits for the page after the last key (#345, PR #369, lane A)
- 07:18: a click presses a native range input's thumb, so the value stays (#346, PR #373)
- 09:39: `tabs` lists the agent's own tab chain and marks the current tab (#350, PR #375)
- 11:14: a page still loading from a slow site no longer gets handed off as hung (#235, PR #333)

Some review notes went to follow-up issues at merge:

- #313: three nits and the browser proof, in #370 and #371
- #345: two verifier nits, in #372
- #350: five nits, in #377
- #235: three nits, in #378

The lane A2 trial results (L5-P1) aren't computed yet for loop 5. To pass, the trial needs all of these:

- wall-hours per counted attempt at least 30% below loop 4's
- zero `SETUP ERROR: port` lines
- at most 2 flake comments on #340
- nothing listening on 9335 or 9350 afterwards

If any measure misses, lane A goes back to serial.


## P2 candidate B

Loop 5 status as of 2026-12-19 11:14 +0800: six PRs merged on main.

- #197: SKILL.md act-command list checked against the parser (PR #367)
- #313: date recipe fix (PR #368)
- #345: `--settle` (PR #369)
- #346: range click presses the thumb (PR #373)
- #350: `tabs` lists the agent's tab chain (PR #375)
- #235: a slow-loading page is no longer handed off as hung (PR #333)

Deferred nits went to #370, #371, #372, #377 and #378. #370/#371 also include the browser proof for #313.

**What I need from you:** one `t_abx.py` run on main with the screen unlocked. #235 merged with 9 focus and frontmost checks not exercised, because the screen was locked.

The lane A2 trial measures for loop 5 haven't been computed yet. If they miss, we revert to a serial lane A.


## P2 candidate C

Loop 5 has six merges on main as of 11:14 (+0800) on 2026-12-19. One item needs an unlocked screen.

**Needs an unlocked screen:** the fix that stops a slow-loading page from being handed off as hung (#235, PR #333). Its 9 focus and frontmost checks didn't run because the screen was locked. The report says it needs one `t_abx.py` run on main with the screen unlocked.

**Merged (time +0800):**
- 01:23: a test that checks SKILL.md's act-command list against the parser (#197, PR #367)
- 02:19: a fix for the date recipe when no field comes before it (#313, PR #368, lane B)
- 03:05: `--settle`, which waits for the page after the last key (#345, PR #369, lane A)
- 07:18: a click on a range input now presses its thumb, so the value stays (#346, PR #373)
- 09:39: tab listing shows the agent's own tab chain and marks the current tab (#350, PR #375)
- 11:14: the slow-site fix above (#235, PR #333)

**Deferred to follow-up issues:**
- Date recipe: three nits and the browser proof (#370, #371)
- `--settle`: two verifier nits (#372)
- Tab listing: five nits (#377)
- Slow-site fix: three nits (#378)

**Lane A2 trial (L5-P1):** I haven't computed the loop 5 numbers yet. The trial passes if all of these hold:
- wall-hours per counted attempt are at least 30% below loop 4's
- zero "SETUP ERROR: port" lines
- at most 2 flake comments on #340
- nothing is listening on 9335 or 9350 afterwards

If any of these fails, lane A goes back to serial.


## P2 candidate D

As of 11:14 today (+0800), six PRs from loop 5 are merged on main:

- #197: SKILL.md act-command list checked against the parser (PR #367)
- #313: date recipe fix (PR #368, lane B)
- #345: `--settle` (PR #369, lane A)
- #346: range input click keeps its value (PR #373)
- #350: `tabs` lists the agent's own tab chain (PR #375)
- #235: a slow-loading page is no longer handed off as hung (PR #333)

The leftover nits went to follow-up issues: #370, #371, #372, #377, #378. #313's browser proof is in #370/#371.

**One open item for you:** #235 isn't fully proven. Its 9 focus and frontmost checks didn't run because the screen was locked. The report says it needs one `t_abx.py` run on main with the screen unlocked.

The lane A2 trial results (L5-P1) aren't computed for loop 5 yet. If A2 misses its targets, we go back to a serial lane A.


## P2 candidate E

Loop 5 has merged six PRs to main. One item may need you: the slow-site fix (#235) needs one `t_abx.py` run on main with the screen unlocked.

That fix is merged but unproven. Nine focus and frontmost checks did not run because the screen was locked.

**Merged so far** (times +0800, notes as of 2026-12-19 11:14):
- 01:23 A test checks SKILL.md's act-command list against the parser (#197, PR #367).
- 02:19 The date recipe works without a field before it, and part lookup runs after the pacer's wait (#313, PR #368).
- 03:05 `type --settle` waits for the page after the last key (#345, PR #369).
- 07:18 A click on a native range input presses its thumb, so the value stays (#346, PR #373).
- 09:39 `tabs` lists the agent's own tab chain and marks the current tab (#350, PR #375).
- 11:14 A page still loading from a slow site is not handed off as hung (#235, PR #333).

**Deferred to follow-up issues:**
- Date recipe: three nits and the browser proof (#370, #371).
- `--settle`: two verifier nits (#372).
- Tab list: five nits (#377).
- Slow-site fix: three nits (#378).

**Lane A2 trial:** the success measures are not computed yet for loop 5. The trial passes with all four of these:
- Wall-hours per counted attempt at least 30% below loop 4's.
- Zero "SETUP ERROR: port" lines.
- At most 2 flake comments on #340.
- Nothing listening on 9335 or 9350 afterwards.

If any one fails, lane A goes back to serial.


## P2 candidate F

Loop 5 has merged six PRs as of 11:14 (+0800) on 2026-12-19. One item may need you: the slow-site hang fix (#235) still needs one unlocked `t_abx.py` run on main.

**Merged on main (+0800):**

- 01:23: test that checks SKILL.md's act-command list against the parser (#197, PR #367)
- 02:19: date recipe fix for type (#313, PR #368, lane B)
- 03:05: `--settle` for type, which waits for the page after the last key (#345, PR #369, lane A)
- 07:18: click presses a range input's thumb, so the value stays (#346, PR #373)
- 09:39: tabs lists the agent's own tab chain, with the current tab marked (#350, PR #375)
- 11:14: a page still loading from a slow site is no longer handed off as hung (#235, PR #333)

**Not yet proven:** for #235, 9 focus and frontmost checks weren't exercised because the screen was locked. The report says the PR needs one unlocked `t_abx.py` run on main.

**Deferred to follow-up issues:**

- #313: three nits and the browser proof, in #370 and #371
- #345: two verifier nits, in #372
- #350: five nits, in #377
- #235: three nits, in #378

**Lane A2 trial (L5-P1):** the success measures aren't computed yet for loop 5. To pass, the trial needs:

- wall-hours per counted attempt at least 30% below loop 4's
- zero "SETUP ERROR: port" lines
- at most 2 flake comments on #340
- nothing listening on 9335 or 9350 afterwards

If it misses, lane A goes back to serial.


---

# P3
Context: Task: write the body of a new GitHub issue for this bug, so a coder agent can pick it up. Readers: the coder agent and the project owner. The material is the code reviewer's finding and its reproduction.

## SOURCE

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

`abx tabs` fails with a bare `KeyError` when the current tab closes during the command.

### What happens

`cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer (`abx/abx/cli.py:596-597`). If the tab closes between attach's target list and `cmd_tabs`'s list, the agent gets `error: KeyError: 'C'` and exit 1. A login popup that closes itself can do this. The message tells the agent nothing.

### Impact

The window is a few milliseconds wide, so this is rare. It reports no false success.

### Reproduce

A fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

Code review round 1 of PR #375 for the tab-list issue (#350) found this and rated it a nit (RV350-1, correctness lens). It was deferred at merge. Evidence: `evidence/issues/350-tabs-list/r1-review/verdict.json` and `repro-closed-current.txt`.


## P3 candidate B

`cmd_tabs` exits with a bare `KeyError` when the current tab closes while the tab list is being read. The message tells the agent nothing.

### Where

`abx/abx/cli.py:596-597`

### What happens

`cmd_tabs` indexes `pages[self.tab.target_id]`. It does not check that the current tab is still in the second `Target.getTargets` answer. A tab can close between attach's target list and the list in `cmd_tabs`, for example a login popup that closes itself. When that happens, the agent gets this output with exit 1:

```
error: KeyError: 'C'
```

The window is a few milliseconds wide, so this is rare. It reports no false success.

### Reproduce

The repro uses a fake browser whose second target list lacks the current tab C.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

Script: `evidence/issues/350-tabs-list/r1-review/repro-closed-current.py`

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

Code review found this in round 1 of the tab-listing PR (finding RV350-1, PR #375, issue #350). It was rated a correctness nit and deferred at merge. Verdict: `evidence/issues/350-tabs-list/r1-review/verdict.json`.


## P3 candidate C

`abx tabs` fails with an unhelpful `KeyError` when the current tab closes while the command runs. The output gives the agent no hint of what happened.

### Where

`cmd_tabs` in `abx/abx/cli.py:596-597` indexes `pages[self.tab.target_id]`. It doesn't check that the current tab still appears in the second `Target.getTargets` answer.

### When it happens

`attach` reads one target list, and `cmd_tabs` reads a second. If the current tab closes between the two reads, the command prints `error: KeyError: 'C'` and exits 1. A login popup that closes itself can cause this. The window is a few milliseconds wide, so this is rare. The command never reports a false success.

### Reproduce

The repro uses a fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Background

The code review of PR #375 (issue #350, round 1) found this as a correctness nit (finding RV350-1) and reproduced it. The fix was deferred at merge. The review suggested either this separate fix or folding it into the follow-up issue. Evidence: `evidence/issues/350-tabs-list/r1-review/verdict.json` and `repro-closed-current.txt`.


## P3 candidate D

### Summary
`tabs` crashes with an unhelpful `KeyError` if the current tab closes while the command is running.

### Details
In `abx/abx/cli.py:596-597`, `cmd_tabs` indexes `pages[self.tab.target_id]`. It does not check that the current tab is still in the second `Target.getTargets` answer.

A tab can close between attach's target list and `cmd_tabs`'s list, for example a login popup that closes itself. When that happens, the agent gets this, which tells it nothing:

```
error: KeyError: 'C'
```

The command exits with code 1.

The window is a few milliseconds wide, so this is rare. It does not report a false success.

### Reproduction
The repro uses a fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix
When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin
Finding RV350-1 (severity: nit, lens: correctness) from code review round 1 of PR #375 (issue #350). It was deferred at merge. Evidence is in `evidence/issues/350-tabs-list/r1-review/`.


## P3 candidate E

### `abx tabs` fails with `KeyError` if the current tab closes mid-command

Deferred from code review round 1 of PR #375 (#350), finding RV350-1. Severity: nit. Lens: correctness.

### Problem

At `abx/abx/cli.py:596-597`, `cmd_tabs` indexes `pages[self.tab.target_id]`. It does not first check that the current tab is still in the second `Target.getTargets` answer.

Suppose the tab closes between attach's target list and `cmd_tabs`'s target list, for example a login popup that closes itself. The agent then gets this, which tells it nothing:

```
error: KeyError: 'C'
```

with exit 1.

The window is a few milliseconds wide, so this is rare. It reports no false success.

### Reproduction

The repro uses a fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

Script and output: `evidence/issues/350-tabs-list/r1-review/repro-closed-current.py`, `repro-closed-current.txt`.

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.


## P3 candidate F

`abx tabs` fails with a bare `error: KeyError: 'C'` (exit 1) if the current tab closes while the command runs. Make it fail with a plain message.

### Where

`abx/abx/cli.py:596-597`, in `cmd_tabs`.

### What happens

`cmd_tabs` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer. If the tab closes between attach's target list and `cmd_tabs`'s target list, the agent gets `error: KeyError: 'C'` and exit 1, which tells it nothing. A login popup that closes itself can do this.

The window is a few milliseconds wide, so this is rare. The command reports no false success.

### Reproduction

The script uses a fake browser whose second target list lacks the current tab C:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

### Suggested fix

When `chain[0]` is not in `pages`, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.

### Origin

Code review round 1 of PR #375 (issue #350) found this as finding RV350-1: severity nit, correctness lens. The fix was deferred at merge. Evidence: `evidence/issues/350-tabs-list/r1-review/verdict.json` and `repro-closed-current.txt`.


---

# P4
Context: Task: write the "Proof" section of a REPORT.md for a change that adds a second browser lane (A2) with its own integration ports, so two integration runs can share one machine. Readers: the project owner, checking the claim that the two lanes ran at the same time with no port clash. The material is the raw output the runs saved.

## SOURCE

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

**Parallel runs.** The default-port run and the A2 run (`ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`) ran in parallel:

| Run | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|
| Default (`integration-default.txt`) | 215 | 0 | 6 | 676 | 0 |
| A2, parallel (`integration-a2.txt`) | 213 | **2** | 6 | 676 | 1 |
| A2, rerun alone (`integration-a2-rerun.txt`) | 215 | 0 | 6 | 676 | 0 |

The A2 run failed 2 checks while it ran in parallel, and passed when rerun alone with the same command. The saved summaries do not record which checks failed.

**No port clash recorded:**

- `grep "SETUP ERROR"` over the three integration files: 0 lines.
- `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` after the parallel runs (`ports-after.txt`) and after the rerun (`ports-after-rerun.txt`): `lsof` exit 1 both times, so nothing was listening.
- Only the two CDP ports were checked. Web port 8871 was not.

**Load** (`sysctl -n vm.loadavg`, 1/5/15 min):

| Sample | Time (PST) | Load |
|---|---|---|
| Before parallel runs | Fri Dec 18 07:54:12 2026 | 7.52 7.03 5.30 |
| 20 s into parallel runs | — | 7.14 6.98 5.32 |
| After parallel runs | Fri Dec 18 08:12:12 2026 | 2.74 3.53 4.33 |
| Before A2 rerun | Fri Dec 18 08:12:28 2026 | 2.36 3.40 4.27 |
| After A2 rerun | Fri Dec 18 08:30:25 2026 | 2.58 3.06 3.69 |

**Not exercised.** The screen was locked: `screen-state.txt` shows frontmost `com.apple.loginwindow`. Per run, 6 focus, launch and prerender checks were not exercised.

**Other gates:**

- `cd abx && uv run pytest -q`: 769 passed in 75.52s (`unit.txt`).
- `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js`: exit 0, on node v24.15.0 (`node-check.txt`).


## P4 candidate B

### Proof

The default lane and lane A2 ran their integration suites at the same time on one machine, and no run logged a port setup error. `grep "SETUP ERROR"` over the three integration output files returns 0 lines.

| Run | Ports and base | SUMMARY | Exit |
|---|---|---|---|
| Default, in parallel with A2 (`integration-default.txt`) | default | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |
| A2, in parallel with default (`integration-a2.txt`) | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2` | 213 PASS, 2 FAIL, 6 not exercised, 676 INFO | 1 |
| A2, same command run alone (`integration-a2-rerun.txt`) | same as above | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |

The parallel A2 run had 2 failures. The saved output doesn't say which checks failed or why. The same A2 command, run alone, passed.

No browser stayed listening after either round. `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1 (nothing listening) after the parallel runs (`ports-after.txt`) and after the rerun (`ports-after-rerun.txt`).

Load average from `sysctl -n vm.loadavg` (1, 5 and 15 minutes):

| File | Time | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

The screen was locked during the runs: the frontmost app was `com.apple.loginwindow` (`screen-state.txt`). Each run left 6 focus, launch and prerender checks not exercised.

The unit suite passes: `cd abx && uv run pytest -q` reports 769 passed in 75.52s (`unit.txt`). On node v24.15.0, `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 (`node-check.txt`).


## P4 candidate C

### Proof

#### Parallel runs
The default lane and lane A2 ran their integration suites at the same time:

| Run | Ports / base | Result | Exit |
|---|---|---|---|
| Default (`integration-default.txt`) | default | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |
| A2 (`integration-a2.txt`) | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2` | 213 PASS, **2 FAIL**, 6 not exercised, 676 INFO | 1 |
| A2 rerun, alone (`integration-a2-rerun.txt`) | same A2 command | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |

The A2 run failed 2 checks when run in parallel with the default lane. The same command passed all checks when run alone. The saved output does not say which checks failed or why.

#### No port clash
- `grep "SETUP ERROR"` over the three integration files returns 0 lines.
- After the parallel runs, nothing is listening on ports 9335 or 9336. The command was `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` (exit 1; see `ports-after.txt`).
- After the A2 rerun, the same check finds nothing listening (`ports-after-rerun.txt`).

#### Timing and load
Load average from `sysctl -n vm.loadavg`, at 1, 5 and 15 minutes:

| File | Time | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

#### Not exercised
The screen was locked during the runs (frontmost app: `com.apple.loginwindow`). Because of that, each run left 6 focus, launch and prerender checks not exercised (`screen-state.txt`).

#### Other checks
- `cd abx && uv run pytest -q`: 769 passed in 75.52s.
- `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js`: exit 0, on node v24.15.0.


## P4 candidate D

### Proof

The default lane and lane A2 ran at the same time and logged no port setup error. The A2 run had 2 failures while the two lanes ran together. Run alone, A2 passed all 215 checks.

#### Integration runs

| Run | Ports | PASS | FAIL | Not exercised | INFO | Exit |
|---|---|---|---|---|---|---|
| Default, in parallel with A2 | default | 215 | 0 | 6 | 676 | 0 |
| A2, in parallel with default | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2` | 213 | 2 | 6 | 676 | 1 |
| A2 rerun, alone | same A2 command | 215 | 0 | 6 | 676 | 0 |

The A2 summary line does not say which two checks failed. See `integration-a2.txt`.

#### Port clash

- `grep "SETUP ERROR"` over the three integration files returns 0 lines.
- After the parallel runs, `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1, so nothing is listening (`ports-after.txt`).
- After the A2 rerun, the same command exits 1 (`ports-after-rerun.txt`).

These `lsof` checks cover the two CDP ports 9335 and 9336. They do not cover the web ports.

#### Overlap

`sysctl -n vm.loadavg` readings (1, 5 and 15 min) bracket the runs:

| File | Time (PST, Fri Dec 18 2026) | Load |
|---|---|---|
| `loadavg-before.txt` | 07:54:12 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | 08:12:12 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | 08:12:28 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | 08:30:25 | 2.58 3.06 3.69 |

#### Not exercised

The screen was locked: `com.apple.loginwindow` was frontmost (`screen-state.txt`). In each run, 6 focus, launch and prerender checks were not exercised.

#### Other checks

- Unit tests: `cd abx && uv run pytest -q` gives 769 passed in 75.52s (`unit.txt`).
- Script syntax: with node v24.15.0, `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 (`node-check.txt`).


## P4 candidate E

### Proof

The default lane and lane A2 ran in parallel with no port setup error, and no listener stayed on port 9335 or 9336 afterwards. The parallel A2 run had 2 failures. Run alone, A2 passed in full. The saved output doesn't say which checks failed.

**Integration runs**

| Run | Ports and base | Result |
|---|---|---|
| Default (`integration-default.txt`) | default, in parallel with A2 | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO; exit 0 |
| A2 (`integration-a2.txt`) | `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`, in parallel | 213 PASS, 2 FAIL, 6 not exercised, 676 INFO; exit 1 |
| A2 rerun (`integration-a2-rerun.txt`) | same A2 command, run alone | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO; exit 0 |

**Port checks**

- `grep "SETUP ERROR"` over the three integration files finds 0 lines.
- `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` exits 1 (nothing listening) after the parallel runs (`ports-after.txt`) and after the rerun (`ports-after-rerun.txt`). This check covers TCP ports 9335 and 9336 only. It doesn't cover web port 8871.

**Load average** (`sysctl -n vm.loadavg`, 1, 5 and 15 minutes)

| File | Time | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

**Not exercised:** the screen was locked (frontmost app `com.apple.loginwindow`, `screen-state.txt`). Each run left 6 focus, launch and prerender checks not exercised.

**Other checks**

- Unit tests: `cd abx && uv run pytest -q` reports 769 passed in 75.52s (`unit.txt`).
- Script syntax: on Node `v24.15.0`, `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exits 0 (`node-check.txt`).


## P4 candidate F

### Proof

The default lane and lane A2 ran their integration suites at the same time with no port clash. No run logged a `SETUP ERROR` line, and nothing was left listening on 9335 or 9336 afterwards. The parallel A2 run had 2 failures. The same A2 command, run alone, passed.

#### Integration runs

A2 used `ABX_IT_CDP_PORT=9336 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2`.

| Run | File | Summary | Exit |
|---|---|---|---|
| Default ports, parallel with A2 | `integration-default.txt` | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |
| A2, parallel with default | `integration-a2.txt` | 213 PASS, 2 FAIL, 6 not exercised, 676 INFO | 1 |
| A2, run alone | `integration-a2-rerun.txt` | 215 PASS, 0 FAIL, 6 not exercised, 676 INFO | 0 |

The summary lines do not name the 2 failed checks in the parallel A2 run.

#### Port checks

- `grep "SETUP ERROR"` over the three integration files: 0 lines.
- `lsof -nP -iTCP:9335 -iTCP:9336 -sTCP:LISTEN` after the parallel runs (`ports-after.txt`): exit 1, nothing listening.
- The same check after the A2 rerun (`ports-after-rerun.txt`): exit 1, nothing listening.

#### Load average

From `sysctl -n vm.loadavg` (1, 5 and 15 min):

| File | When | Load |
|---|---|---|
| `loadavg-before.txt` | Fri Dec 18 07:54:12 PST 2026 | 7.52 7.03 5.30 |
| `loadavg-during.txt` | 20 s into the parallel runs | 7.14 6.98 5.32 |
| `loadavg-after.txt` | Fri Dec 18 08:12:12 PST 2026 | 2.74 3.53 4.33 |
| `loadavg-a2-rerun-before.txt` | Fri Dec 18 08:12:28 PST 2026 | 2.36 3.40 4.27 |
| `loadavg-a2-rerun-after.txt` | Fri Dec 18 08:30:25 PST 2026 | 2.58 3.06 3.69 |

#### Not exercised

The screen was locked (frontmost `com.apple.loginwindow`, `screen-state.txt`). Each run left 6 focus, launch and prerender checks not exercised.

#### Other checks

- Unit tests: `cd abx && uv run pytest -q` gave 769 passed in 75.52s (`unit.txt`).
- Script syntax: on node v24.15.0, `node --check dev-skills/devel-loop-workflow/scripts/burn-down.js` exited 0 (`node-check.txt`).
