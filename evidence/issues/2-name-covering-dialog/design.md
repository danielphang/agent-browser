# Design note: issue #2, burn-down loop 3 (tier high)

**Goal.** When `abx click`/`type` refuses an element because something is on top, the error names that cover as the
snapshot would (role and name). If the cover holds a close control, the error also gives that control's ref:
`not clickable (covered by dialog "2027 Links Card" (close: e15))`. The design must never be worse than main. Here
"worse" means the error names something that is not what blocks the click, or offers a close ref that does nothing
or would discard the agent's work (the target's own dialog). Whenever the design is unsure, the message stays
**byte-identical to main's** `covered by <tag>`.

Inputs read: issue #2, `POSTMORTEM.md`, `design-review.md` (loop 2), `gates.txt`, r1-r3 verifier verdicts and pages,
PR 41's diff (`git diff origin/main...issue/2-name-covering-dialog`), and `abx/abx/page.py` on **current main
c0a39d4**.

## 0. What changed under us: main has moved 29 commits since PR 41's base (8491e01)

PR 41 cannot be rebased as it is. On main c0a39d4, `page.py` now has:

- `BLOCKED_JS` (#42). Before any hit test, `click_node` refuses an element outside an open `:modal`
  (`showModal()`) dialog, with `covered by dialog "<name>"`. The `native` row below is therefore already named on main,
  through a path this design does not touch.
- `_modal(node)`, `modal_ids(nodes)` and `Tab.on_screen(modals)` (#3). These give the AX `modal` property, the
  descendants of a modal, and whether it is really on screen: a closed off-screen drawer counts as off screen, and a
  zero-area Headless-UI wrapper is judged by its first descendant that has a box.
- Frames (#9). `Tab.parent` / `Tab.owner` / `Tab.ax_tree()`, refs are `f<key>e<id>`, and `cover()` recurses into the
  parent frame with `target = owner <iframe>`.
- `COVER_JS` itself is unchanged, apart from a text-node clause. Issue #124 is still open: a hit on a CSS
  pseudo-element throws a TypeError. That is out of scope here.

**Branch plan (decision for the reviewer).** Reset `issue/2-name-covering-dialog` onto `origin/main` and keep the
`evidence/issues/2-name-covering-dialog/` tree as one commit. Then write fresh tests (§4) and implement against the
helpers listed above. PR 41's `test_cover.py` never reached main, and its `describe_cover` signature changes. So the new
tests commit is the baseline for the test-change rule. Three PR 41 expectations are deliberately reversed:
`test_backdrop_beside_dialog`, `test_backdrop_beside_dialog_skips_earlier_hidden_dialog`, and the `backdrop=True` arm
of `test_dialog_elsewhere_is_not_the_cover_of_a_small_overlay`. All three name a **non-modal** dialog that is not at the
hit point, which is the F2 bug. The coder records this ruling in `DECISIONS.md`, citing this note. The branch is pushed
with `--force-with-lease`, which is authorized for the issue branch.

## 1. Approach: name only what is at the hit point, plus a dialog the page itself declared modal

The postmortem found the root fault: the old fallback "else any dialog on the page" names something that is **not
under the hit point**. Nothing in the AX tree or in geometry can separate a backdrop from a loading veil or a layout
wrapper. The new rules therefore use only two kinds of evidence:

1. **Containment.** The cover is the hit node, one of its ancestors, or (only when the hit node is a viewport-spanning
   backdrop) a dialog inside it.
2. **A modality declaration.** `aria-modal="true"` or `showModal()` is the page's own statement that everything else
   is blocked until the dialog closes. Chrome exposes it as the AX property `modal: true` and keeps `modal: false` for
   a plain `role=dialog`. Verified on Chrome 158 in `l3-designer/ax-spike.txt`: `ariamodal` → `modal: true`,
   `nonmodal` → `modal: false`, `native` → `modal: true`. aria-modal does **not** prune the page from the AX tree, so
   the hit node and the target keep their AX nodes.

Non-modal dialogs beside a backdrop (`twodialogs`, `offscreen`, `zerobox`, `scrollbar`) are **given up**: they stay at
main's `covered by div`. They are the same shape as F2 (`loading`: veil plus chat widget) and cannot be told apart from
it. This loses nothing against main.

### Rules (applied in `Tab.cover`, only after `COVER_JS` has returned a reason, i.e. the hit is not the target or inside it)

Inputs: `H` is the hit backend id, `T` is the target backend id, `nodes = await self.ax_tree()` (this frame only), and
`spans` is true when `H`'s box covers this frame's viewport **measured by `documentElement.clientWidth/clientHeight`**
with 1 px slack (F3: on `scrollbar.html` innerWidth is 1200 but the fixed backdrop ends at clientWidth 1185;
`r3-verifier/scrollbar-measure.txt`).

| # | Rule | Fires on (positive rows) |
|---|---|---|
| R0 | `H` is an ancestor of `T`, or `H` or `T` has no AX node → **main's message**. Nothing covers the target: `T` is pointer-events:none, or the hit node is invisible to the AX tree (pseudo-element, #124). | (guards penone, ariamodal-penone) |
| R1 | `chain` = the AX ancestors of `H`, including `H`, **stopping before the first one that holds `T`**. | — |
| R2 | First **rendered, named** `dialog`/`alertdialog` in `chain` → cover. | hit inside a dialog |
| R3 | If `spans`: the rendered, named, **shown** dialogs in `H`'s AX subtree. **Exactly one** → cover. | `modal`, `frame-modal` |
| R4 | First rendered, named node in `chain` whose role is not `generic`, `StaticText` or in `NEVER_LISTED` → cover. | `cookie` (region "Cookie consent") |
| R5 | If `spans`: the rendered, named, **shown** dialogs with AX `modal: true` that do not hold `T`. **Exactly one** → cover. | `ariamodal`, `ariamodal-scrollbar` |
| R6 | Otherwise → **main's message**, unchanged. | every other row |

- **shown(d)** means `d` is in `await self.on_screen(modal_ids-style {d: descendants})` (main's helper: box meets the
  viewport, or a zero-area wrapper's first boxed descendant does) **and** the effective opacity of that boxed element
  is above 0.1 and its visibility is not hidden. The coder may reuse `STYLE_JS`'s opacity loop but not its <4 px rule,
  because the wrapper is 0×0 by design (`zerobox`). The caller computes it only for the candidates of R3 and R5, which
  are a handful of nodes. It is not needed for R2 or R4, because those nodes contain the hit point, so they are visible
  where the click lands.
- **Close control:** the first rendered `button`/`link` in the cover's AX subtree whose name matches PR 41's `CLOSE`
  regex. That regex is kept: it was proven over 3 rounds, `close|dismiss` as words, or exactly `×✕✖✗x`,
  `no thanks`, `not now` or `maybe later`. Format: `(close: <ref>)`, with `ref = f"{'f%d' % key if key else ''}e{id}"`,
  so that it is the ref `snapshot` printed. `Tab` gets a `key` attribute (default 0), set where `Run.frame_tab` builds
  frame Tabs (`cli.py`). Nothing else in the CLI changes.
- **Shape.** The pure function is
  `describe_cover(nodes, hit, target, *, spans, shown) -> (label, close_backend_id) | None`, where `shown` is a set of
  backend ids and is empty by default, so R3 and R5 cannot fire without it. `Tab.cover` calls it after `COVER_JS`, then
  formats the result and falls back to `COVER_JS`'s own reason when it gets `None`. The extra cost (one
  `getFullAXTree`, plus `on_screen` on at most a few dialogs) is paid only on the error path.
- **Untouched:** `BLOCKED_JS` and the `showModal()` naming from #42 (adding a close ref there is a possible follow-up,
  not this issue), `COVER_JS`, the `covered by iframe` / `covered (by something outside its frame)` branches, and
  `snapshot` output. No new CDP method: `Accessibility.getFullAXTree`, `DOM.getNodeForLocation`,
  `Runtime.callFunctionOn` and `DOM.getContentQuads` (via `box`) are already allowlisted, so `test_allowlist.py` stays
  unchanged and there is no new tell.

## 2. Negative-case matrix: every page earlier rounds failed on, plus the new design's own risks

Pages: `design-pages/*.html` (the r3-verifier set, `native` made deterministic, and 10 new pages). Main = origin/main
**c0a39d4**, measured headless on a throwaway profile (port 9341, not 9222/9335): `l3-designer/matrix-main.txt`.
PR 41 = branch head f216995 on its old base, same run: `l3-designer/matrix-pr41.txt`. "Design" is the expected output.
It is a red test until the coder makes it green.

| Page (origin) | What it is | main c0a39d4 | PR 41 | Design (rule) | vs main |
|---|---|---|---|---|---|
| modal (issue proof) | backdrop **wrapping** plain role=dialog | `covered by div` | dialog "2027 Links Card" (close) ✓ | `dialog "2027 Links Card" (close: e…)` (R3) | better |
| sticky (r1 V1) | unnamed bar + invisible off-screen dialog | `covered by div` | div | `covered by div` (bar spans? no → R6) | same |
| form (r1 V3) | overlay inside the named form that holds the target | `covered by div` | div | `covered by div` (form cut by R1) | same |
| cookie (r1) | named region, hit on its `<p>` | `covered by p` | region "Cookie consent" | `region "Cookie consent"`, no close (R4) | better |
| twodialogs (r1 V2) | backdrop **beside** a non-modal dialog, opacity-0 one first | `covered by div` | "Spring sale" | `covered by div` (non-modal → R6) | same (gives up) |
| native (r1) | `showModal()` dialog | refused by `BLOCKED_JS`: `covered by dialog "Members Offer"` (#42 evidence `42-…/rf1-coder/repro-after-branch.txt`; not re-run, the target has no ref behind an open native modal) | n/a | unchanged (path not touched) | same |
| chatwidget (r2 V5) | small header + non-modal chat elsewhere | `covered by div` | div | `covered by div` (R6) | same |
| indialog (r2 V6) | veil over the target's own dialog | `covered by div` | div | `covered by div` (dialog cut by R1) | same |
| indialog2 (r2 V6) | tooltip over the target's own dialog | `covered by div` | div | `covered by div` (R1) | same |
| iframedialog (r2) | bar + dialog inside another frame | `covered by div` | div | `covered by div` (frame's tree is not consulted) | same |
| zerobox (r2) | backdrop beside a non-modal 0×0 dialog wrapper | `covered by div` | div | `covered by div` (non-modal → R6) | same |
| offscreen (r2) | backdrop beside a non-modal dialog, older one off-screen | `covered by div` | "Spring sale" | `covered by div` (R6) | same (gives up) |
| **penone (r3 F1, blocking)** | target pointer-events:none in a full-height wrapper + non-modal cookie dialog | `covered by div` | **"Cookie preferences"** ✗ | `covered by div` (R0) | same |
| **loading (r3 F2)** | full veil + non-modal chat at top z | `covered by div` | **"Chat with us"** ✗ | `covered by div` (non-modal → R6) | same |
| **scrollbar (r3 F3)** | backdrop beside non-modal, layout scrollbar | `covered by div` | div | `covered by div` (non-modal → R6) | same |
| ariamodal (new +) | backdrop beside **aria-modal** dialog | `covered by div` (snapshot lists the dialog first) | "Spring sale" | `dialog "Spring sale" (close: e…)` (R5) | better |
| ariamodal-scrollbar (new +, F3) | same with a 15 px layout scrollbar | `covered by div` | **div** (F3) | `dialog "Spring sale" (close: e…)` (R5, clientWidth) | better |
| frame-modal (new +) | backdrop wrapping a dialog, all inside an iframe | `covered by div` | (old base: no frame refs) | `dialog "Frame offer" (close: f1e…)` (R3, frame viewport, keyed ref) | better |
| ariamodal-small-cover (new −) | small header covers; an aria-modal dialog open elsewhere | `covered by div` | div | `covered by div` (no `spans` → R6) | same |
| ariamodal-drawer (new −) | veil + closed aria-modal drawer off screen | `covered by div` | div | `covered by div` (not shown → R6) | same |
| ariamodal-opacity0 (new −) | veil + aria-modal dialog on screen at opacity 0 | `covered by div` | div | `covered by div` (not shown → R6) | same |
| ariamodal-two (new −) | backdrop + two shown aria-modal dialogs | `covered by div` | **"Spring sale"**, close does not clear ✗ | `covered by div` (not exactly one → R6) | same |
| ariamodal-indialog (new −) | veil over the target's own aria-modal dialog | `covered by div` | div | `covered by div` (holds T → excluded in R5) | same |
| ariamodal-penone (new −) | F1 with an aria-modal cookie dialog | `covered by div` | **"Cookie preferences"** ✗ | `covered by div` (R0) | same |
| header-popover (new −) | small header **contains** a named non-modal dialog far from the link | `covered by div` | **"Search"**, close does not clear ✗ | `covered by div` (no `spans` → R3 skipped; dialog not an ancestor) | same |

No row is worse than main. The rows that change all name a node that contains the hit point (R2, R3, R4), or the only
shown dialog the page declared modal (R5).

**Known residual risk (accepted, recorded).** Suppose a page shows a single aria-modal dialog **and** an unrelated
full-viewport veil covers the target. R5 then names the modal. This is defensible, because the page has declared
everything outside the modal blocked, so closing the modal is the next step a person would take. The
`ariamodal-drawer` and `ariamodal-opacity0` rows bound it to modals a person can actually see.

## 3. Proof (Done-when)

- Unit: `abx/tests/test_cover.py`, rewritten for the new signature. It needs one fixture per matrix row that can be
  expressed as an AX tree plus `spans` and `shown`: each positive row names the cover, and each negative row returns
  `None`. It also keeps PR 41's close-regex, long-name and ignored-node tests. The run must be red on the reset branch
  before the code, and the red run saved.
- Integration (lane A only): `stealth-check/t_abx.py`, using `stealth-check/www/modal.html` as in PR 41. The checks are
  that the error names the dialog and its close ref, that the close ref closes it, and that the link is then
  clickable. Add `www/ariamodal.html` with the same three checks, and one negative check: `penone`-like
  `www/cover-penone.html` must print `covered by div`.
- Regression: run `l3-designer/matrix.sh` (or an equivalent) over `design-pages/` on main and on the branch, and save
  both. Every row must match the "Design" column, and no row may differ from main except the 5 "better" rows (modal, cookie, ariamodal, ariamodal-scrollbar, frame-modal).
- Allowlist test green, with the allowlist unchanged.

## 4. Out of scope (stays at main)

Non-modal dialogs beside a backdrop. Covers in another frame (`covered by iframe`). A close ref for #42's `:modal`
message. #124 (pseudo-element TypeError). Changes to `snapshot`.
