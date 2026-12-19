# #346 `click` on a native range input presses its thumb, so the value stays

**Goal.** An agent clicks a price slider (`<input type=range>`) to focus it before it sets the value with keys
(#357). Today `click_node` presses a random point in the inner 60% of the input's box. That point lies on the track,
and Chrome moves the thumb to it, so the click sets a value nobody asked for. After this change the press lands
inside the thumb's own box. The range takes focus and its value stays the same.

**How.** Chrome draws the thumb in the input's user-agent shadow tree. `DOM.describeNode(depth -1, pierce)` shows it
as `DIV id="thumb"` inside the `-webkit-slider-runnable-track` DIV, and `DOM.getContentQuads` gives it a box
(`r1-coder/describe-range.txt`, Chrome 158). `click_node` keeps the input as the target of every guard and cover
check, as on main. For a range it takes only the press point from the thumb's box, with the usual random point
inside it. That is the same lookup `first_part` already runs for a date field's parts. `DOM.describeNode` is on the
allowlist. The pointer path, the events and their timing are unchanged. Only the point inside the element moves.

**Out of scope.** Setting a value by dragging (`abx drag`, #347) or by keys (#357). HTML5 drag-and-drop. Custom
sliders that are not a native range input (a `role=slider` div). `click` on date fields. Real websites.

**Done when / proof.**
- Red first (tests commit, main's abx code): t_abx.py's new checks fail on main. `abx click <slider ref>` changes the
  value in most of 5 fresh loads per range on `stealth-check/www/rangethumb.html` (five ranges on a 0-1000 scale:
  0, 500, 1000, a vertical one at 250, a 44 px custom thumb at 750). Saved under `r1-coder/`.
- On the branch, the same checks pass. Each click exits 0 and leaves every range's value unchanged with no input or
  change event, 5 of 5 fresh loads per range. The snapshot right after marks the range `(focused)`. The probe logs one
  trusted mousedown per click, whose point lies inside the thumb's box. The harness reads that box from the shadow
  tree over its own CDP connection, test code only.
- A unit test with a fake Chrome pins the thumb-point choice: the press lands inside the thumb's box, including a
  thumb at either end of the track, on a vertical range, and on a custom thumb larger than the input's box.
- `abx/tests/test_allowlist.py` passes unchanged. The full unit suite passes.
- DESIGN-abx.md and skills/browser/SKILL.md say a click on a range presses its thumb.

**Tier.** small: one module (`page.py`), no new CDP method, easy to undo. The coder writes the failing tests first.
Screen locked at start (`r1-coder/screen-state.txt`), so the focus checks of the integration run are not-exercised.
