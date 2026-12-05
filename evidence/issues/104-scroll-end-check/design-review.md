# #104 design review, loop 4: not accepted

**Decision.** Not accepted. The design is one revision away from acceptance. Its approach is right: hit-test with
`DOM.getNodeForLocation`, walk the path in the abx world, and require positive proof of the end. The matrix covers
every failure seen so far, and the design fits the module boundaries. But the design's own SCROLL_JS sketch prints a
false `scrolled: 0px (at bottom)` on a closed-root page where main reaches the end (R4-D1). That is the failure that
sank loops 1 to 3, in the same class, and it is Severity (a) plus (b) once coded. The revision needs one measured
step and three small fixes. Each comes with a page and a run below.

Reviewer: fresh design reviewer, loop 4. Verdict: `r4-design-review/verdict.json`. Gate: `r4-design-review/gate.txt`.

## How I checked

- I read `design.md`, `INTENT.md`, `POSTMORTEM.md`, `gates.txt` and every verifier and coder verdict (r1, rf1, r2,
  rf2, r3). I also read the designer's spike (`r4-designer/spike/`), the branch diff against `origin/main`, main's
  `Tab.cover`, `Tab.call` and `Tab.scroll()`, the CDP allowlist and the issue thread.
- I ran the design's SCROLL_JS sketch (§2.1, verbatim) with its §2.2 loop in a throwaway headless Chrome (port 9353,
  local pages only). Each page also got main's behaviour, one 20000 px wheel run. Script, pages, command and output are
  in `r4-design-review/spike/`.
- **Controls agree with the designer.** Row 1 (`longlist.html`) stops at the bottom in 5.1 s against main's 15.3 s.
  Row 5 (`shadowscroll.html?mode=closed-slot`) prints `scrolled: ? (at bottom)` at 11487/11487, as the matrix says.
  These ran under the design's own loop, which reads right after each screenful. The designer's spike waited 0.3 s
  before each read. So the harness is sound, and the no-settle loop does not change rows 1 and 5.

## Coverage of the failures seen so far

| Earlier failure | Evidence | Matrix row | Covered |
|---|---|---|---|
| r1 V1, rows slotted into an open root's scroller | `r1-verifier/repro/branch.txt` | 3 | yes |
| r1 V1, scroller inside a closed root | `r1-verifier/repro/branch.txt` | 4 | yes |
| rows slotted into a closed root (page cannot scroll) | `r2-verifier/repro/pages/v-shadow-closed-slot.html` | 5 | yes, by S2 (see R4-D1) |
| r2 R2-V1, closed slot on a long document | `r2-verifier/repro/branch.txt` | 6 | yes |
| r2 R2-V1, closed root on a plain `<div>` | `r2-verifier/repro/branch.txt` | 7 | yes |
| r2 R2-S1, light-DOM custom elements | `r2-verifier/repro/branch.txt` | 8 | yes |
| r3 R3-V1, half-height closed host at the document end | `r3-verifier/repro/gap2-branch.txt` | 9, 10 | yes |
| r3, full-height closed host at the document end | `r3-verifier/repro/gap-branch.txt` | 11 | yes |
| rf2 RF2-C3, short page and scroll locks cost 15 s | `rf2-coder/repro/cost/branch.txt` | 12, 18 | yes |
| R3-S1, float flake in test_scroll.py | `r3-verifier/flake-test_scroll.txt` | §4 | yes |
| Done-when and the light scroller | `r3-verifier/repro/longlist-branch.txt`, `r1-verifier/repro/` | 1, 2 | yes |
| r1 V3 (nit), a scroll of two screenfuls or less never reports the end | `r1-verifier/verdict.json` | none | no (N3) |
| r1-coder C1 (nit), a slow lazy loader gets `(at bottom)` before its rows arrive | `r1-coder/verdict.json` | none | no (N1) |

Every blocking and should-fix failure has a row. Two old nits do not, and they stay nits.

## Findings

### R4-D1 (blocking). The sticky exception to S2 cannot see a closed root, which is where S2 is needed

**Where.** §2.1 says "When a scroller on the hit's scroll chain scrolls, the hit moves on screen, with two exceptions.
A sticky hit is excluded above." The exclusion tests `path.some(position === 'sticky')`. But the path follows
`assignedSlot`, and §2.1 itself says that is null for a closed root. So for content slotted into a closed root, the
path jumps from the light node to the host. It skips every shadow-side ancestor, including a sticky wrapper around
the slot. S2 is the only proof for exactly this class (row 5), so its guard is blind where it matters.

**Reproduced with the design's own sketch.** Page `r4-design-review/spike/pages/closed-sticky-slot.html` has a closed
root that holds the scroller. Inside it, a `position: sticky` wrapper holds a named slot, and the rows go in the default
slot. The pointer is on the slotted header. Read 1 is `[0, true]` and read 2 is `[0, true]`. After 1.4 s the design
prints `scrolled: 0px (at bottom)`, with the hidden list at 1426/11986. Main reaches 11986/11986
(`r4-design-review/spike/spike-output.txt`). That is Severity (a), since main does better, and (b), a false end
claim. It is also row 13's class with the sticky element in the other place, so row 13's "Yes, same as main" holds
only for a sticky element in the light DOM.

**Why it matters more than one page.** The POSTMORTEM rule asks for a *measured* fallback for each structure a
page-script read cannot see, not an inferred one. For closed-root slots, S2 is still an inference ("the hit did not
move, so nothing under it scrolled"). Loops 1 to 3 each failed on one more counter-example to an inference of this
kind.

**Fix: measure the slot.** CDP sees what the isolated world cannot. `DOM.describeNode` is allowlisted, accepts an
`objectId`, and reports `assignedSlot` through closed roots (designer's spike, `?mode=closed-slot`: `cdpSlot=SLOT`).
On a *candidate* end read only (S0, S1 and S2 all hold, which happens at most two or three times per command), do this:

1. Ask `DOM.describeNode` for each element on the walked path that JS saw with no slot.
2. When CDP names a slot, resolve that slot into the abx world (`DOM.resolveNode`) and walk on from it.
3. Re-test S1 and the sticky rule on the completed flat-tree path.

The cost is about two calls per path element on those few reads, and no new CDP method. The hidden scroller and any
sticky wrapper are then on the path. Row 5 measures a number instead of printing `?`. R4-D1's page becomes
unmeasurable (sticky), which is main's behaviour. Row 23 stops depending on O1 (see R4-D4). If the designer prefers
something simpler, there is a conservative variant: when CDP reports a slot JS could not see, make the read
unmeasurable. Rows 5 and 6 then lose the speedup but stay as good as main.

### R4-D2 (should-fix). `<body>` always counts, so the common `html,body{height:100%}` reset never stops early

**Where.** §2.1 S1 says "`document.scrollingElement` and `document.body` always count as scroll containers, whatever
their `overflow-y`."

**Reproduced.** In `spike/pages/body-100.html` the overflow is left visible, the root scrolls the rows, and
`body.scrollHeight/clientHeight` is 12200/713. The design wheels the full amount in 15.4 s and prints
`scrolled: 11487px` with no end claim. Main takes 14.6 s. That is no worse than main, but the issue's speedup is lost
on a page class many sites use. There is also an agent cost. SKILL.md's loop says to repeat until
`scrolled: 0px (at bottom)`, so on these pages it never sees the end signal.

**Fix.** Count `document.body` only when its computed `overflow-y` is not `visible`. The root keeps counting always.
Both lock pages stay locked. On `locked-root.html` the root is stuck at 0 of 11487. On `locked-body.html` the body has
`overflow: hidden`. Re-run `locked-root`, `locked-body` and `body-100` to show this.

### R4-D3 (should-fix). A replaced hit reports a measured 0 px instead of `?`

**Where.** §2.1 says `moved` is null "while the last hit (still connected) moved". The sketch encodes that as
`Math.abs(tops) < 1 && was && shifted`. When the last hit was disconnected, `was` is false, so `moved` is the visible
offsets' 0.

**Reproduced.** `spike/pages/closed-slot-rerender.html` has rows slotted into a closed root's scroller, and the page
re-creates them on every scroll, as a light-DOM virtualizer does. The design prints `scrolled: 0px (at bottom)` while
the hidden list went from 0 to 11487 of 11487. The end position matches main's, but the distance is false. Row 20
reasons only about a visible scroller.

**Fix.** Make `moved` null when `Math.abs(tops) < 1 && shifted`, since `shifted` already covers a disconnected hit, and
drop "(still connected)" from the text. With R4-D1's fix this page measures the hidden scroller, but the guard is
still right for anything that stays unseen.

### R4-D4 (should-fix). Decide O1's branch now, and do not keep "documented residual" as an option

Row 23 says that under latching abx "would print `(at bottom)` while a new gesture could still move the outer
scroller". That is a false end claim, Severity (b), so "accepting it as a documented residual" (§6 O1) cannot be one
of the outcomes. R4-D1's measured walk removes the risk: the outer hidden scroller is then on the path, and S1 holds
the stop off whether or not Chrome latches. O1 then affects only speed, with no early stop under latching, which is
main's behaviour. If R4-D1 takes the conservative variant instead, the pause before the confirming read becomes
mandatory once O1 shows latching.

### Nits

- **N1.** Add a slow lazy-loader row, for example rows that arrive 1.5 s after the bottom is reached. State that the
  comparison with main is the SKILL.md loop (repeat until `0px (at bottom)`), not one command. That is the issue's
  accepted tradeoff (r1-coder C1). Without the row, a verifier could rule a single-command comparison as Severity (a).
- **N2.** §2.1 says Python skips SCROLL_JS on a frame hit. That leaves `globalThis.abxScroll` from two screenfuls
  back. The null read resets the end count, so this is sound, but say that the frame path also resets the baseline,
  so the JS and Python agree.
- **N3.** r1 V3 is still open. A request of one screenful or less, such as the default `scroll down` (600 px), can
  never print an end. Document it in SKILL.md or leave it as it is on purpose.
- **N4.** §4 has the unit case "SCROLL_JS is never called" on a frame hit. That pins the implementation. Assert what a
  caller can observe instead: the whole amount wheeled and `(None, False)`.
- **N5.** SKILL.md (§2.3 step 5) should also say what `scrolled: <N>px` with no end claim means. It means abx wheeled
  the full amount and saw no end, for example under a scroll lock or `overscroll-behavior: contain`. r1-coder C2 is
  the second case. The new S1 turns it from "container's end" into no early stop, which is main's behaviour.

## Module boundaries: fit

- `SCROLL_JS`, `Tab._scroll_read` and the loop stay in `page.py`'s `Tab`. `Tab` already owns hit-testing
  (`Tab.cover`), the isolated world (`Tab.call`) and the wheel. `cli.py` keeps only the line format, and `human.py` is
  untouched. R4-D1's fix also lives in `Tab`.
- The rename of main's `Tab.scroll()` to `Tab.scroll_offset()` is one def and one caller (`origin/main`
  `abx/abx/page.py:589`, inside `Tab.cover`). `git grep '\.scroll()'` finds no other caller in `abx/` or
  `stealth-check/`, so no test line changes for it.
- `cmd_scroll` always holds a page `Tab` (cli.py constructs it from a target id), so the page coordinates in §2.1 are
  right.
- Stealth: no new CDP method. R4-D1 adds `DOM.describeNode`, which is already allowlisted (#9, TELLS B13) and
  read-only.

## What the next revision must show

1. R4-D1: the measured slot step, or the conservative variant, with the spike re-run on
   `r4-design-review/spike/pages/closed-sticky-slot.html` (pointer at the header and at the rows) and on rows 4 to 7.
2. R4-D2 and R4-D3: the two one-line rule changes, re-run on `body-100`, `locked-root`, `locked-body` and
   `closed-slot-rerender`.
3. Matrix rows for the three new pages, each with a local page that moves into `stealth-check/www/` as an
   integration mode (additions only), plus N1's row.
4. O1 resolved per R4-D4.
