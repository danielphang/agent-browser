# #412 `type` into a number field presses its text, so the spin arrows never step the value first

**Goal.** An agent filters a shop by price with `abx type <Maximum price> 150`. Today `click_node` presses a random
point in the inner 60% of the field's box. Chrome draws a number field's spin arrows at the end of that box, so the
point can land on the up arrow. The empty field then steps to 1 before any key, `type` appends 150, and abx prints
`ok` over a field that reads 1150. After this change the press lands inside the field's text area, the DIV with id
`editing-view-port` in its user-agent shadow tree, and the field holds exactly what was typed.

**How.** `DOM.describeNode(depth -1, pierce)` on a number field shows the text area (`editing-view-port`) and the
arrows (`spin`) side by side in one container. The arrows sit at the right end, and at the left end in a
right-to-left field. A search field's clear button sits beside the same DIV, and a press on it empties the field
(`r1-coder/describe-fields.txt`, `r1-coder/press-buttons.txt`, Chrome 159). `click_node` already takes its point from
a shadow-tree part for a range (`Tab.thumb`, #346). For any other `<input>` it takes the point from
`editing-view-port` when the field has one. A plain text field has none and keeps its whole box. Every guard and
hit test still judges the input. `DOM.describeNode` is on the allowlist. The pointer path, the events and their
timing are unchanged.

**Out of scope.** What `type` does after the click (`--clear`, the end-of-text chord). Date and time fields, whose
point already comes from their first part. Range inputs. Real websites.

**Done when / proof.**
- Red first (tests commit, main's abx code): a unit test with a fake Chrome built from the Chrome 159 layouts fails,
  because some presses land on a number field's spin arrows or a search field's clear button. t_abx.py's new checks
  on `stealth-check/www/numberfield.html` fail on main: `type` 2 into two empty number fields 2em wide (one in a
  right-to-left paragraph) and 150 into one 64 px wide, as on the shop, leaves another value in some loads, and some
  presses land outside the text area. Saved under `r1-coder/`.
- On the branch, the same checks pass: each `type` exits 0 with `ok`, the next snapshot shows exactly the typed
  value, and each press lies inside the field's `editing-view-port` box, which the harness reads from the shadow tree
  over its own CDP connection (test code only), 3 of 3 fresh loads.
- `check_shop` types the Maximum price without `--clear`, as the issue's comment asks, and passes.
- Main-vs-branch run of the issue's own case: with the click point forced to the right tenth of where abx aims,
  `type <Maximum price> 150` on `shop/index.html` leaves 1150 on main and 150 on the branch.
- The full unit suite passes and `abx/tests/test_allowlist.py` passes unchanged.

**Tier.** Small: one function in `abx/abx/page.py`, easy to undo, no new CDP method.
