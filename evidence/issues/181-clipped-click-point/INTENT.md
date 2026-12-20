# #181 — draw the click point from the part of the element its containers let show

**Goal.** `abx click` (and `hover`, `type`, `upload`, which share `Tab.click_node`) draw their point from the part
of the element that a person can see: its box cut by every ancestor that clips it (any `overflow` other than
`visible`, on either axis), not from the whole unclipped box. A link truncated with an ellipsis by its list item or
table cell, and a button half visible at the end of a horizontal strip, are then clicked on every try. Today the point
lands on the hidden part most of the time and the click is refused with a misleading `covered by body`, then succeeds
on an identical retry.

**What a wheel can fix stays as it is.** abx only wheels vertically. A clip that a vertical wheel can move (the
y-extent of a container that scrolls vertically, and of each frame) keeps today's path: the point is drawn over the
whole height and, outside that container, wheeled into it. Everything else (every clip's x-extent; the y-extent of a
box that clips but does not scroll vertically) cuts the area the point is drawn from. When nothing is left the click
is refused at once, with no pointer input, as `not clickable (scrolled out of its container)`: wheeling the page
cannot bring it in, and a horizontal wheel is a separate issue.

**Containing blocks.** An ancestor clips only boxes whose containing block chain passes through it: a
`position:absolute` box skips static ancestors, a `position:fixed` one escapes them all. Without this a dropdown
positioned outside an `overflow:hidden` wrapper would now be refused where main clicks it.

**Out of scope.** Horizontal wheeling; `clip-path`, `clip`, transforms on the clipping ancestors; the page viewport
(an element partly off screen keeps today's wheel); no new CDP method (the walk runs in the existing isolated-world
`Runtime.callFunctionOn`); no real website.

**Done when / proof.**
- `stealth-check/www/clipped.html` + `t_abx.py` `clipped:` checks: 6 clicks each on a link truncated by its `<li>`
  and one truncated by a fixed-width `<td>` all land on the link; 6 clicks on a button partly visible at the right end
  of an `overflow-x:auto` strip all land on it; a button wholly past that end is refused
  (`scrolled out of its container`) with no wheel and no mousedown; an absolutely positioned button whose containing
  block is outside an `overflow:hidden` box, and a fixed one inside such a box, are clicked; an absolutely positioned
  link half outside its own positioned `overflow:hidden` box lands on its visible half every time.
- Unit tests (fake page): the press lands inside the visible part over many seeds; wholly hidden is refused with no
  input; an element below a vertical scroller's visible part is still wheeled in; a point under a scroller's sticky
  header inside an `overflow:hidden` card is wheeled over the scroller, not the card.
- Existing click-guard checks stay green: the full unit suite and the full `t_abx.py` run.
- Main vs branch on the same reproduction (`r1-coder/repro-main.txt` vs `repro-branch.txt`).

**Tier.** Small-to-standard: one module (`abx/abx/page.py`: the page-side clip walk and `click_node`), no new CDP
method, revertable by one commit. It changes where the pointer presses, so the negative cases above (escaping
boxes, vertical scrollers unchanged, refusal with no input) are the design note for the reviewer.
