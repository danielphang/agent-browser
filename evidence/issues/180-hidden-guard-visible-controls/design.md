# #180 design note: what a person presses for a ref

**Data shape.** One page-side question per click, asked before any input: which node does a person press for this
ref? `TARGET_JS` answers with a node, or null for "the ref itself". Python clicks that node through the unchanged
guard (`hidden`, `blocked`, the cover check at the click point, off-screen), so every D9 rule applies to what is
pressed. `click_node` returns whether that node was the ref's `<label>`, and `click` prints `clicked its label`.

**Rules (`page.py`).**

1. A checkbox or radio whose own opacity is ~0 counts as visible when something visible in its parent is drawn under
   it (a sibling or a sibling's descendant whose box overlaps the input's by at least 4x4 and that `checkVisibility`
   says is shown). This is `STYLE_JS`, next to the upload rule for file inputs. Over nothing it stays hidden.
2. `TARGET_JS`, a checkbox or radio a person cannot press itself (`STYLE_JS` calls it hidden, or it has a `clip` /
   `clip-path`, or `pointer-events:none`): its first shown `<label>` holding no other control. A label holding a link,
   button or field is never used, because a press on its text could follow the link. No such label means null: the
   input itself is judged, and refused, as on main.
3. `TARGET_JS`, any other element whose own box has no area (width or height 0): its first descendant, element or
   non-blank text, with a box of at least 4x4, as `Tab.on_screen` does for modals. None means null (refused as on
   main). The descendant is then the node pressed and guarded: its own opacity chain runs through the link, and the
   hit must land inside it.

**Alternative rejected.** Keep the ref as the guarded node and only borrow a descendant's box for the click point.
That needs `STYLE_JS`, the box path and the cover check to agree on the borrowed box (three places), and still needs
a separate retarget for labels. Pressing the named node through the whole guard keeps one decision in one place.

**CDP.** No new method. The node comes back as an object (`Runtime.callFunctionOn` with `returnByValue: false`) and
`DOM.describeNode` (already allowlisted, #9; read-only, not page-visible) gives its backend id and tag name.

**Costs (D9).** An opacity:0 checkbox laid over any visible sibling box, even an empty styled span, is now pressed.
A checkbox hidden by `visibility`, size, clipping or opacity (an opacity:0 one over nothing too), with a visible
label holding no other control, is pressed through that label (rf1: r1-verifier V1). A trap built either way is
no longer refused; a trap with a hidden label, or no label, still is.
