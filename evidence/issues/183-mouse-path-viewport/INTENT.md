# #183 — pointer paths stay inside the viewport; a click where the pointer rests sends no move

**Goal.** Every `mouseMoved` abx sends on the way to a target stays inside the page's viewport, so a page never sees
the pointer leave the document (a document/`<html>` mouseleave, a mouseout to no element) between two points that are
both on screen. Today `mouse_path` bows up to 20 % of the distance to a random side with no bounds, so moves between
two top-bar links leave through the top edge about half the time and can pop an exit-intent overlay that then covers
the next click. Second: a move to where the pointer already is sends nothing. Today the 250 ms duration floor fills
it with ~20 `mouseMoved` at one unchanged position, which a mouse at rest never sends.

**Out of scope.** The path's statistics for any move that already fits (duration, 8-16 ms steps, ease-in/out, bow
size, side): unchanged, the rng is drawn in the same order. A start or end outside the viewport (a stale pointer
after a window resize, `click x,y` off screen): best effort only, the bow flattens toward the straight line. Sub-pixel
moves (start != end by < 1 px) keep today's path. No new CDP method: `move_to` reads the viewport with
`Page.getLayoutMetrics`, already on the allowlist and already called per click. No real website.

**Design note (for the reviewer: tier high, it changes what pointer input abx sends).**
- `human.mouse_path(start, end, target_width, rng, viewport=None)`: with `viewport=(w, h)`, both Bezier control
  points are kept inside `[0, w] x [0, h]`. The drawn side is kept when its control points fit; else the bow flips to
  the other side when that fits; else the side with more room is used with both offsets shrunk by the largest factor
  that fits. A cubic Bezier stays in the convex hull of its four points, so a path between two points inside stays
  inside. `start == end` returns `[(x, y, 0.0)]`: the dispatcher sends points `[1:]`, so none.
- `Tab.move_to` reads the viewport on every move (not only for the first pointer) and passes it. One owner of the
  bound; no caller threads it.

**Done when / proof.**
- Unit (tests commit, red at main's code): 2000 seeded paths between points 1-45 px from the viewport's edges stay
  inside it; a top-bar move still curves (median bow >= 2 % of the distance); a zero-length move is one point;
  `Tab.move_to` between two links 12 px from the top sends no `mouseMoved` outside the reported viewport; `click_at`
  where the pointer rests sends only press and release.
- Integration (`stealth-check/t_abx.py`, new gating check on `www/topbar.html`): ten clicks alternating between two
  top-bar links all land, and the page logs zero document mouseleave / mouseout-to-nothing while they run.
- Main vs branch, same repro on the same local page and throwaway Chrome: main logs document leaves on the
  alternating clicks and ~20 moves before a repeated `click x,y` at one point; the branch logs zero of each.

**Tier.** High by the tier list (input/stealth behaviour). Small diff (one module plus one call site).
