# #165 — a click on a card or row ref can land on a nested button inside it and report ok

**Goal.** `abx click <ref>` (and `hover`, `type`, which take the same guarded path) never presses a different control
that sits inside the element. Today the hit test accepts any node inside the target, so a click on a product card
(`- link "Red shoe"`) at its random point can press the card's own `Add to cart` button, and abx prints `ok`
(Severity class (b): success reported for a different element). After the fix a point that lands on a nested
control is drawn again; when no drawn point is free, abx refuses with
`not clickable (covered by its own button "Add to cart")` and sends no press.

**Out of scope.** Partial covers by other elements (a sticky header over half a link): main refuses them at the
first drawn point and keeps doing so. Pseudo-element hits (#125), hover overlays (#147). Nested controls inside
closed shadow roots or a control's user-agent shadow tree (a file input's own "Choose File" button) are the
control itself, not a separate one. No new CDP method.

**Done when / proof.**
- `stealth-check/www/card.html`: a card (`role=link`) half filled by its own `Add to cart` button, a second card
  wholly filled by its button, and the probe log.
- `t_abx.py` checks: (1) N clicks on the card ref: every mousedown lands on the card, none on the button, each
  prints ok (a refusal naming the inner control also passes); (2) the filled card is refused with
  `covered by its own button "..."`, no mousedown; (3) the inner button clicked by its own ref is pressed.
- Unit tests (fake CDP, `abx/tests/test_nested_control.py`): a point on an own control is redrawn and the press
  lands at a free point; with no free point the click is refused with the named control and no press; a hover
  that reveals the control at the pointer is redrawn too; a real cover is still refused at once.
- The same reproduction on main (fails: presses on the button) and on the branch (never), saved side by side.

**Tier.** standard (click guard / input behaviour; no new CDP method, no new tell: extra hit tests are
`DOM.getNodeForLocation` + isolated-world calls the page cannot see).
