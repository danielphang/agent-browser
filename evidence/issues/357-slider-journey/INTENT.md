# #357 Slider journey: set a price or distance slider to an exact value with keys

**Goal.** An agent sets a range filter to exact values: a price slider to 200 and a two-thumb distance slider to
100 and 400. A new local fixture, `stealth-check/www/slider.html`, loads `probe.js` and has:

- Max price: a native `<input type=range min=0 max=1000 step=10>`.
- Distance: an ARIA two-thumb slider, two `role=slider` thumbs with `aria-valuemin`, `aria-valuemax` and
  `aria-valuenow`. ArrowLeft and ArrowRight move a thumb 10, PageUp and PageDown move it 100, Home and End send it to
  the end of its range. The low thumb's range ends at the high thumb's value, and the other way round.
- `#state`, which shows the three values 300 ms after the last change, and a log with one line per value change
  naming the event that caused it.

`stealth-check/t_abx.py` gets a slider section that drives the page with abx. `skills/browser/SKILL.md` gets a
slider recipe.

The fix that makes `click` press a native range's thumb is merged (#346, dd3b3f3b), so the click keeps the value. The
journey uses that, and the evidence records the value the click left.

**Out of scope.** abx code. Dragging a slider with the pointer (`abx drag`, #347). HTML5 drag-and-drop. Real websites.

**Done when / proof.**
- Red first: the new t_abx.py checks, committed alone, fail with no fixture in the tree (`r1-coder/red.txt`).
- ARIA slider: `click` the low thumb's ref, `press Home`, then `press PageUp` or `ArrowRight` until its snapshot value
  reads 100; the same on the high thumb up to 400. `#state` reads min=100 max=400, 3 of 3 fresh loads.
- Native range: `click` it, `press Home`, then `PageUp` and `ArrowRight` until its snapshot value reads 200. `#state`
  and the snapshot value agree, 3 of 3 fresh loads. The evidence records the value the click left.
- In those loads every key reaches the page as its own trusted keydown and keyup with human timing, the probe sees no
  untrusted event, and the page logs each value change as caused by a trusted keydown of the key pressed.
- The full t_abx.py run passes, with the probe-wide checks reading the slider loads. Unit suite green.
- SKILL.md: a slider recipe (click the thumb, set the value with Home, End, PageUp, PageDown and the arrows, read it
  back from the snapshot).

**Tier.** small: one fixture, one t_abx.py section, SKILL.md text; no abx code and no new CDP method. The coder
writes the failing checks first. The screen was locked at start (`r1-coder/screen-state-start.txt`), so the
integration run's focus checks will be not-exercised.
