# #287: wheel from a point that scrolls the target's container, not wherever the pointer rests

**Goal.** When `click`, `hover` or `type` must wheel a far target into view, the wheel goes from a point where it
moves the container the target is in (the page, or the target's own scroll box): never a different scroll box (a data
grid, a fixed sidebar) and never the focused element (a number field steps its value on a wheel over it). The far act
then succeeds in one command and nothing else on the page changes. Where a wheel moved nothing (a node that eats the
wheel, which the page does not show, such as a map that zooms), abx tries once more from another node before it says
`off-screen`.

**Out of scope.** The `scroll` command's pointer (`cli.cmd_scroll`, #244); scroll chaining out of an iframe (#244);
nested scrollers with a clipping box between them (#259); seeing a page's wheel listeners, which needs a CDP method
off the allowlist (`DOMDebugger.getEventListeners`), so a map that is not focused may still take one wheel burst
before abx moves away; real sites.

**Done when / proof.**
- Four local pages in stealth-check/www: grid.html (a 70vh data grid mid-page), sidenav.html (a fixed scrolling
  sidebar), longform.html (a number field 150vh above a text field), map.html (a map that zooms on a wheel). New
  t_abx.py checks, 3 fresh loads each, lane A integration run: after an act that leaves the pointer over the grid,
  the sidebar, the focused number field or the map, the far `click` / `type` exits 0 in one command; the grid's and
  the sidebar's scrollTop stay 0 and the number field keeps 12. The map check proves the click lands (the zoom is
  recorded, see Out of scope).
- Unit tests (abx/tests/test_wheel_point.py) on a fake page: a wheel that scrolls a side pane under the resting
  pointer, a focused field that steps under it, and a node that eats the wheel; each far click lands.
- The same t_abx checks and unit tests fail on main (red runs at the tests commit), and `repro.sh` on main shows
  `off-screen` with grid=499, nav=499, guests 12 -> 6, zoom 11 -> 5.

**Tier.** small: two functions in one module (`Tab._wheel_toward`, `Tab.click_node`) plus a guard script, no new CDP
method (DOM.getNodeForLocation, DOM.resolveNode and Runtime.callFunctionOn are already on the allowlist), no new
input event type.
