# #174 — click wheels a target out from under a fixed or sticky bar

**Goal.** When the click point of an element in the viewport lands under a fixed or sticky header or footer,
`abx click` (and `hover`) wheel the element toward the middle of its scroller, as a person would, re-measure and click
it there. Today the first hit test refuses (`covered by header` / `covered by footer`), and the one retry SKILL.md
allows fails the same way, so results under a sticky bar cannot be clicked at all.

**Out of scope.** Covers in another frame (`covered by iframe`, `covered (by something outside its frame)`) keep
main's refusal at once. No new CDP method, no change to the cover wording, to `describe_cover`, to the post-move
re-check (#7) or to `BLOCKED_JS` (#42). No real website.

**What still refuses, with no press (D9 holds).**
- The hit node spans the frame's viewport (a backdrop): refused at once, no wheel.
- The point is already near the middle of the scroller: a wheel cannot move it clear; refused, no wheel.
- The box stops moving after a wheel (end of the page) or the cover moves with the element: refused with the
  cover's own reason after at most one trip toward the middle, never `off-screen`.

**Done when / proof.**
- `stealth-check/www/sticky.html`: 120 px sticky header, 90 px fixed footer, rows; `?backdrop` adds a full-page
  backdrop.
- `t_abx.py`: a row under the header (after `abx scroll down 300`) and a row under the footer (fresh load) are
  clicked after abx's own wheel, the press outside the bar; a link in the footer band under the backdrop is refused
  (`covered by div`) with no wheel event and no mousedown on the page.
- Unit tests (fake page): a hit node in the top band, one in the bottom band, a backdrop, a cover that moves with the
  element, the end of the page, a mid-screen cover.
- Main vs branch on the same reproduction: `r1-coder/repro-main.txt` (main: all three refused) vs
  `r1-coder/repro-branch.txt`.

**Tier.** Small by scope (one function in `abx/abx/page.py`, reuses the wheel path C7/C11 already use, easy to
revert). It changes when wheel input is sent, which the tier list puts under *high*; the negative cases above are
the design note for the reviewer.
