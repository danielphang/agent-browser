# #327: a plain `abx scroll` wheels from a point where the page itself scrolls

**Goal.** With no kept hover point, `abx scroll` judges where it wheels. Today it moves to a random point in the
viewport's central half and wheels there without looking at what is under that point or what the wheel carries under
it. A large panel that scrolls on its own then takes most of the wheel, and a focused number field mid-page can step,
while abx prints `ok`. After the fix, `scroll` wheels from a point where a hit test finds the page's own content (#287's
`_wheel_point` test, with the points the wheel carries under it) and whose column clears the focused element. With no
such point, or on a page that cannot scroll itself that way, it keeps main's random point.

**Out of scope.** `scroll` right after `hover` (#288, merged). Stopping at the end of the page and reporting the
distance (#104). Scroll chaining out of iframes (#244). The wheel point of `click`, `hover` and `type` (#287). A scroll
box below or above the viewport that a long wheel brings under the pointer (no hit test reaches it). Real sites.

**Done when / proof.**
- Unit (abx/tests/test_move.py, whole commands on a fake page that scrolls and answers hit tests): on a page with a
  70vw x 70vh panel at the top, `scroll down 3000` scrolls the page 3000 px and the panel stays at 0; after `type 12`
  into a number field mid-page, `scroll down 600` keeps 12 and the page scrolls 600; on a page that cannot scroll
  itself (an app shell), the wheel still goes to main's central point. Red on main (`r1-coder/red.txt`).
- Integration (stealth-check/t_abx.py, lane A): new pages `bigpanel.html` (the panel) and `midfield.html` (the field).
  `scroll down 3000` on bigpanel.html gives page=3000 and panel=0; `type 12` then `scroll down 600` on midfield.html
  keeps 12 and scrolls the page; 3 of 3 fresh loads each. Main fails both (`r1-coder/repro-main.txt`).
- The existing scroll checks (`scroll command: wheel steps`, #288's panes.html, longform.html and panefield.html
  checks) still pass.

**Tier.** small: one function in `Tab` (page.py), one line in `Run.cmd_scroll`, reads through CDP methods already on
the allowlist (`DOM.getNodeForLocation`, `Runtime.callFunctionOn`, `Runtime.evaluate`). No new input event type: the
pointer still makes one Bezier move and then wheels.
