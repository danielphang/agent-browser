# #104 design note, loop 4 (tier high): stop only on a measured end

**Goal.** `abx scroll down|up <px>` stops early only when abx has measured that the scroll area under the pointer is
at its end. It prints `scrolled: <N>px` plus `(at bottom)` / `(at top)`. On every page class where PR #128's rounds
failed, the new code ends where main ends, and it never claims an end that main would have scrolled past.

**Status.** This note goes to review before any code (SKILL.md burn-down step 1(2); `POSTMORTEM.md`, "Next attempt").
The spike in `r4-designer/spike/` is evidence for the claims below. It is not code for the branch.
Its run is headless Chrome 158 on its own port and profile, with local pages only (`r4-designer/spike/command.txt`).

## 1. The premise every failed fix shared

**Premise.** "The wheel's effect can be seen by reading scroll offsets along what `elementFromPoint` returns in a
page-script world." r1, rf1 and rf2 all assumed it, and each verifier broke it with a closed shadow root.

**Test.** The spike calls `elementFromPoint` in the abx world on every closed-root page. It returns the host
(`scroll-box`, `div#host`, `list-box#host`), so the scroller is never on the walked path
(`r4-designer/spike/summary.txt`). The premise is false. Every failure has the same shape: a scroller abx could not
read was taken as "did not move", and that became a false end.

**Consequence.** "Still" must stop meaning "nothing I can see moved". The new rule needs positive evidence on two
fronts. Every scroller abx can read must be at its end. The content under the pointer must not have moved, which
covers the scrollers abx cannot read.

## 2. Approach

### 2.1 One read per screenful

After each screenful of wheel steps, `Tab._scroll_read(down)` makes four CDP calls. All four are allowlisted and
already used for every click:

1. `Page.getLayoutMetrics` gives the page offset. `DOM.getNodeForLocation` takes page coordinates, and `Tab.cover`
   adds the same offset.
2. `DOM.getNodeForLocation(pointer + offset, includeUserAgentShadowDOM: false, ignorePointerEventsNone: false)` returns
   the node the browser hit-tests, including nodes inside closed roots. In the spike it returned `P` inside the closed
   root on `shadowscroll ?mode=closed`, on `shadowscroll2 ?mode=div` and on both r3 doc-end pages.
3. and 4. `Tab.call(hit, SCROLL_JS, down)` runs `DOM.resolveNode` into the abx isolated world, then
   `Runtime.callFunctionOn`.

If the hit's `frameId` is not this page's, the read is unmeasurable (`None`) and SCROLL_JS is not called. That is the
same frame test `Tab.cover` uses on main.

`SCROLL_JS` runs with `this` = the hit. It returns:

```
null           unmeasurable, or the command's first read (the baseline)
[moved, end]   moved: signed px since the last read; null when only the content's own on-screen move saw it
               end:   this screenful proves the scroll area under the pointer is at its end in the wheel's direction
```

State between reads lives in the abx world: `globalThis.abxScroll = {hit, x, y, tops: [[element, scrollTop], ...]}`.
The page cannot see that world, so it has one owner. Python only adds up the reads. Each abx command creates a new
world, so every command starts from a fresh baseline.

**The path.** Start at the hit's element (a text node's parent). Step to `e.assignedSlot || e.parentNode`, and from a
ShadowRoot to its host, until the document. Then add `document.body` and `document.scrollingElement` if they are
missing. Walking up from inside a closed root works. The spike's path on `?mode=div` is
`p, div#s, div#host, body, html`.

In a page-script world, `assignedSlot` is null for a closed root, while CDP's `DOM.describeNode` does report the slot
(spike, `?mode=closed-slot`: `jsSlot=None`, `cdpSlot=SLOT`). So a closed-root scroller that light rows are slotted
into is not on the path. S2 below covers that case.

**Unmeasurable (`null`).** The read cannot be measured in two cases:

- The hit is an `iframe`, `frame`, `embed`, `object` or `canvas`. Their content moves without any DOM node moving.
- A `position: sticky` element is on the path. It can stay put while a scroller abx cannot see moves it. The spike's
  `closed-slot-sticky.html` with the pointer at x=300 shows this. In batch 1 the offsets moved 0 and the hit did not
  move. Every visible scroller was at its end. The hidden list still went from 0 to 713.

**moved.** This is the sum of (scrollTop now − scrollTop then) over the last read's path elements that are still
connected. Sometimes that sum is under 1 px while the last hit (still connected) moved 1 px or more on screen. Then
something abx cannot read moved the content: a closed-root slot, a transform scroller or an animation. In that case
`moved` is null, and the command prints `?` instead of a wrong number.

**end** holds only when all three of these hold:

- **S0.** `moved` is a number under 1 px.
- **S1.** Every scroll container on the path is at its end in the wheel's direction.
  - `document.scrollingElement` and `document.body` always count as scroll containers, whatever their `overflow-y`.
    So a scroll lock that cuts content off (`body{overflow:hidden}`, or `html,body{height:100%;overflow:hidden}`) is
    never at its end. Spike: `locked-root.html` and `locked-body.html` never reach `end`.
  - Any other element counts when its `overflow-y` is `auto`, `scroll` or `overlay`.
  - "At its end" means `scrollHeight <= clientHeight`, or `scrollTop + clientHeight >= scrollHeight - 1` going down,
    or `scrollTop < 1` going up.
- **S2.** The hit is the same node as at the last read, and its box has not moved on screen (left and top both within
  1 px).

S1 is the positive proof for the scrollers abx can read. S2 covers the ones it cannot. When a scroller on the hit's
scroll chain scrolls, the hit moves on screen, with two exceptions. A sticky hit is excluded above. A fixed hit
scrolls the root, and S1 reads the root.

Sketch, for shape only. The coder owns the code and the tests decide.

```js
function (down) {
  const hit = this.nodeType === 1 ? this : this.parentElement || this.getRootNode().host;
  const last = globalThis.abxScroll, root = document.scrollingElement;
  globalThis.abxScroll = null;
  const path = [];
  for (let e = hit; e && e.nodeType !== 9;) {
    if (e.nodeType === 1) path.push(e);
    const next = e.assignedSlot || e.parentNode;
    e = next && next.nodeType === 11 ? next.host : next;
  }
  for (const e of [document.body, root]) if (e && !path.includes(e)) path.push(e);
  if (/^(iframe|frame|embed|object|canvas)$/.test(hit.localName)
      || path.some(e => getComputedStyle(e).position === 'sticky')) return null;
  const r = hit.getBoundingClientRect();
  globalThis.abxScroll = {hit, x: r.left, y: r.top, tops: path.map(e => [e, e.scrollTop])};
  if (!last) return null;
  const tops = last.tops.filter(([e]) => e.isConnected).reduce((s, [e, t]) => s + e.scrollTop - t, 0);
  const was = last.hit.isConnected && last.hit.getBoundingClientRect();
  const shifted = !was || Math.abs(was.left - last.x) >= 1 || Math.abs(was.top - last.y) >= 1;
  const moved = Math.abs(tops) < 1 && was && shifted ? null : tops;
  const atEnd = e => !(e === root || e === document.body || /auto|scroll|overlay/.test(getComputedStyle(e).overflowY))
    || e.scrollHeight <= e.clientHeight
    || (down ? e.scrollTop + e.clientHeight >= e.scrollHeight - 1 : e.scrollTop < 1);
  return [moved, moved !== null && Math.abs(moved) < 1 && last.hit === hit && !shifted && path.every(atEnd)];
}
```

### 2.2 Stop rule and output

`Tab.scroll(total_px)` keeps the branch's loop:

- Wheel `min(viewport height, px left)` with `human.scroll_steps`. The step shape is unchanged.
- Take one read after each screenful.
- Stop after two reads in a row whose `end` is true. A null read resets that count.
- The distance is the sum of the reads' `moved`. A null read, or a null `moved`, makes the command's distance unknown.
- After the loop, wait 0.3 s and take a final read to add the tail. Its `end` is ignored.

`cli.scrolled_line(moved, at_end, px)` prints:

- `scrolled: <N>px`, plus ` (at bottom)` or ` (at top)` when it stopped on two `end` reads.
- `scrolled: ? (at bottom)` when the distance is unknown but it stopped on two `end` reads.
- Otherwise, with an unknown distance, the line the loop-3 verifier already ruled on:
  `scrolled: ? (could not measure the scroll under the pointer)`.

`(at bottom)` describes the scroll area under the pointer. As on main, the pointer lands at a random 25–75 % of the
viewport. Pointer placement for `scroll` is out of scope (INTENT.md).

### 2.3 Order for the coder: subtract first, then add

1. **Merge.** Run `git merge origin/main`, never a rebase. `git merge-tree` reports conflicts today in page.py,
   t_abx.py, DECISIONS.md and SKILL.md.
   - In page.py, main has `Tab.scroll(self)`: a frame's scroll offset (#9), with one caller, `Tab.cover`. The branch
     has `Tab.scroll(self, total_px)`. With two `def scroll` in one class, Python silently keeps the second.
   - Rename main's method to `Tab.scroll_offset()`: one def and one call. test_scroll.py then keeps calling
     `Tab.scroll(px)` with no changed line.
2. **Delete.** Remove `SCROLLED_JS`, the `shifted`/`end` inference, the `?` it printed for closed roots, and the
   DECISIONS.md, DESIGN-abx.md and SKILL.md text that describes them.
3. **Tests first** (§4). Commit them and save the red run.
4. **Code.**
   - `SCROLL_JS` and `Tab._scroll_read`.
   - The loop counts `end` reads.
   - `scrolled_line` gains the `? (at bottom)` case.
   - Expected size: page.py about the branch's 51 lines, cli.py about +2.
5. **Docs.**
   - SKILL.md: `(at bottom)` means the scroll area under the pointer. `?` means a frame, canvas, embed or sticky
     element under the pointer, or content that moved by itself. Check with `text`.
   - DESIGN-abx.md: the `scroll` line.
   - DECISIONS.md: this design and the test-change rulings.

**Stealth.** There is no new CDP method, so the allowlist and TELLS.md do not change.

- The page still sees only wheel events, with the same step shape (C7).
- Every read runs in the abx isolated world.
- No world calls `elementFromPoint` any more. CDP's hit-test is not a DOM API, so the B3 hooks cannot see it.

**Cost.** Four CDP calls per screenful, against about 0.4 s of wheel steps per screenful. Not measured in real Chrome.

## 3. Negative-case matrix

The new code sends the same wheel events as main until it stops (the step shape is unchanged; the 20000 px are split
into screenfuls). So the new code can only be worse than main in two ways. It can stop while more could still move, or
it can claim an end or a distance that is false. Every row below checks both.

Main's scroll code (`Run.cmd_scroll`, `Tab.wheel`, `human.scroll_steps`) is byte-identical at a29aa5b (the loop-3 main
runs) and at eb74eca (main now): `r4-designer/main-scroll-unchanged.txt`.

Paths are relative to this folder. "Spike" means `r4-designer/spike/summary.txt`, which ran the rule from §2 on the
same page. "Reasoned" marks a cell that has no run behind it.

**Rows 1–12 are the page classes the earlier rounds failed on, or that their fixes slowed down.** On each one, the
spike either stopped at the true end or was still moving at its own 20-screenful cap (row 6). It never claimed an end
early.

| # | Page class (local page) | Earlier branch result | Main | New design (spike) |
|---|---|---|---|---|
| 1 | Document scroller, lazy list (`www/longlist.html`, Done-when) | 6.2 s `3586px (at bottom)`, then 3.4 s `0px (at bottom)`: pass (`r3-verifier/repro/longlist-branch.txt`) | 15.3 / 14.9 s, no line, 80 rows (`r3-verifier/repro/longlist-main.txt`) | Path `p, div#rows, body, html` is measured. Stops 2 screenfuls after the end. Integration check 63 must prove all 80 rows load. |
| 2 | Light-DOM scroller filling the window (`v-lightbox`) | measured: pass | 13.6 s, top=max (`r3-verifier/repro/main.txt`) | Measured. Stops at 11487/11487. |
| 3 | Rows slotted into an open root's scroller (`shadowscroll ?mode=slot`) | r1: false `0px (at bottom)` at 2918 (V1, `r1-verifier/repro/branch.txt`) | top=max in one command (`r1-verifier/repro/main.txt`) | `assignedSlot` puts `div#s` on the path. Stops at 11487/11487. |
| 4 | Scroller inside a closed root (`shadowscroll ?mode=closed`) | r1: false `(at bottom)` at 2918. rf1–r3: `?` and the full amount (`r3-verifier/repro/branch.txt`) | top=max | The CDP hit is inside the root and `div#s` is on the path. Stops at 11287/11287 with a measured number. |
| 5 | Rows slotted into a closed root's scroller; the page cannot scroll (`?mode=closed-slot`) | rf1–r3: `?` and the full amount | top=max | Offsets move 0 per screenful while the hit moves −713 (S2). `moved` is null. Stops at 11487/11487 and prints `? (at bottom)`. |
| 6 | Same, and the document below also scrolls (`shadowscroll2 ?mode=longdoc`) | r2: false `0px (at bottom)` at 2918 (R2-V1, `r2-verifier/repro/branch.txt`) | list at max and doc=3000 (`r3-verifier/repro/main.txt`) | The list is tracked by S2. When it ends, the wheel chains to the document and S1 waits for the document's end. The spike's own 20-screenful cap ended with the list at max and the doc still moving, with no early stop. |
| 7 | Closed root on a plain `<div>`; the page cannot scroll (`?mode=div`) | r2: false `(at bottom)` (R2-V1). rf2/r3: `?` and the full amount | top=max | Path `p, div#s, div#host, body, html`. Stops at 11487/11487 with a measured number. |
| 8 | Long page of light-DOM custom elements (`?mode=ce`) | rf1: `?` for 14.6 s (R2-S1) | 14.8 / 15.3 s | Measured. Stops at 11487/11487. |
| 9 | **R3-V1** (the blocking one). Closed root on a half-height `<div>` at the document end, pointer on the host (`v-r3-docend-div-closed-half`) | false `0px (at bottom)` with the list at 2918, then 5836 (`r3-verifier/repro/gap2-branch.txt`) | 11471/11470 on the command whose pointer lands on the host (`gap2-main.txt`, command 3) | Hit `P` inside the root. Path `p, div#s, div#host, body, html`. Stops at 11843/11843. |
| 10 | Same page, pointer above the host | `2270px (at bottom)`, then `0px (at bottom)`; list untouched (gap2-branch, commands 1–2) | 15.0 / 14.8 s, list top=0: nothing moves (gap2-main, commands 1–2) | Stops after 2 screenfuls in 1.7 s with the document at its bottom and the list untouched. Same end state as main, whose command took 15 s. |
| 11 | Full-height closed root at the document end (`v-r3-docend-ce-closed`, `-div-closed`) | `?`, then `0px (at bottom)` at max: pass (`r3-verifier/repro/gap-branch.txt`) | top=max | Measured. Stops at 11487/11487. |
| 12 | Page shorter than the window (`rf2-coder/repro/cost/pages/v-rf2-short.html`) | rf2: `?` for 15.5 s (`rf2-coder/repro/cost/branch.txt`) | 15.3 s, nothing to scroll (`cost/main.txt`) | The hit is `html`, which is at its end. Stops in 1.7 s with `0px (at bottom)`. |

**Rows 13–23 are structures the old read could also misjudge** (the POSTMORTEM rule: list them before code).

| # | Page class (local page) | Earlier branch result | Main | New design | Never worse than main? |
|---|---|---|---|---|---|
| 13 | Sticky element slotted into a closed root's scroller, pointer on it (`spike/pages/closed-slot-sticky.html`, x=300) | Not tested. Reasoned from rf2's SCROLLED_JS: this page cannot scroll, so rf2 prints `?`; with a document at its bottom around it (R3-V1's shape) rf2 reads it as still. Without the sticky rule, S0–S2 read spike batch 1 as still while the list moved to 713. | Same events, so the list scrolls to its end. Reasoned: the spike ran the full amount and ended at 11487/11487. | Unmeasurable (sticky on the path). Wheels the full amount and prints `?`. | Yes: same as main. |
| 14 | Wheel-hijacking page, transform mode (`spike/pages/transform.html`) | Not tested | Same events, so y reaches max. Reasoned. | Offsets move 0 while the hit moves −713, so `moved` is null. `<body>` keeps the transformed rows' overflow, so S1 never holds. Full amount, y reaches max, `?` (spike). | Yes: same as main. No speedup. |
| 15 | Canvas app that scrolls its own drawing (`spike/pages/canvas.html`) | Not tested | Same events, so y reaches max | Unmeasurable (`canvas`). Full amount, `?`. In the spike the drawing reached y=12000 with no early stop. | Yes: same as main |
| 16 | Nested visible scrollers: inner list, then the document (`spike/pages/nested.html`) | Not tested. The old rule ("nothing moved") had no end proof. | Same events. In headless Chrome, a continuous run chains to the document after the inner list ends (inner 1168/1168, doc 1796). | S1 waits for both. Stops with inner=max and doc=max (spike). | Yes. Headed Chrome is still open: O1. |
| 17 | Frame under the pointer, same-origin or cross-site (iframe covering the window) | `?` and the full amount (SCROLLED_JS returned null over a frame) | Full amount | Unmeasurable. In-process frames give a `frameId` that is not the page's. Out-of-process frames hit the `IFRAME` element. Reasoned from `Tab.cover` on main. | Yes: same as main. Needs a test page. |
| 18 | Scroll-locked page, rows taller than the window: `body{overflow:hidden}` (`spike/pages/locked-root.html`) or `html,body{height:100%;overflow:hidden}` (`locked-body.html`); a wheel listener that cancels behaves the same | Not tested (rf2 grouped it with "cannot scroll", which printed `?`) | 15 s, nothing moves. Reasoned: same events. | The root or `<body>` is not at its end, so `end` is never true. Full amount, nothing moves, `scrolled: 0px` with no end claim. Spike: 20 screenfuls, S1 false on every one. | Yes: same time, a true line. |
| 19 | `position: fixed` band where the pointer lands, over a long document (`spike/pages/fixed.html`) | Not tested | Same events, so the document reaches its end | The hit stays put (S2 holds), but the root's offsets move 713 per screenful, and S1 waits for the root's end. Stops at y = 11487/11487 (spike). | Yes |
| 20 | Virtualized list that recycles the rows under the pointer | Not tested | Same events | S2 fails while rows change. The distance comes from the visible scroller's offsets. Stops at that scroller's end. Reasoned. | Yes. Needs a test page. |
| 21 | Content under the pointer that moves by itself (`www/ticker.html`, `www/carousel.html` on main) | rf2: `?` | Same events | S2 never holds, so there is no early stop. `moved` is null when offsets stay still, so it prints `?`. Reasoned. | Yes: same as main |
| 22 | `scroll up` to the top (longlist) | pass: `(at top)`, scrollY 0, scrollNoWheel 0 (check 65) | No line | Same rule with `scrollTop < 1`. | Yes |
| 23 | **Residual.** A visible scroller slotted into a closed root's scroller, where the inner scroller reaches its end first | Not tested | If headed Chrome latches a wheel run to the inner scroller, main moves nothing more in that command either. If it does not latch, the outer scroller moves. | Without latching, the outer moves the hit, so S2 holds the stop off: sound. With latching, the end position is the same as main's, but abx would print `(at bottom)` while a new gesture could still move the outer scroller. | Same position as main. The claim depends on O1. |

## 4. Tests

### Unit: `abx/tests/test_scroll.py` (fake Chrome)

- **Transport.** FakeChrome answers the new calls:
  - `DOM.getNodeForLocation` with `{backendNodeId: 1, frameId: "T"}`, or another frameId when a case asks for one.
  - `DOM.resolveNode` with an objectId.
  - `Runtime.callFunctionOn` with the next read.

  A plain number `n` stands for `[n, abs(n) < 1]`, which is what the old fake meant. `None` stands for null. A pair is
  passed through. The `Runtime.evaluate` branch goes away. Changed lines: the docstring and that branch. Each round's
  verifier rules on them in DECISIONS.md. Every existing case stays as written.
- **New cases** (added lines):
  - `[0, False]` forever (a locked page) wheels the whole amount and returns `(0, False)`.
  - A frame hit (frameId ≠ "T") returns `(None, False)` after the whole amount, and SCROLL_JS is never called.
  - `[None, False]` then `[0, True]` twice returns `(None, True)`.
  - `scrolled_line(None, True, 20000) == "scrolled: ? (at bottom)"`.
- **R3-S1.** The float flake is fixed by `<= 2 * SCREEN + 1e-6`. That is a changed line, ruled on with the others.

### Integration: `stealth-check/t_abx.py` (lane A, headed)

- Checks 63–66 and 71 stay as they are.
- Checks 67–70 change. They expected `scrolled: ?` for closed roots; they now require the list at max and
  `(at bottom)`:
  - 67 and 70: `<N>px (at bottom)` with N within 2 px of max.
  - 68 and 69: `? (at bottom)`.

  These are ruled changes, as the loop-3 gatekeeper predicted for check 67.
- New checks, added only. Their pages move into `stealth-check/www/` as modes, copied from
  `r3-verifier/repro/pages/` and `r4-designer/spike/pages/`:
  - **R3-V1, deterministic.** A closed root on a plain `<div>`, 80vh tall, at the end of a 3000 px page. The pointer's
    25–75 % band always lands on it once the document is at its bottom. One `scroll down 20000` leaves the list at max
    with `(at bottom)`.
  - **R3-V1 as found** (50vh host). Run five commands. Any command that printed `(at bottom)` left the list either at
    max or unmoved during that command.
  - **Rows 13–20.** One check each. Sticky: `?` and the list at max. Transform: `?` with y = max. Canvas: `?`.
    Nested: `(at bottom)` with both scrollers at max. Same-origin and cross-site frames: `?`. Both locks:
    `scrolled: 0px` with no end claim. Fixed band: `(at bottom)` with the document at max. Short page:
    `0px (at bottom)` in under 5 s. Virtual list: `(at bottom)` with the last row rendered.
  - **Probe-wide C7/C11** still hold.
- **O1 measurement** (test writer, on main, headed). Use a nested.html-style page and one `scroll down 20000` with the
  pointer on the inner list. Does the document move within the same command? Save the result.

### Main-vs-branch regression run

Use the r3 verifier's runner (`r3-verifier/repro/run_repro.py`). Run every page in the matrix on current main and on
the branch, two commands each, and five on the 50vh page. Save both sides. A row where main ends further along, or
where abx claims an end that main scrolls past, is blocking (Severity (a) and (b)).

## 5. Not chosen

- **Walking the flat tree through CDP.** `DOM.describeNode` returns `assignedSlot` for closed roots (spike), so a CDP
  walk could put the hidden scroller on the path and make the sticky case measurable. It costs one describeNode per
  ancestor on every read, about 10–30 calls. S2 already covers the slot case, and the sticky case keeps main's
  behaviour, so the extra calls do not earn their place yet.
- **Pixel diff with `Page.captureScreenshot`.** A uniform area reads as still while it scrolls, which is a false end.
  The r3 pages' 3000 px solid header is such an area.
- **Watching `pageY` only** (the issue's second judge). It sees the document and nothing else, so it would get every
  shadow-DOM row wrong.
- **A pause before the confirming screenful** (to end a latched wheel run). It is needed only if O1 shows latching.

## 6. Open items for the design reviewer

- **O1.** Does headed macOS Chrome latch a continuous CDP wheel run to an inner scroller that has reached its end? The
  headless spike says no. If headed Chrome does latch, row 23's claim needs a decision. The options are a short pause
  before the second `end` read, or accepting it as a documented residual.
- **O2.** A sticky element on the path makes the read unmeasurable: no early stop (main's behaviour), and `?`. The cost
  falls on sticky sidebars under the pointer.
- **O3.** `(at bottom)` describes the scroll area under the random pointer (row 10). That matches the issue's wording
  and main's pointer, and SKILL.md will say so.

## Decisions made without the user (for DECISIONS.md when the code lands)

- Rename main's `Tab.scroll()` (frame scroll offset) to `Tab.scroll_offset()`, so `Tab.scroll(px)` keeps its name and
  its tests.
- Treat a `canvas` hit, or a sticky element on the path, as unmeasurable. The command then wheels the full amount, as
  main does.
- When the distance is unknown but the end is proven, print `scrolled: ? (at bottom)`.
