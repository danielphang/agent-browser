# Issue #180: the hidden guard refuses controls a person can see

**Goal.** `abx click <ref>` works on controls a person sees and clicks but whose own box the guard judged hidden:
an opacity:0 checkbox or radio laid over the box it draws (MUI / Ant Design), with or without a `<label>`; a checkbox
or radio drawn by its label while the input itself is 1x1, clipped, or lets the pointer through (Tailwind `sr-only`,
Bootstrap `btn-check`), which abx now clicks through that label and says `clicked its label`; and a link whose own box
has no area because its content floats, is positioned, or the link is `display:contents`, which abx clicks on that
content. Every other guard (ancestors' opacity, visibility, size of what is pressed, inert/modal, cover at the click
point, off-screen) still applies to what is pressed.

**Out of scope.** Other hidden-input shapes the issue does not name (off-screen `left:-9999px` inputs, inputs with
`width:0`); clicking a label that holds another control (a link, a button, a field), which stays refused because the
press could land on that control; `type`, `select` and `upload` behaviour beyond what the shared click path gives;
snapshot output.

**Done when / proof.**
- `stealth-check/www/checks.html` (new local page) holds the issue's shapes: two see-through checkboxes over the box
  they draw (one labelled, one named only by `aria-label`), a `sr-only` toggle checkbox, a clipped `btn-check` radio,
  and four links with an empty own box. In `t_abx.py` (lane A) each is clicked by its own ref: the page logs the press
  on it (or on its label, with `clicked its label` printed), a trusted `change` and the box ticked, or the link's
  URL. On main all eight print `not clickable (hidden)` or `(covered by label)` (`r1-coder/repro-main.txt`).
- Still refused, nothing pressed: an opacity:0 checkbox over nothing, and a `sr-only` checkbox whose only label holds
  a link. `t_abx.py`'s `honeypot: opacity-0 link refused`, `honeypot: off-screen input refused` and the other D9
  checks stay green.
- Unit: `abx/tests/test_click_target.py` (fake Chrome): the press lands inside the node the page names, `click`
  prints `clicked its label` only for a label, and the rest of the suite is unchanged.

**Tier.** high: it changes the D9 honeypot rule (TELLS D9, DECISIONS.md next to the upload ruling). Design note:
`design.md` in this folder.
