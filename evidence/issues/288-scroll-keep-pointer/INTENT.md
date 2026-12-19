# #288: `abx scroll` wheels where `hover` left the pointer

**Goal.** After `abx hover <a row>`, `abx scroll down N` wheels over that row with no pointer move, so a list in its
own side pane scrolls and loads more, and a map beside it sees no wheel. Every other scroll keeps main's behaviour:
the pointer moves to a random point in the viewport's central half and wheels there.

**Changed from the issue's proposal (r1, on evidence).** The issue proposed wheeling wherever the pointer rests,
moving only when no point is saved or it is off the viewport. A prototype of that did worse than main on two #287
pages (`r1-coder/after-act-keep-pointer.txt` against `after-act-main.txt`, 3 of 3 runs each). After `click` on a
section of a fixed scrolling sidebar, `scroll down 2000` scrolled the sidebar (nav=1687) where main scrolled the
article (page=1424). After `type 12` into a number field, `scroll down 600` stepped the field to 5 or 6 and left the
page at 0, while abx printed `ok`; main kept 12 and scrolled 600. So the pointer is kept only when `hover` put it
there, on the same document. Prototype diff: `r1-coder/keep-pointer-prototype.diff`.

**Out of scope.** A `--at <ref>` flag (the issue's fallback). Stopping at the end of a list and reporting the distance
(#104). Scroll chaining out of iframes (#244). The wheel point of click, hover and type (#287, merged). Real sites.

**Done when / proof.**
- Unit (abx/tests/test_move.py, whole commands on a fake Chrome): after `hover e7`, two `scroll`s send no mouseMoved
  and every mouseWheel goes where the hover left the pointer. After a `click` outside the central half, after `hover`
  on a page loaded since, and with no saved pointer, the pointer moves into the central half and wheels there. The
  first is red on main (`r1-coder/red.txt`). The click and page-loaded cases fail on the issue's proposal
  (`r1-coder/guard-vs-keep-pointer.txt`).
- Integration (stealth-check/t_abx.py, lane A): on stealth-check/www/panes.html (a 22vw lazy results list beside a
  map that zooms on a wheel), `hover <Result 3>` then `scroll down 1500`, 3 fresh loads, gives list scrollTop > 0,
  more than 20 rows, and the map at zoom 10 with 0 wheels. On main it fails (`r1-coder/integration-red.txt`). The
  existing `scroll command: wheel steps` check still passes (a plain scroll moves the page).
- Headless main against branch (`r1-coder/repro-main.txt`, `repro-branch.txt`, `after-act-*.txt`).
- skills/browser/SKILL.md tells agents to `hover` a row of a list in its own pane before `scroll`.

**Tier.** small: two functions in one module (`Run.cmd_hover`, `Run.cmd_scroll`) and one agent-state key, no new CDP
method, no new input event type. On the same document after a hover, scroll sends fewer pointer moves than main
(none). Otherwise its input is main's.
