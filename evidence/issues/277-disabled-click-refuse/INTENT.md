# #277 `abx click` refuses a natively disabled control

**Goal.** A click on a control the page has disabled (`<button disabled>`, `<input type=checkbox disabled>`, a control
inside `<fieldset disabled>`) reaches no page script: Chrome sends it no mousedown and no click. Today abx still moves
the pointer, presses and prints `ok`, so an agent reads a Continue or Book button that waits for a complete form as
a click that happened. After this change `abx click` on such a ref exits 1 with `error: not clickable (disabled)`
before any pointer input, the way `type` already refuses a disabled field (#164).

**Out of scope.** `aria-disabled` (the page decides what a click does; an aria-disabled link still navigates).
`hover` (it still moves onto a disabled control, so its tooltip can be read). `click <x>,<y>` (a point, no element
to check). A `StaticText` ref inside a disabled control. Any new CDP method: the check runs through
`Runtime.callFunctionOn`, already on the allowlist.

**Done when / proof.**
- `abx/tests/test_click_guard.py`: an element that matches `:disabled` is refused with `disabled` and no
  `Input.dispatchMouseEvent`; `hover_node` on it still sends `mouseMoved` and no `mousePressed`.
- `stealth-check/t_abx.py` checks 179-181 on the new `stealth-check/www/disabled.html`: `click` on the disabled
  button, the disabled checkbox and a button in a disabled fieldset each exits 1 with `not clickable (disabled)` while
  the probe logs no mousemove and no mousedown; `hover` on the disabled button prints `ok` and the probe sees moves;
  a click on the aria-disabled link lands on page2.html.
- The same page on main: each disabled click prints `ok` with moves logged and no mousedown (`r1-coder/repro-main.txt`).

**Tier.** small: one guard clause in `Tab.click_node`, no new CDP method, easy to undo.
