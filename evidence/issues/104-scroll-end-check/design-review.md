# #104 design review, loop 6: not accepted

**Decision.** Not accepted. The note meets two of the three acceptance tests. Its negative-case matrix covers every
failure seen in loops 1 to 4, and on every row of that matrix the design ends where main ends. It also fits the module
boundaries. But four pages outside the matrix break the design's own sketch, and two of them give a false end claim
where main scrolls further: a locked root that reads as at its top (R6-D1) and page script that moves content on a
wheel it does not cancel (R6-D2). Both are Severity (a) and (b) once coded. The spike below shows a fix for each, with
no change on the matrix rows it re-ran. One revision with those fixes, re-reviewed, should be enough.

Reviewer: fresh design reviewer, loop 6. Verdict: `r6-design-review/verdict.json`. Gate: `r6-design-review/gate.txt`
(fail, exit 20: 2 blocking, 3 should-fix, 2 nits). The loop-4 review that this file replaces is in git at commit
c43866d.

## How I checked

- I read `design.md` (loop 6, commit 4220e7e), the loop-4 review, `INTENT.md`, `POSTMORTEM.md`, `gates.txt`, every
  coder, verifier and designer verdict (r1 to r6), the issue thread, and main's code that the design merges into
  (commit 53f51f9): `Tab.hit_at`, `Tab.call`, `Tab._world`, `Tab.wheel`, `Tab.scroll()`, `cmd_scroll`,
  `human.scroll_steps`, the allowlist, and every test and integration check that runs `scroll`.
- I checked the designer's spike output line by line against the matrix. Every MAIN and DESIGN result in sections 3A
  to 3D matches `r6-designer/spike/spike-output.txt`.
- I ran the design's sketch on pages the matrix does not have. `r6-design-review/spike/spike.py` copies the designer's
  `SCROLL_JS`, `END_JS`, `PARENT_JS` and `Proto` loop verbatim (a `diff` of that block against the designer's file is
  empty), on main's abx, in a throwaway headless Chrome on port 9343 with local pages only
  (`r6-design-review/spike/command.txt`). Each new page also ran main's `Tab.wheel`. A variant, FIXED, adds the box rule
  and the baseline fix proposed below; WATCH and WATCH2 add two versions of a page-change veto. `slim.py` moves the
  spike's files to the raw folder:
  `/Users/dphang/dev/agent-browser-evidence/issues/104-scroll-end-check/r6-design-review/spike/`.

## Coverage of the failures seen so far

| Earlier failure | Evidence | Matrix row | Covered |
|---|---|---|---|
| Rows slotted into an open root's scroller, and a scroller inside a closed root (r1 V1) | `r1-verifier/repro/branch.txt` | 3, 4 | yes |
| Wrong cause on the `?` line (r1 V2, rf1 C3, rf2 RF2-C1) | `r1-verifier/verdict.json` | 2.5 output lines | yes |
| A scroll of one screenful or less never ends (r1 V3, loop-4 N3) | `r1-verifier/verdict.json` | 2.5, kept on purpose | yes |
| A slow lazy loader gets `(at bottom)` before its rows arrive (r1-coder C1, loop-4 N1) | `r1-coder/verdict.json` | 37 | yes |
| `overscroll-behavior: contain` reports the pane's end (r1-coder C2, loop-4 N5) | `r1-coder/verdict.json` | 35 | yes |
| The custom-element name guess (rf1 C4, R2-S1) | `r2-verifier/repro/branch.txt` | 8 | yes |
| A closed slot over a long document, and a closed root on a `<div>` (R2-V1) | `r2-verifier/repro/branch.txt` | 6, 7 | yes |
| A short or locked page wheels 15 s (rf2 RF2-C3) | `rf2-coder/repro/cost/branch.txt` | 12, 23a, 23b | yes |
| A half-height closed host at the document's end (R3-V1) | `r3-verifier/repro/gap2-branch.txt` | 9, 10, 11 | yes |
| The float flake in `test_scroll.py` (R3-S1, RF2-C2) | `r3-verifier/verdict.json` | section 4 | yes |
| Latching on headed macOS, and a sticky element on the path (loop-4 designer O1, O2) | `r4-designer/verdict.json` | O1; 13, 16c, 18 | yes |
| A sticky wrapper around a closed slot (R4-D1) | loop-4 review spike | 13a, 13b, 16c | yes |
| `html,body{height:100%}` never stops (R4-D2) | loop-4 review spike | 14 | yes |
| A replaced hit reads as a measured 0 px (R4-D3) | loop-4 review spike | 15 | yes |
| A documented latching residual (R4-D4) | loop-4 review | 16a | yes |
| The frame baseline, and a unit case pinned to SCROLL_JS (loop-4 N2, N4) | loop-4 review | 2.4, section 4 | yes |

## Findings

### Blocking: a locked root reads as at its top (R6-D1)

Part 3 always counts the root as a scroll box, even when `overflow: hidden` keeps the wheel from moving it. Going up,
a locked root at scrollTop 0 with room then counts as a box that reached its end. The page `spike/pages/pinned-up.html`
copies a smooth-scroll layout: html and body have `overflow: hidden`, a passive wheel listener on the window moves the
content (still in flow) with a transform, and a pinned section stays put under the pointer. Whether a given
smooth-scroll library's listener is passive was not checked. After a scroll down to y=6000, `scroll up 20000` gives:

```
   MAIN   [ 13.3s] before: y=6000 max=11487 root=0/11487 | after: y=0 max=11487 root=0/11487
   DESIGN [  1.3s] 'scrolled: 0px (at top)' | before: y=6000 max=11487 root=0/11487 | after: y=4659 max=11487 root=0/11487
   FIXED  [ 13.6s] 'scrolled: 0px' | before: y=6000 max=11487 root=0/11487 | after: y=0 max=11487 root=0/11487
```

The design's reads show `end=True` with `boxes=[['body', 0, 0], ['html', 0, 11487]]`. The note's part 3 reasoning
(a page where nothing can scroll natively has no end to prove) already covers this page. The rule misses it because a
locked root has room on paper.

**Fix: count a box only when a wheel can scroll it.** The root counts unless the viewport's overflow-y is hidden or
clip; the viewport takes html's overflow, or body's when html's is visible. Body counts only when html's overflow is
not visible (otherwise its overflow belongs to the viewport) and its own overflow-y is auto, scroll or overlay. Other
elements stay as now. FIXED does this in two lines of `END_JS`. On the matrix rows it touches, FIXED prints the same
line as the design: rows 1, 5, 10, 14, 23a, 23b, 29 and 31a (`spike-output.txt`, the DESIGN and FIXED lines of each).
The same rule fixes the overflow-x finding below (R6-S2).

### Blocking: page script that moves content on a wheel it does not cancel (R6-D2)

Section 2.1 calls part 1 "the measured fallback that the POSTMORTEM rule asks for when page script moves content on a
wheel". Part 1 measures only cancelled wheels. When page script moves content on a wheel it lets through, the design
sees it only if the moved content is under the pointer (part 2) or if no box with room is on the path (part 3, row 29).
The note lists no residual for the remaining case. The page `spike/pages/passive-panel.html` is row 30's page with the
panel's listener made passive. The document is at its bottom, and the pointer rests on a band that never moves:

```
   MAIN   [ 14.9s] before: panel=0/11487 doc=2947/2947 | after: panel=11487/11487 doc=2947/2947
   DESIGN [  1.2s] 'scrolled: 0px (at bottom)' | before: panel=0/11487 doc=2947/2947 | after: panel=1342/11487 doc=2947/2947
```

Every design read says `"cancelled": false, "same": true, "shifted": false` with `end=True`, so abx claims the end
while main's wheels carry the messages 10,000 px further.

**Fix: veto the stop when page script changes the page during a screenful, and measure what the veto costs.** I tried
two vetoes, each an isolated-world `MutationObserver` on the document that makes a screenful not quiet:

| Variant | What it counts | Row A | longlist (Done-when) | closed slot | results pane (#288) | churn page |
|---|---|---|---|---|---|---|
| WATCH | any element insertion or removal, any attribute change | stops at the panel's end, 10.2 s | no end, 14.6 s | no end, 13.0 s | no end, 13.5 s | 1.3 s |
| WATCH2 | `style` and `class` attribute changes only | stops at the panel's end, 10.2 s | `4331px (at bottom)`, 4.7 s | `11487px (at bottom)`, 9.4 s | `13586px (at bottom)`, 10.6 s | `0px (at bottom)`, 2.2 s |

WATCH fails the Done-when page: `probe.js` inserts iframes, so every read there counts a change. WATCH2 fixes row A
with the panel at 11487/11487 (`'scrolled: 0px (at bottom)'` once the listener's transform stops changing) and keeps
the stop on the other rows. The churn page (`spike/pages/churn-end.html`) has a clock that changes text every 100 ms
and a carousel that changes `style.transform` every 2 s.

WATCH2 still cannot see canvas drawing, changes inside shadow trees it does not observe, SVG `transform` attributes, or
the scroll offsets of elements off the path. Any read abx takes short of pixels leaves some of this class unmeasured.
So the next note should list these residuals, and the orchestrator should record a ruling on them in `DECISIONS.md`
before code, so that the verifier judges against the ruling and does not build a fifth counter-example to reopen it.

### Should-fix

- **One null read turns every later read into a baseline (R6-S1).** In the sketch's `Tab.scroll`, `first = r is None`.
  A baseline read returns None, so after one null read (a frame under the pointer, a failed read) every later read is a
  baseline, and the command never stops. A same-site frame that passes under the pointer is enough
  (`spike/pages/frame-pass.html`): the design sends all 20000 px in 15.4 s and prints
  `scrolled: ? (could not measure the scroll under the pointer)`; FIXED stops at the bottom in 4.0 s with
  `scrolled: ? (at bottom)` after 5796 px; main takes 14.7 s, and all three end at y=4262/4262. Section 4's fake hides
  this: it answers a first read with a scripted read, where SCROLL_JS returns null. Fix: after a baseline read that
  succeeded, take normal reads again (`Fixed.scroll_px` in the spike); make the fake return null for a first read; add
  an integration row with a frame that passes under the pointer.
- **`body{overflow-x:hidden}` blocks the stop (R6-S2).** That declaration makes body's computed overflow-y `auto`.
  With html's overflow visible, body's overflow goes to the viewport and body never scrolls, but the rule counts it as
  a box with room at scrollTop 0. On `spike/pages/body-100-ox.html` (the `html,body{height:100%}` reset plus that
  line) the design wheels the whole amount in 14.1 s with no end; FIXED stops with `(at bottom)` in 8.8 s. The
  box rule above (R6-D1) fixes it.
- **Main's scroll tests are missing from the test plan (R6-S3).** Five tests in `abx/tests/test_move.py` (#288, one of
  them run three ways) run whole `scroll` commands against fakes that do not answer the new reads:
  `fake-check.txt` shows `Chrome    Tab.hit_at (every read): raises KeyError: 'backendNodeId'`,
  `Hoverable Tab.call(7, SCROLL_JS) (every read): returns None` and
  `Hoverable DOM.describeNode(...)['node'] (the walk): raises KeyError: 'node'`. After the merge they fail until the
  fakes learn the new calls. Section 4 should name both fakes, say what each new branch answers, and mark any changed
  line (Hoverable's catch-all `Runtime.callFunctionOn` answer, for one) for the verifier's ruling.

### Nits

- **A reverse-column pane (R6-N1).** A chat pane with `flex-direction: column-reverse` opens at its newest row with
  scrollTop 0 and room 11487 (`spike/pages/reverse-pane.html`, row W-F). `scroll down` there never reads an end and
  takes 13.7 s, as main does. Going up, the same pane reads as at its top while it sits at its bottom, and only part 2
  keeps that from an end read. Judge the end against the box's scroll range, or record the speed loss.
- **The distance for a visible scroller first read mid-command (R6-N2).** Section 2.4 says a walk that finds an unread
  box with room makes the distance unknown. SCROLL_JS adds every page-visible ancestor to the set before END_JS runs,
  so only boxes that CDP alone sees trigger `?`. A visible scroller that moved before its first read adds only its later
  movement. Reasoned, not run. Say so in 2.4, or flag those boxes too.

## Module boundaries: fit

- The reads, the walk and the loop stay in `page.py`'s `Tab`, which already owns hit-testing (`hit_at`), the isolated
  world (`call`, `_world`) and the wheel. `cli.py` keeps the line format, and `human.py` gets at most a pure chunking
  helper. The box rule, the veto and the baseline fix stay inside `END_JS`, `SCROLL_JS` and `Tab.scroll`.
- Renaming main's `Tab.scroll()` to `Tab.scroll_offset()` touches one definition and one caller
  (`git grep '\.scroll()'` finds only `page.py:1190`). `test_frames.py` answers that read by its expression, so the
  rename changes no test line.
- Every CDP method the design calls is on main's allowlist. A `MutationObserver` in the abx world needs no new method.
  Like the wheel listener, it lives where page script cannot reach it (reasoned; not measured), and it needs a TELLS.md
  entry.

## What the next revision must show

1. The box rule (R6-D1, R6-S2), with rows B and D in the matrix and the lock rows re-run.
2. A measured veto for page script that changes the page during a screenful (R6-D2; WATCH2 or better), row A in the
   matrix, its cost on main's `www` pages that load `probe.js`, and the residuals it cannot see, listed for a ruling.
3. The baseline fix (R6-S1), a unit fake that returns null for a first read, and an integration row with a frame that
   passes under the pointer.
4. `test_move.py`'s fakes in the test plan (R6-S3).
5. The four new pages (`spike/pages/passive-panel.html`, `pinned-up.html`, `frame-pass.html`, `body-100-ox.html`) as
   integration modes under `stealth-check/www/`, added lines only.
