# #116: text <eN> prints the visible text of one element

**Goal.** `abx text <ref>` (`e12`, or `f2e5` inside an iframe) prints the visible text of that element and what is
inside it, and nothing else on the page. An agent reads one region of a long page this way and keeps the default
`--max` (in ~/.abx/runs/2026-12-03/actions.jsonl, rows 31 and 33, it raised `--max` to 40000 instead). The element's
text follows the rules page text follows: hidden descendants give nothing, open shadow roots inside it are read
(#167), and a hidden element gives no text at all. A StaticText ref (a text node) gives its own text. `--max` caps
the output. A ref from a document the page no longer shows, or a node the page removed, gives
`error: stale ref, run snapshot` (exit 1) and prints no text.

**Out of scope.** Plain `abx text` output stays as it is. Frames inside the element are not read: the ref reads one
document, the one its own frame shows. No new CDP method: the read uses `DOM.resolveNode` and
`Runtime.callFunctionOn` in the abx isolated world, which `Tab.call` already sends for click and type.

**Done when / proof.**
- Unit tests (abx/tests/test_stale_ref.py, `text <ref>` section): a page ref and a frame ref each print their own
  node's text; a ref from before a reload in a new process, or one whose frame loaded its next step, is refused
  with no text printed; a load that commits during the read is refused too; a node the page removed is a stale ref;
  `--max` cuts the element's text and says so.
- Integration (stealth-check/t_abx.py on the new stealth-check/www/region.html and on frames.html): the Results
  region's text holds its own line and its web component's shadow-root line and none of the page around it or its
  hidden line; a StaticText ref inside the shadow root prints that line alone; once the region is hidden its text is
  empty; after a reload its ref is stale; a cross-site frame's button ref prints that button's text.
- Full unit suite green; tests-untouched diff after the tests commit.
- Docs: `skills/browser/SKILL.md` and `DESIGN-abx.md` describe `text <ref>`.

**Tier.** small: one command's read path plus the shared text reader in abx/abx/page.py, no new CDP method, nothing
persisted, easy to undo.
