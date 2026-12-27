# #104 design note, loop 6 (tier high): stop only on a measured end

**Goal.** `abx scroll down|up <px>` stops early only when abx has measured that the scroll area under the pointer is
at its end. It then prints `scrolled: <N>px` plus `(at bottom)` or `(at top)`. On every page class where PR #128's
rounds or the loop-4 note failed, the new code ends where main ends, and it never claims an end that main scrolls past.

**Status.** This note replaces the loop-4 note (commit 5f8e863), which its review did not accept
(`design-review.md`: one blocking and three should-fix findings). It goes to a fresh design review before any code
(SKILL.md burn-down step 1(2)). The spike in `r6-designer/spike/` grounds the claims below. It is evidence, and none
of it is code for the branch. It ran this note's rule in a throwaway headless Chrome 159 (port 9341, its own profile,
local pages only) on main's abx (commit 53f51f9), next to main's own behaviour on each page
(`r6-designer/spike/command.txt`). `slim.py` keeps the spike's files out of git: they are in the raw evidence folder,
`/Users/dphang/dev/agent-browser-evidence/issues/104-scroll-end-check/r6-designer/spike/`, listed in `MANIFEST.tsv`.
This note quotes the lines it relies on.

## 1. What changed since loop 4

Main is 113 commits past the branch's base (a29aa5b). Three of them change the code this design touches
(`r6-designer/main-scroll.txt`):

- `cmd_scroll` wheels where `hover` left the pointer when a wheel there scrolls a pane (#288). Otherwise it moves the
  pointer to a random point in the viewport's central half, as before.
- `Tab.wheel(total_px, sideways, moved)` asks an optional `moved()` after each step and sends no more steps once it
  returns false (#287).
- `Tab.hit_at(x, y)` returns the backend id and frame id of the node `DOM.getNodeForLocation` hit-tests. It calls
  main's `Tab.scroll()`, the frame's scroll offset, which the branch's `Tab.scroll(total_px)` would replace.

The loop-4 rule still inferred one thing: "the node under the pointer did not move, so no scroller hidden in a closed
shadow root moved" (finding R4-D1). A sticky wrapper inside the closed root broke it. This note removes that
inference. Every part of the end proof is now a measurement.

## 2. Approach

### 2.1 The end proof

After each screenful of wheel steps, abx reads the page. A read is an **end read** when all three parts hold:

1. **The wheel reached this document, and the page let it scroll.** abx adds a passive `wheel` listener to the page's
   window in its isolated world. The listener counts the screenful's wheel events and checks each one's
   `defaultPrevented` once its dispatch has ended. At least one event must have arrived, and the page must have
   cancelled none. An event that never arrives went into a frame or a plugin. A cancelled event went to page script,
   which can move anything: a hijacked page, a map, a canvas app.
2. **Nothing moved.** The scroll offsets of every element abx has read in this command changed by less than 1 px, and
   the node under the pointer is the node of the last read, in the same place (within 1 px).
3. **Every scroll box on the path is at its end, and at least one of them reached it.** The path is the hit and its
   ancestors in the flat tree, the tree Chrome lays out and scrolls. To build it, abx asks `DOM.describeNode` for each
   node's slot, which Chrome names even inside a closed shadow root that no page script can see into.
   - A scroll box is the root scroller (`document.scrollingElement`), `<body>` when its `overflow-y` is not
     `visible`, and any other element whose `overflow-y` is `auto`, `scroll` or `overlay`.
   - A box is at its end when it has no room (`scrollHeight - clientHeight <= 1`), or going down when
     `scrollTop + clientHeight >= scrollHeight - 1`, or going up when `scrollTop < 1`.
   - At least one box on the path must have room and be at its end.

abx stops after two end reads in a row. That is the issue's "two batches with no movement", with the end measured.

Part 1 is the measured fallback that the POSTMORTEM rule asks for when page script moves content on a wheel. Part 3
asks for a box that reached its end because a page where nothing can scroll natively has no end to prove: a passive
wheel listener can still move its content with a transform (row 29).

| Part | Keeps abx from a false end on | Rows |
|---|---|---|
| 1, the wheel arrived | a frame or a plugin under the pointer | 22a, 22b |
| 1, no event cancelled | page script that moves content on a cancelled wheel while the node under the pointer stays put | 19, 20, 28, 30, 31b, 32 |
| 3, the path from CDP | scrollers inside closed shadow roots, and sticky elements over them | 4-7, 9, 11, 13, 15, 16 |
| 3, a box reached its end | a page with nothing native to scroll | 12, 26, 28, 29 |
| 3, the root and `<body>` rules | scroll locks that cut content off, and an inner box that does not chain | 14, 23a, 23b, 35 |

No read in the spike failed on part 2's node check alone: the walk and the listener now catch what it caught in
loop 4. It stays, for one `getBoundingClientRect` per read. It vetoes content that a passive listener moves under the
pointer on a page whose scroll boxes are at their end (reasoned, no spike row), and the distance rule in section 2.4
uses it.

### 2.2 Two kinds of read

- **Every read**, after each screenful: `Tab.hit_at` at the pointer (2 CDP calls), then `SCROLL_JS` on the hit
  (`Tab.call`, 3 calls). `SCROLL_JS` checks parts 1 and 2. It also walks the hit's ancestors as page script sees them
  (`assignedSlot`, `parentNode`, shadow root to host) and adds each new one to the set of elements whose offsets it
  reads. A visible scroller that comes under the pointer mid-command then counts toward the distance.
- **A walk**, on the command's first read and on each read where parts 1 and 2 hold: `Tab._flat_path(hit)` steps up
  with `DOM.describeNode` (the slot) and `PARENT_JS` (the parent), two calls per node. Then `END_JS` checks part 3 on
  the whole path and adds the path to the set. Because the first read walks, a scroller hidden in a closed root is in
  the set from the start, and its distance is measured too (rows 5 and 13a print a number).

The walk runs only when nothing moved. During a scroll the page's main thread renders and runs scroll handlers, and
each of the walk's calls waits for it. When nothing moved, the page is idle. (Reasoned: the spike measured the walk on
idle pages only. Section 2.8 has the numbers.)

### 2.3 State, one owner each

- `globalThis.abxScroll`, in the abx isolated world: the set of elements read (each element with its last
  `scrollTop`), the last hit and its box, and the wheel counts. The command's first read replaces it. Page script
  cannot see this world.
- `globalThis.abxWheelWatch`: the listener, added once per document. It reads `globalThis.abxScroll` at each event, so
  it holds no state of its own, and it keeps at most one event object.
- `Tab.scroll`, in Python: the count of end reads in a row, and the distance sum.

### 2.4 Distance

`<N>` is the sum of the offset changes of the elements read, over the command's reads. It is unknown, and printed as
`?`, when:

- a screenful's wheel reached no element of this document, or the hit is in another frame (the next read then starts a
  new baseline, review nit N2);
- the page cancelled a wheel event of the screenful, so page script decided what moved (rows 19, 20, 28, 30, 31b, 32);
- nothing read moved, but the node under the pointer moved or was replaced (R4-D3);
- a walk finds a scroll box with room that was not in the set, because its earlier movement was never read.

`<N>` counts scroll boxes only. Page script that moves content with a transform, cancels nothing, and moves nothing
under the pointer adds nothing to it: row 29 prints `scrolled: 0px`, with no end claim, while its rows moved.

The tail read, 0.3 s after the last step, adds the movement of the last steps' smooth scroll. Its end and its wheel
count are ignored, since no wheel event has to arrive after the last step.

### 2.5 Stop rule and output

`Tab.scroll(total_px)` sends main's wheel steps:

- One `human.scroll_steps(total_px)` run, the steps `Tab.wheel` would send for the whole amount, split into chunks of
  at most a screenful (the viewport's height). No step is split.
- A read after each chunk. Two end reads in a row stop it. Any other read resets the count.
- After the last chunk, wait 0.3 s and take the tail read.

The branch's loop called `Tab.wheel(min(screen, px left))` per screenful instead. Each call ends on a short remainder
step, so a 20000 px command sends about 28 more steps than main, each after a 30-90 ms gap. In the spike's first,
partial run with that loop, the short page took 16.4 s against main's 14.8 s
(`r6-designer/spike/spike-output-splitloop.txt`, row 12). Chunking main's own steps keeps main's step sequence (TELLS
C7: 80-120 px steps) and main's time on every page where abx proves no end. It changes one unit assertion (section 4).

`cli.scrolled_line(moved, at_end, px)` prints one of:

- `scrolled: <N>px (at bottom)`, or `(at top)`, after two end reads;
- `scrolled: ? (at bottom)`, or `(at top)`, when the end is proven and the distance is not;
- `scrolled: <N>px` after the whole amount with no end proven: a scroll lock, `overscroll-behavior: contain`, or a page
  with nothing to scroll;
- `scrolled: ? (could not measure the scroll under the pointer)` otherwise (the loop-3 verifier ruled on this line).

`(at bottom)` describes the scroll area under the pointer: the hovered pane after `hover` (#288), else the random point
in the viewport's central half. A scroll of one screenful or less, such as the default 600 px, has one read, so it
never prints an end (review nit N3). SKILL.md says both.

### 2.6 Code shape

The coder owns the code, and the tests decide. This sketch is the spike's code without its logging
(`r6-designer/spike/spike.py`, class `Proto`).

```js
// SCROLL_JS, run on the hit: [moved, quiet (parts 1 and 2), reached], or null on the command's first read
function (first) {
  const hit = this.nodeType === 1 ? this : this.parentElement || this.getRootNode().host;
  if (first) globalThis.abxScroll = {tops: new Map(), n: 0, cancelled: 0, last: null};
  const s = globalThis.abxScroll;
  globalThis.abxWheelWatch ??= (addEventListener('wheel', e => {
    const w = globalThis.abxScroll;
    if (!w) return;
    if (w.last && w.last.defaultPrevented) w.cancelled++;  // the event before this one has ended its dispatch
    w.last = e; w.n++;
  }, {capture: true, passive: true}), 1);
  if (s.last && s.last.defaultPrevented) s.cancelled++;
  const reached = s.n > 0, cancelled = s.cancelled > 0;
  s.n = s.cancelled = 0; s.last = null;
  let moved = 0;
  for (const [e, t] of s.tops) if (e.isConnected) { moved += e.scrollTop - t; s.tops.set(e, e.scrollTop); }
  for (let e = hit; e && e.nodeType !== 9;) {
    if (e.nodeType === 1 && !s.tops.has(e)) s.tops.set(e, e.scrollTop);
    const next = e.assignedSlot || e.parentNode;
    e = next && next.nodeType === 11 ? next.host : next;
  }
  for (const e of [document.body, document.scrollingElement]) if (e && !s.tops.has(e)) s.tops.set(e, e.scrollTop);
  const r = hit.getBoundingClientRect(), was = s.hit && s.hit.isConnected && s.hit.getBoundingClientRect();
  const shifted = !was || Math.abs(was.left - s.x) >= 1 || Math.abs(was.top - s.y) >= 1, same = s.hit === hit;
  s.hit = hit; s.x = r.left; s.y = r.top;
  if (first) return null;
  moved = cancelled || (Math.abs(moved) < 1 && shifted) ? null : moved;
  return [moved, reached && !cancelled && moved !== null && Math.abs(moved) < 1 && same && !shifted, reached];
}

// END_JS, run in the abx world with the wheel's direction and the flat-tree path: [part 3 holds, a box was hidden]
function (down, ...nodes) {
  const s = globalThis.abxScroll, root = document.scrollingElement, body = document.body;
  const els = [...new Set([...nodes.filter(n => n.nodeType === 1), body, root])].filter(Boolean);
  const oy = e => getComputedStyle(e).overflowY;
  const box = e => e === root || (e === body ? oy(e) !== 'visible' : /auto|scroll|overlay/.test(oy(e)));
  const room = e => e.scrollHeight - e.clientHeight > 1;
  const atEnd = e => down ? e.scrollTop + e.clientHeight >= e.scrollHeight - 1 : e.scrollTop < 1;
  const boxes = els.filter(box), hidden = boxes.some(e => room(e) && !s.tops.has(e));
  for (const e of els) if (!s.tops.has(e)) s.tops.set(e, e.scrollTop);
  return [boxes.every(e => !room(e) || atEnd(e)) && boxes.some(e => room(e) && atEnd(e)), hidden];
}

// PARENT_JS, run on a path node: its parent element, or a shadow root's host, or null at the document
function () { const p = this.parentNode; return p && p.nodeType === 11 ? p.host : p && p.nodeType === 1 ? p : null; }
```

```python
async def scroll(self, total_px):
    down, screen = total_px > 0, (await self.viewport())[1]
    moved, ends, first = 0.0, 0, False
    await self._scroll_read(down, first=True)
    for chunk in human.screenfuls(human.scroll_steps(total_px, self.rng), screen):  # chunks of <= screen px
        if ends >= 2:
            break
        await self.wheel_steps(chunk)  # Tab.wheel's loop body, on these steps
        r = await self._scroll_read(down, first)
        if r and not r[2]:  # no wheel event of this chunk reached this document: a frame or a plugin took it
            r = None
        first = r is None
        moved = None if r is None or moved is None or r[0] is None else moved + r[0]
        ends = ends + 1 if r and r[1] else 0
    await asyncio.sleep(0.3)
    r = await self._scroll_read(down, first)  # the tail: only its distance counts
    return (None if r is None or moved is None or r[0] is None else moved + r[0]), ends >= 2

async def _scroll_read(self, down, first=False):
    try:
        node, frame = await self.hit_at(*self.mouse)
        if frame != self.frame_id:
            return None
        read = await self.call(node, SCROLL_JS, {"value": first})
        if first or read[1]:
            path = [{"objectId": o} for o in await self._flat_path(node)]
            end, hidden = _value(await self._world("Runtime.callFunctionOn", {
                "functionDeclaration": END_JS, "arguments": [{"value": down}, *path], "returnByValue": True},
                "executionContextId"))
            read = read and [None if hidden else read[0], end, True]
        return read
    except CDPError:  # the page navigated, or the node went away
        return None

async def _flat_path(self, node):
    path = [await self._object(node)]
    while True:
        slot = (await self.send("DOM.describeNode", {"objectId": path[-1], "depth": 0}))["node"].get("assignedSlot")
        if slot:
            path.append(await self._object(slot["backendNodeId"]))
            continue
        r = (await self.send("Runtime.callFunctionOn", {"objectId": path[-1],
                                                        "functionDeclaration": PARENT_JS}))["result"]
        if "objectId" not in r:
            return path
        path.append(r["objectId"])
```

`human.screenfuls` and `Tab.wheel_steps` are names for the sketch: the coder may instead give `Tab.wheel` a list of
steps. `Tab.wheel(total_px)` keeps its behaviour for `click` and its other callers.

The sketch relies on these facts, each from `r6-designer/spike/spike-output.txt`:

- `DOM.describeNode` with an `objectId` and `depth: 0` answers with `assignedSlot` for a node slotted into a closed
  root: `# describeNode depth=0: nodeName=P assignedSlot={'nodeType': 1, 'nodeName': 'SLOT', 'backendNodeId': 404}
  children=0`.
- The walk then reaches the hidden scroller. Row 13a's walk gives `path=['p', 'slot', 'div', 'div#s', 'scroll-box',
  'body', 'html']`, where page script's own walk goes from `p` straight to `scroll-box`. Row 16c's crosses two closed
  roots: `path=['div', 'div', 'b-box', 'slot', 'div#s', 'a-box', 'body', 'html']`.
- The isolated-world listener sees CDP's wheel events and the page's cancellation. Row 30, with the document at its
  bottom and the pointer on a band that never moves: `{"moved": 0, "quiet": false, "reached": true, "cancelled":
  true, "same": true, "shifted": false, ...}`. The same row's first walk reads `end=True`, so without part 1 these
  reads would be end reads and abx would stop after two screenfuls.
- Over a cross-site frame no wheel event reaches the page's document. Row 22b: `{"moved": 0, "quiet": false,
  "reached": false, ... "hit": "iframe"}`.

### 2.7 Order for the coder: subtract first, then add

1. **Merge** `origin/main`, never a rebase. `git merge-tree` reports conflicts in seven files: `DECISIONS.md`,
   `DESIGN-abx.md`, `TELLS.md`, `abx/abx/cli.py`, `abx/abx/page.py`, `skills/browser/SKILL.md` and
   `stealth-check/t_abx.py` (`r6-designer/merge-tree.txt`).
   - `page.py`: rename main's `Tab.scroll()` (the frame offset) to `Tab.scroll_offset()`. It has one definition and one
     caller, `Tab.hit_at`: `git grep '\.scroll()'` finds no other (`r6-designer/main-scroll.txt`). The branch's
     `Tab.scroll(total_px)` keeps its name, so `test_scroll.py` keeps calling it unchanged.
   - `cli.py`: keep main's pointer placement in `cmd_scroll` (#288). Replace its last two lines (`wheel`, then
     `sleep(0.3)`) with the branch's `self.lines.append(scrolled_line(*await self.tab.scroll(px), px))`.
   - `t_abx.py`: append the branch's nine #104 check names after main's 313, and renumber the branch's
     `ALL_CHECKS[63]` to `[71]` to match. Those are changed test lines in a conflict resolution, so that round's
     verifier rules on them.
2. **Delete** `SCROLLED_JS`, `Tab._scrolled`, the per-screenful `Tab.wheel(batch)` loop, the `shifted`/`end`
   inference, the `?` it printed for closed roots, and the DECISIONS.md, DESIGN-abx.md and SKILL.md text that describes
   them.
3. **Tests first** (section 4). Commit them and save the red run.
4. **Code**: `SCROLL_JS`, `END_JS`, `PARENT_JS`, `Tab._scroll_read`, `Tab._flat_path`, the chunked loop with its
   reached check, and `scrolled_line`'s `? (at bottom)`. Expected size: about 100 lines added to `page.py` (the branch
   added 51) and about 10 to `cli.py`.
5. **Docs.**
   - SKILL.md: `(at bottom)` means the scroll area under the pointer. `scrolled: <N>px` with no end means abx wheeled
     the whole amount and proved no end: a scroll lock, `overscroll-behavior: contain`, or a page with nothing to
     scroll (nit N5). `?` means a frame or a plugin under the pointer, page script that took the wheel (a map, a
     canvas app, a hijacked page), or content that moved by itself. A scroll of one screenful or less never reports
     an end (nit N3). For a lazy list, repeat until `scrolled: 0px (at bottom)`.
   - DESIGN-abx.md: the `scroll` line.
   - TELLS.md: the isolated-world `wheel` listener and `DOM.describeNode` on the scroll path (section 2.9).
   - DECISIONS.md: this design, the "Decisions made without the user" below, and the test-change rulings.

### 2.8 Cost

Measured in the spike, on headless Chrome with local pages (`r6-designer/spike/spike-output.txt`, the `cheap=` and
`walk=` fields):

- Every read (5 CDP calls): median 4 ms, 95th percentile 6 ms, at most 17 ms, over 1057 reads.
- A walk: 3 ms for a 1-node path, 4-6 ms for the 3-6 node paths most rows have, 9 ms for 10 nodes, and 23-28 ms for
  the 44-node path of row 36 (about 0.6 ms per node).
- A 20000 px command reads after each of about 28 chunks, and walks on its first read and on each read where nothing
  moved: two or three walks at a real end, and one per chunk on a page where nothing moves at all (rows 12, 23, 29).
- Time on the rows where abx proves no end and sends the whole amount (12, 19, 20, 22, 23, 28-30, 35): from 1.1 s
  less to 0.5 s more than main. Main's own time varies about that much between runs of one page: row 12 took 14.8 s
  in the first, partial run and 15.8 s in this one.
- The branch's per-screenful loop would add its 28 extra steps on top (section 2.5).

The walk's cost on a busy page, mid-scroll, is not measured; the walk does not run there (section 2.2).

### 2.9 Stealth

There is no new CDP method, so `test_allowlist.py` does not change. Every call is already allowlisted:
`Page.getLayoutMetrics`, `DOM.getNodeForLocation`, `Page.createIsolatedWorld`, `DOM.resolveNode`,
`Runtime.callFunctionOn` and `DOM.describeNode`.

- The page sees only wheel events, and they are main's steps in main's order (C7). The reads add pauses between
  chunks (section 2.8).
- Every read runs in the abx isolated world. No world calls `elementFromPoint`.
- `DOM.describeNode` now also runs on each node of the scroll path when nothing moved. It is read-only and enables no
  domain (TELLS B13).
- New: a passive capture `wheel` listener on the page's window, in the abx isolated world. Page script cannot reach
  it, as with the `pointercancel` listener that `drag` adds (TELLS C21). A passive listener cannot delay or cancel a
  scroll. Residual, reasoned and not measured: on a page with no wheel listener of its own, Chrome now sends the wheel
  events to the renderer's main thread, without blocking the scroll. Page script has no listener there to see them.
  The integration run's probe-wide checks must still pass.

## 3. Negative-case matrix

Up to its stop, the new code sends main's wheel steps in main's order (section 2.5). So it can be worse than main in
two ways only: it stops while something could still move, or it prints an end or a distance that is false. Each row
checks both. "Same" in the last column means the same end position as main and no false claim.

Main and design columns come from one spike run that did both on each page (`r6-designer/spike/spike-output.txt`, its
`## <row>` sections; `r6-designer/spike/command.txt`). Times are wall time for one command, pointer as given there.
Rows 19, 20, 28, 30, 31b and 32 come from the re-run at the end of that file, after the rule that a cancelled
screenful makes the distance unknown (section 2.4); only rows with a cancelled read could change. Earlier results come
from the files named in the row.

### A. The page classes PR #128's rounds failed on or slowed down

| # | Page class (local page) | Earlier result | Main | Design | vs main |
|---|---|---|---|---|---|
| 1 | Document scroller with a lazy list (`www/longlist.html`, the Done-when) | r3: 6.2 s, `3586px (at bottom)` (`r3-verifier/repro/longlist-branch.txt`) | 15.4 s; 80 rows and "End of list"; y 4331/4331 | 4.9 s, `scrolled: 4331px (at bottom)`; same state | Same, 10.5 s faster |
| 2 | Light-DOM scroller filling the window (`r3-verifier/repro/pages/v-lightbox.html`) | measured, pass | 13.1 s; 11487/11487 | 8.9 s, `11487px (at bottom)` | Same |
| 3 | Rows slotted into an open root's scroller (`shadowscroll.html?mode=slot`) | r1: false `0px (at bottom)` at 2918 (`r1-verifier/repro/branch.txt`) | 13.0 s; 11487/11487 | 9.1 s, `11487px (at bottom)` | Same |
| 4 | Scroller inside a closed root (`?mode=closed`) | r1: false `(at bottom)` at 2918; rf1-r3: `?` and the whole amount | 13.6 s; 11287/11287 | 9.0 s, `11287px (at bottom)` | Same |
| 5 | Rows slotted into a closed root's scroller; the page cannot scroll (`?mode=closed-slot`) | rf1-r3: `?` and the whole amount | 13.5 s; 11487/11487 | 9.3 s, `11487px (at bottom)`: the first walk put the hidden scroller in the set | Same |
| 6 | Same, with a document below that scrolls too (`shadowscroll2.html?mode=longdoc`) | r2: false `0px (at bottom)` at 2918 (R2-V1, `r2-verifier/repro/branch.txt`) | 13.8 s; list 11487/11487. The page shows only the list; on the r3 copy of this page main ends with the document at 3000 too (`r3-verifier/repro/main.txt`) | 11.3 s, `14487px (at bottom)`: the list's 11487 and the document's 3000 | Same |
| 7 | Closed root on a plain `<div>` (`?mode=div`) | r2: false `(at bottom)`; rf2, r3: `?` | 13.7 s; 11487/11487 | 8.9 s, `11487px (at bottom)` | Same |
| 8 | Long page of light-DOM custom elements (`?mode=ce`) | rf1: `?` for 14.6 s (R2-S1) | 14.2 s; 11487/11487 | 8.8 s, `11487px (at bottom)` | Same |
| 9 | Loop 3's blocking page (R3-V1): a closed root on a 50vh `<div>` at the document's end, pointer on the host (`r3-verifier/repro/pages/v-r3-docend-div-closed-half.html`, document wheeled to its bottom first) | false `0px (at bottom)` with the list at 2918, then 5836 (`r3-verifier/repro/gap2-branch.txt`) | 13.8 s; list 11843/11843 | 8.6 s, `11843px (at bottom)` | Same |
| 10 | Same page, pointer above the host | `2270px (at bottom)`, then `0px (at bottom)`; list untouched | 15.2 s; nothing moves (list 0, document 2644) | 1.3 s, `0px (at bottom)`; nothing moves | Same, 13.9 s faster |
| 11 | Full-height closed host at the document's end (`v-r3-docend-ce-closed`, `v-r3-docend-div-closed`) | `?`, then `0px (at bottom)` at the max: pass (`r3-verifier/repro/gap-branch.txt`) | 13.9 s and 14.4 s; list at max, document 3000 | 9.1 s and 9.3 s, `11487px (at bottom)`; list at max, document 3000 | Same |
| 12 | Page shorter than the window (`rf2-coder/repro/cost/pages/v-rf2-short.html`) | rf2: `?` for 15.5 s (`rf2-coder/repro/cost/branch.txt`) | 15.8 s; nothing moves | 15.1 s, `scrolled: 0px`, no end claim: no box has room | Same; no speedup (section 6) |

### B. The loop-4 review's findings and nits

| # | Page class (local page) | Earlier result | Main | Design | vs main |
|---|---|---|---|---|---|
| 13a | Sticky wrapper around a slot inside a closed root's scroller, pointer on the slotted header (`r4-design-review/spike/pages/closed-sticky-slot.html`) | loop-4 sketch: false `0px (at bottom)` with the list at 1426/11986 (R4-D1, `r4-design-review/spike/spike-output.txt`) | 14.2 s; 11986/11986 | 9.2 s, `11986px (at bottom)` | Same |
| 13b | Same page, pointer on the rows | not run | 14.1 s; 11986/11986 | 9.2 s, `11986px (at bottom)` | Same |
| 14 | `html,body{height:100%}` with overflow visible (`r4-design-review/spike/pages/body-100.html`) | loop-4 sketch: the whole amount in 15.4 s, no end claim (R4-D2) | 14.4 s; y 11487/11487 | 9.2 s, `11487px (at bottom)` | Same |
| 15 | Rows slotted into a closed root's scroller, re-created on every scroll (`closed-slot-rerender.html`) | loop-4 sketch: `0px (at bottom)` after moving the list 11487 px (R4-D3) | 13.1 s; 11487/11487 | 9.1 s, `11487px (at bottom)` | Same |
| 16a | Visible inner list slotted into a closed root's outer scroller, 3000 px below it (`r6-designer/spike/pages/closed-nested.html?mode=outer`; loop-4 row 23, R4-D4) | not run | 13.6 s; inner 1473/1473, outer 2822/2822 | 4.2 s, `4295px (at bottom)`; both at max | Same |
| 16b | Rows slotted through two closed roots; the outer root's div scrolls (`?mode=two`, pointer on the rows) | not run | 13.4 s; 11487/11487 | 9.1 s, `11487px (at bottom)` | Same |
| 16c | Same, pointer on a sticky band inside the inner closed root | not run | 13.2 s; 11487/11487 | 8.9 s, `11487px (at bottom)` | Same |
| 37 | Lazy list whose next 20 rows arrive 1.5 s after the reader nears the bottom, three times (`slow-loader.html`, nit N1) | r1-coder C1: `(at bottom)` before the rows arrive | one command, 14.4 s: 100 rows, the end, y 5437/5437 | the SKILL.md loop: 2.7 s `1730px (at bottom)` (60 rows; the next batch came after the stop), 6.7 s `3707px (at bottom)` (100 rows, the end), 1.3 s `0px (at bottom)` | Same end state in 3 commands and 10.7 s. One command alone stops before a slow batch: the issue's rule, recorded below |

### C. Loop 4's structural rows

| # | Page class (local page) | Earlier result | Main | Design | vs main |
|---|---|---|---|---|---|
| 18 | Sticky column inside rows slotted into a closed root's scroller (`r4-designer/spike/pages/closed-slot-sticky.html`; pointer on the column at x 300, on the rows at x 900) | loop 4: x 300 unmeasurable (sticky rule), the whole amount | 13.3 s and 13.6 s; 11487/11487 | 8.8 s and 8.9 s, `11487px (at bottom)` | Same |
| 19 | Wheel hijack, transform mode (`transform.html`) | loop 4: the whole amount, `?` | 16.0 s; y 11487 | 16.2 s, `?`; every read cancelled | Same |
| 20 | Canvas app that scrolls its own drawing (`canvas.html`) | loop 4: the whole amount, `?` (tag rule) | 15.9 s; y 12000 | 15.7 s, `?`; cancelled | Same |
| 21 | Nested visible scrollers: inner list, then the document (`nested.html`) | loop-4 spike: stopped with both at max | 14.8 s; inner 1168/1168, document 2822 | 4.3 s, `3990px (at bottom)`; both at max | Same |
| 22a | Same-site frame filling the window (`frame-same.html`) | branch: `?` and the whole amount | 13.3 s; frame 11487/11487 | 13.7 s, `?`; the hit is in another frame | Same |
| 22b | Cross-site frame filling the window (`frame-cross.html`) | branch: `?` and the whole amount | 13.1 s; frame 11487/11487 | 13.6 s, `?`; no wheel event reached the page | Same |
| 23a | Scroll lock that cuts content off: `body{overflow:hidden}` (`locked-root.html`) | not tested | 13.4 s; nothing moves | 13.2 s, `scrolled: 0px`, no end claim: the root has room and is not at its end | Same |
| 23b | `html,body{height:100%;overflow:hidden}` (`locked-body.html`) | not tested | 13.2 s; nothing moves | 13.3 s, `scrolled: 0px`, no end claim | Same |
| 24 | `position: fixed` band under the pointer over a long document (`fixed.html`) | not tested | 14.4 s; y 11487 | 9.4 s, `11487px (at bottom)` | Same |
| 25 | Virtual list that re-creates its rows on every scroll (`recycler.html`) | not tested | 13.2 s; 11487/11487 | 8.6 s, `11487px (at bottom)` | Same |
| 26 | Text that changes under the pointer on a page with nothing to scroll (main's `www/ticker.html`, 3000 px) | rf2: `?` | 2.6 s | 3.0 s, `scrolled: 0px`, no end claim | Same |
| 27 | `scroll up` to the top (`longlist.html`, after reaching the bottom) | branch: `(at top)`, scrollY 0 | 14.7 s; y 0 | 4.4 s, `4331px (at top)`; y 0 | Same |

### D. New this round: structures no page-script read can see, and main's newer pages

| # | Page class (local page) | Main | Design | vs main |
|---|---|---|---|---|
| 28 | Fixed stage; a cancelling window listener moves the rows; pointer on the stage's empty half, which never moves (`hijack-stage.html`) | 16.6 s; y 11487 | 15.5 s, `?`; every read cancelled, and no box has room | Same |
| 29 | Same with a passive listener: nothing is cancelled, and the node under the pointer never moves (`hijack-stage-passive.html`) | 13.6 s; y 11487 | 14.0 s, `scrolled: 0px`, no end claim: no box with room reached an end | Same position. `0px` counts scroll boxes, and none moved (section 2.4) |
| 30 | A cancelling listener moves a fixed panel's messages; the document is at its bottom; pointer on a band that never moves (`hijack-panel.html`) | 15.5 s; panel 11487/11487 | 15.9 s, `?`; panel 11487/11487. Without part 1 these reads would be end reads (section 2.6) | Same |
| 31a | #288 pane: a results list in its own pane, growing to 200 rows, beside a map that cancels wheels; pointer on a result (main's `www/panes.html`) | 13.4 s; list 13586, 200 rows, the map saw no wheel | 10.5 s, `13586px (at bottom)`; the same | Same |
| 31b | Same page, pointer on the map (3000 px) | 2.6 s; zoom −20, 30 map wheels | 2.6 s, `?`; zoom −20, 30 map wheels | Same |
| 32 | 80vh map that cancels the wheel (main's `www/map.html?tall`, 3000 px) | 2.8 s; zoom −21 | 2.8 s, `?`; zoom −21 | Same. The zoom follows the random step count: in the first run main reached −22 and the design −20 |
| 33 | Focused number field under the pointer at the document's end (`numfield-end.html`) | 16.0 s; the field steps from 100 to −103 | 1.4 s, `0px (at bottom)`; the field steps from 100 to 87 | 13 stray steps where main sends 203 (O4) |
| 34 | `<textarea>` that scrolls, over a long document; the hit is inside the textarea's user-agent shadow tree (`textarea.html`) | 13.7 s; textarea and document at max | 6.0 s, `6935px (at bottom)`; both at max | Same |
| 35 | Inner list with `overscroll-behavior: contain` over a long document (`overscroll.html`, r1-coder C2) | 14.5 s; list at max, document 0 | 14.8 s, `5672px`, no end claim: the document has room and is not at its end | Same |
| 36 | Each row 40 `<div>`s deep; document at its bottom (`deep.html`) | 15.3 s | 1.3 s, `0px (at bottom)`; walks of 44 nodes in 23-28 ms | Same |

Pages without a directory are in `r6-designer/spike/pages/`, except `longlist.html`, `shadowscroll.html` and
`shadowscroll2.html`, which are the branch's `stealth-check/www/` pages, and the loop-4 pages named by their folder.

**Never worse than main.** On every row the design ends where main ends. Where it stops early, the scroll area under
the pointer is at its end, and main's further wheels move nothing there. It prints no end on the rows where main's
further wheels move content (19, 20, 22, 28-30, 31b, 32). It prints a distance only from scroll offsets it read, and
`?` when page script took the wheel. Row 37 needs the SKILL.md loop to match main, and row 33 changes the focused field
less than main.

## 4. Tests

### Unit: `abx/tests/test_scroll.py` (fake Chrome)

- **Transport.** FakeChrome answers the new calls. `DOM.getNodeForLocation` gives `{backendNodeId: 1, frameId: "T"}`,
  or another frame id when a case asks for one. `DOM.resolveNode` gives an objectId. `DOM.describeNode` gives a node
  with no slot. `Runtime.callFunctionOn` answers by function: `page.SCROLL_JS` with the next scripted read,
  `page.PARENT_JS` with null (the path ends at the hit), and `page.END_JS` with the next scripted end answer, by
  default `[true, false]`.
- **Scripted reads.** A number `n` stands for `[n, abs(n) < 1, true]`, which is what the old fake meant. `None` stands
  for a screenful whose wheel reached no element of the page. `CDPError` raises, as now.
- **Changed lines**, which the fix wave's verifier rules on in DECISIONS.md:
  - the FakeChrome docstring and its `Runtime.evaluate` branch;
  - in `test_one_still_screenful_is_not_the_end`, `sum(c.wheel) == pytest.approx(7 * SCREEN, abs=0.5)` becomes
    `7 * (SCREEN - 120) < sum(c.wheel) <= 7 * SCREEN`, since a chunk of whole steps is at most a screenful and more
    than a screenful less one step. The case's `(2700, True)` assertion still fails if abx stops at the first still
    read;
  - the float flake in `test_stops_after_two_screenfuls_that_moved_nothing` (R3-S1): `<= 2 * SCREEN + 1e-6`.
- Every other existing case stays as written and keeps its meaning.
- **New cases**, added lines, each asserting only what a caller sees (the wheeled px and the returned pair):
  - Quiet reads whose path is not at its end (`END_JS` answers `[false, false]`), as behind a lock or a hidden
    scroller: the whole amount is wheeled, and `(0, False)` comes back.
  - A walk that finds a scroll box it had not read (`[true, true]` twice): it stops with `(None, True)`, and
    `scrolled_line(None, True, 20000) == "scrolled: ? (at bottom)"`.
  - A hit in another frame: the whole amount, `(None, False)` (nit N4).
  - A page that cancels the wheel (`[0, false, true]` forever): the whole amount, `(0, False)`.
  - A screenful whose wheel reached nothing, between two end reads: the count starts again, so abx stops two end
    reads after a new baseline, and the distance is `None`.

### Integration: `stealth-check/t_abx.py` (lane A, headed)

- The branch's checks on `longlist.html` and on the open root stay as they are (checks 63-66 and 71 in the branch's
  numbering).
- Changed expectations, ruled like any changed test line. They expected `scrolled: ?` where abx now measures:
  - the closed root (67) and rows slotted into a closed root (68): `<N>px (at bottom)` with N within 2 px of the list's
    max;
  - a closed slot over a long document (69) and a closed root on a `<div>` (70): `(at bottom)` with the list at its
    max, and for 69 the document at its max too.
- New checks, added lines only. Their pages move into `stealth-check/www/` with `probe.js`, so the probe-wide checks
  judge them. `scroll` puts the pointer at a random point in the viewport's central half, so a row that needs the
  pointer on one element gets a variant where that element covers the central half.
  - Loop 3's blocking page (R3-V1), made deterministic: a closed root on an 80vh `<div>` at the end of a 3000 px
    page. Once the document is at its bottom, one `scroll down 20000` leaves the list at its max with `(at bottom)`.
  - The same page as loop 3 found it (the 50vh host): five commands. Any command that printed `(at bottom)` left the
    list at its max or did not move it.
  - Rows 13 (a sticky wrapper over a closed slot), 15 (slotted rows re-created on every scroll), 16a (a hidden outer
    scroller) and 16c (two closed roots, a sticky band): `(at bottom)` only with every scroller at its max, and for 15
    a distance within 2 px of the list's max.
  - Rows 28 and 30 (a cancelled wheel moves a transform while the node under the pointer stays put) and 29 (a passive
    transform): no end claim, and the content as far along as on main.
  - Rows 22a and 22b (frames): `?`, and the frame at its max.
  - Rows 23a and 23b (locks) and row 12 (a short page): `scrolled: 0px` with no end claim.
  - Row 14 (`html,body{height:100%}`): `(at bottom)` at the max in under 10 s.
  - Row 31a (the #288 pane): after `hover` on a result, `scroll down 20000` brings the list to its end with
    `(at bottom)`, and the map sees no wheel.
  - Row 37 (a slow loader): the SKILL.md loop, `scroll down 20000` until `scrolled: 0px (at bottom)`, at most 6
    commands, loads all three batches and "End of list".
  - The full-amount rows (12, 22, 23, 28, 29) use `scroll down 3000` to keep the run short.
  - The probe-wide C7/C11 and B3 checks still hold.

### Main-vs-branch regression run

The r3 verifier's runner (`r3-verifier/repro/run_repro.py`), updated for main's current CLI, runs every page of the
matrix on main and on the branch through the real CLI: `abx open`, then `abx scroll down 20000` twice; five times on
loop 3's 50vh page (R3-V1); for row 37, main once against the branch's SKILL.md loop. Save both sides. A row where
main ends further along, or where the branch claims an end that main scrolls past, is blocking (Severity (a), (b)).

## 5. The loop-4 review's findings

| Finding | What it found | This note |
|---|---|---|
| R4-D1 (blocking) | The sticky exclusion missed a sticky wrapper inside a closed root, so the "node did not move" proof stopped early. | Part 3's path comes from CDP, so the hidden scroller is on it. The sticky rule is gone, and "the node did not move" is only a veto. Rows 13a, 13b, 16c. |
| R4-D2 | `<body>` always counted, so `html,body{height:100%}` never stopped early. | `<body>` counts only when its `overflow-y` is not `visible`. Rows 14, 23a, 23b. |
| R4-D3 | A replaced node under the pointer gave a measured 0 px. | The distance is unknown when nothing read moved and the hit moved or was replaced. Row 15. |
| R4-D4 | A "documented residual" for latching would print a false end. | Removed. The hidden outer scroller is on the path, so latching can only delay the stop. Row 16a. |
| N1 | No slow-loader row. | Row 37, with the comparison rule. |
| N2 | The frame path kept an old baseline. | A hit in another frame, or a screenful whose wheel reached nothing, makes the next read a new baseline. |
| N3 | A scroll of one screenful or less never ends. | Kept on purpose. SKILL.md says so (section 2.5). |
| N4 | A unit case pinned "SCROLL_JS is never called". | The case asserts the wheeled px and the returned pair. |
| N5 | SKILL.md should say what `<N>px` with no end means. | Section 2.7, step 5. |

## 6. Not chosen

- **A walk on every read.** It has one code path, but it costs two CDP calls per path node after every screenful, each
  waiting for a main thread that is busy scrolling.
- **The conservative variant**, where a slot only CDP can see makes the read unmeasurable. Rows 5, 6 and 13 would lose
  the speedup. The walk measures them for a few milliseconds per quiet read.
- **`Tab.wheel(min(screen, px left))` per screenful** (the branch's loop): about 28 extra steps per 20000 px, and
  slower than main on every page with no provable end (section 2.5).
- **One `Tab.wheel(total_px, moved=…)` run with a read every ~7 steps.** It sends main's steps, but `moved()` does not
  see the step's size, so a chunk would be 7 steps of 80-120 px, up to 1.2 screenfuls, and the unit bound
  `<= 2 * SCREEN` would have to loosen.
- **`DOMDebugger.getEventListeners`**, to find the page's non-passive wheel listeners: a new CDP method, and so a
  stealth decision. The isolated-world listener measures what happened to abx's own events with no new method.
- **A screenshot diff as a veto.** An animation anywhere on screen (an ad, a carousel, a caret) would block the stop,
  and a uniform area still reads as still.
- **The loop-4 tag rule** (`iframe`, `frame`, `embed`, `object` and `canvas` are unmeasurable). Part 1 measures the
  same cases for any element: the wheel went elsewhere, or page script cancelled it.
- **The speedup on a page with nothing to scroll** (row 12, which loop 4 stopped in 1.7 s). There is no end to prove,
  and row 29 shows how claiming one goes wrong.

## 7. Open items for the design reviewer

- **O1, latching.** Headed macOS Chrome may latch a wheel run to an inner scroller at its end. The headless spikes saw
  no latching. Every scroller on the path must be at its end, so latching can only delay the stop. The lane-A
  integration run shows the headed time.
- **O2, the listener's residual** (section 2.9).
- **O3, the pointer.** `(at bottom)` describes the scroll area under the pointer. Pointer placement for `scroll` is
  main's (#288) and out of scope.
- **O4, a focused number field under the pointer** (row 33). Chrome steps a focused number field on a wheel over it,
  and does not count that as a cancel, so abx sees a still page at its end and stops: 13 stray steps where main sends
  203. Both change the field. The open issue #327 covers this on main (`scroll` wheels at a random point without
  checking what is under it). The design makes it smaller and does not fix it.

## Decisions made without the user (for DECISIONS.md when the code lands)

- Rename main's `Tab.scroll()` (the frame offset) to `Tab.scroll_offset()`, so `Tab.scroll(px)` keeps its name and
  its tests.
- Send main's wheel steps in chunks of at most a screenful, and change one unit assertion to match (section 4).
- Add a passive `wheel` listener to the page's window in the abx isolated world, to see whether the wheel arrived and
  whether the page cancelled it.
- Claim an end only when a scroll box on the path has room and reached its end. A page with nothing to scroll wheels
  the whole amount, as on main.
- When the end is proven and the distance is not, print `scrolled: ? (at bottom)`.
- Compare a slow lazy loader with main through the SKILL.md loop (repeat until `scrolled: 0px (at bottom)`), since the
  issue asks abx to stop after two batches with no movement.
