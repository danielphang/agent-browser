# #182 — click wheels a date strip sideways to reach an item scrolled out of it

**Goal.** An item in a container that scrolls sideways (a date strip, a row of time slots, a card carousel, a wide
table) that is scrolled out of the container is clicked: `abx click` (and `hover`, `type`, `upload`, which share the
path) puts the pointer over the strip and wheels it sideways (deltaX steps, as a trackpad swipe or Shift+wheel), then
re-measures and clicks the item as it does today. On main such an item is refused with `covered by body` (past the
strip's edge, inside the viewport) or `off-screen` (past the viewport's edge), and SKILL.md tells agents a repeated
`off-screen` is a bot trap, so items every snapshot lists cannot be clicked.

**Out of scope.** The page itself is never wheeled sideways: an element pushed off-screen with no scroller around it
keeps main's `off-screen` refusal (D9). No new CDP method (`Input.dispatchMouseEvent` mouseWheel already carries
deltaX). No change to the vertical scroll container walk (`SCROLLER_JS`), to the #174 covered-point path, to `abx
scroll` (still down|up), or to the clipped click point of #181 (open draft PR #258). No real website.

**Design note (for the reviewer: tier high, it changes what wheel input abx sends).**
- A new isolated-world script finds the element's nearest ancestor that scrolls sideways (overflow-x auto|scroll and
  scrollWidth > clientWidth) and that the element scrolls with: only ancestors on its containing-block chain count
  (an absolute box skips static ancestors, a fixed box escapes them all), so a menu that escapes a strip is clicked as
  on main, not swiped at. Frames: the strips around each `<iframe>` up the chain count too, like `clips`.
- `click_node` refuses to press while the point is outside a strip on the x axis. It settles the y axis first (the
  viewport and every vertical clip, as today); only then, when a strip cuts the point off on x, it moves the pointer
  onto the strip on the point's row (unless already over the strip) and wheels it with deltaX toward the middle of the
  strip's on-screen part, at most 0.7 of that width per gesture, re-measures and repeats (the existing 30-pass cap and
  "box did not move" stop give `off-screen`).
- A strip with no on-screen width at the point's row is refused `off-screen` with no pointer move.

**Done when / proof.**
- `stealth-check/www/strip.html`: a 700 px overflow-x:auto strip of 30 date buttons (`Dec 8` past the strip's right
  edge inside the viewport, `Dec 25` past the viewport's right edge), a button pushed off-screen with no scroller, and
  a position:fixed menu item inside the strip shown beside it.
- `t_abx.py`: `Dec 8`, `Dec 25` and then `Dec 3` (now past the strip's left edge) are clicked, the page shows `picked
  N`, the page saw only sideways wheel input for them (dy unchanged), and the mousedown landed on the button; the
  off-screen button is refused (`off-screen`, no mousedown, no sideways wheel); the fixed menu item is clicked with no
  sideways wheel; the probe-wide `no scroll without wheel (C7/C11)` check stays green.
- Unit tests (fake page): past the strip's edge, past the viewport's edge, left of the strip, a strip below the fold
  (down first, then sideways), a strip inside a pane that also cuts the point off on x, no scroller (refused), a strip
  that cannot bring the item in (refused), a strip off screen sideways (refused, pointer stays on the page).
- Main vs branch on the same reproduction (`r1-coder/repro-main.txt` vs `r1-coder/repro-branch.txt`).

**Tier.** High by the tier list (input behaviour: a new wheel axis); small by size (one module, `abx/abx/page.py`,
easy to revert). The design note above is the pre-code note the high tier asks for.
