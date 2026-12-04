# Issue #7 — `abx hover <ref>` for menus that open on mouseover

**Goal:** a new act command `abx hover eN` moves the pointer along the same human path the click uses (same
guards: hidden / covered / off-screen refused; wheel-scroll into view, never script-scroll) to a point inside the
element and leaves it there — no mousedown/mouseup. The pointer position is remembered, so the next `snapshot`
shows the opened menu and a `click` on a menu item travels from the hover point.

**Out of scope:** hovering a bare point (`hover 300,200`); hover delays/"intent" timing models; keyboard-opened
menus; any new CDP method (none needed: hover reuses `Input.dispatchMouseEvent mouseMoved`); real websites.

**Done when / proof:**
- Unit (abx/tests/test_hover.py, red first): `hover e5` parses, `hover 300,200` is a usage error; `Tab.hover_node`
  dispatches only `mouseMoved` events (>=10, ending inside the element's box), never `mousePressed`/`mouseReleased`;
  a hidden element is refused like click; `cmd_hover` refuses a stale ref.
- Integration (stealth-check/t_abx.py, throwaway Chrome :9335, local `stealth-check/www/hover.html`): before
  `hover`, `snapshot` does not list the menu items (display:none); after `abx hover <Products>`, `snapshot` lists
  them; `abx click <menu item>` lands on that item (probe log: click on the item, >=10 moves, buttons==1) — for both
  a CSS `:hover` menu and a JS `mouseenter` menu. Hover itself produces no mousedown in the probe log.
- Full unit suite and integration run green; tests unchanged since the tests commit except the new ones.

**Tier:** small/standard — one module pair (page.py, cli.py), no new CDP method, reuses the click path.
