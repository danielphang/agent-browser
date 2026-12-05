# Issue #42 — `abx click` reports ok behind a native showModal() dialog

**Goal.** `abx click` / `abx type` refuse an element the page has made unreachable — outside an open modal
(`showModal()` dialog, or any element matching `:modal`) or inside an `inert` subtree — with exit 1 and
`not clickable (covered by dialog "<name>")` / `not clickable (inert)`, instead of moving the mouse, clicking into
nothing and returning `ok`. Hit-testing alone cannot see this: `DOM.getNodeForLocation` still returns the link under a
modal's `::backdrop`, so the existing cover guard passes.

**How.** One more isolated-world function run on the element before any pointer movement (`Runtime.callFunctionOn`,
already allowlisted): it walks the element's ancestors across shadow roots for `inert`, and checks every open
`:modal` element in the document contains it. No new CDP method, no main-world script.

**Out of scope.** Naming the dialog's close control (`(close: eN)`) and AX-tree based cover naming — that is #2
(draft PR #41). Modals inside shadow roots (`document.querySelectorAll` does not reach them). Ordering of stacked
modals: with two sibling modals open, an element inside the lower one is refused too (conservative).

**Done when / proof.**
- Unit: `abx/tests/test_click_guard.py` — `click_node` raises `NotClickable` and dispatches no mouse event when the
  page-side blocked check reports a reason; red on main (`r1-coder/red.txt`), green after (`r1-coder/unit.txt`).
- Integration (local `stealth-check/www/showmodal.html`, throwaway Chrome on 9335): click on a link behind a
  `showModal()` dialog → exit 1 `covered by dialog "Cookie choices"`, URL keeps no `#behind`; a button inside the
  dialog still clicks (URL gets `#inside`); after the dialog closes, a link in an `inert` section → exit 1
  `not clickable (inert)`, URL keeps no `#side`. Red on main (`r1-coder/red-integration.txt`), green on the branch
  (`r1-coder/integration.txt`).

**Tier.** small/standard — one module (`abx/abx/page.py`), click-guard behaviour, no new CDP method, no real site.
