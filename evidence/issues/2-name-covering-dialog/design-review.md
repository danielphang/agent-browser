# Design review: issue #2, burn-down loop 3 (fresh reviewer)

**Decision: ACCEPTED**, with three should-fix clarifications for the coder (below). None of them changes a matrix row.
(The loop 2 review, "rejected: no design note exists", is in git at f216995.)

Inputs read: `design.md`; `POSTMORTEM.md`; `gates.txt`; r1/r2/r3 verifier `verdict.json`; `l3-designer/`
(`matrix-main.txt`, `matrix-pr41.txt`, `matrix.sh`, `ax-spike.txt`, `verdict.json`); `design-pages/*.html`; current
`origin/main` c0a39d4 `abx/abx/page.py` (`COVER_JS`, `BLOCKED_JS`, `_modal`, `modal_ids`, `Tab.on_screen`,
`Tab.cover`, `Tab.box`, `Tab.root`) and `abx/abx/cli.py` (`Run.frame_tab`). Raw checks: `l3-design-review/checks.txt`.
origin/main is still c0a39d4, the base the design measured.

## Bar 1: the negative-case matrix covers every failure seen so far: yes

| Failure (source) | Matrix row | Design result |
|---|---|---|
| V1 invisible pre-rendered dialog elsewhere (r1, blocking) | sticky | main's `covered by div` |
| V2 earlier invisible dialog + backdrop beside visible one (r1, blocking) | twodialogs, offscreen | main's message (non-modal: given up, no misnaming) |
| V3 overlay inside the named form holding the target (r1) | form | main's (chain cut at T, R1) |
| V4 fixtures model hidden only as AX-ignored (r1, nit) | covered by §3: `shown` set as an input plus real-page regression over `design-pages/` | n/a |
| V5 non-modal chat widget elsewhere (r2, blocking) | chatwidget | main's |
| V6 target's own dialog named (r2, blocking) | indialog, indialog2, ariamodal-indialog | main's |
| V7 0x0 dialog wrapper (r2/r3, nit) | zerobox | main's |
| F1 target pointer-events:none in full-height wrapper (r3, blocking) | penone, ariamodal-penone | main's (R0) |
| F2 loading veil + chat widget (r3) | loading | main's (non-modal, R6) |
| F3 layout scrollbar (r3) | scrollbar (non-modal, main's), ariamodal-scrollbar (named via clientWidth) | main's / better |
| native `showModal()` (r1 page) | native | untouched #42 `BLOCKED_JS` path |
| PR 41 misnamings found by the designer | header-popover, ariamodal-two | main's |

Plus the designer's own risk rows: ariamodal-small-cover, ariamodal-drawer, ariamodal-opacity0. All 25 pages exist in
`design-pages/`, and main's output was measured on all 25 (`l3-designer/matrix-main.txt`: `covered by div`
everywhere except cookie `covered by p`; native has no ref because #42 refuses it first). I checked the key pages'
HTML: modal (backdrop wrapping a plain dialog), ariamodal-scrollbar, frame-modal, header-popover, loading, penone.
Each one is what its row says.

## Bar 2: no worse than main on every row: yes

Every row's "Design" column is either byte-identical to main's message, or names a node that contains the hit point
(R2 to R4) or the only shown, AX-modal dialog that does not hold the target (R5). The 5 rows that differ from main
(modal, cookie, ariamodal, ariamodal-scrollbar, frame-modal) all change in the better direction. Each rule removes a
failure class from the postmortem: the page-wide "any dialog" fallback is gone, R0 covers F1, R1 covers V3/V6, the
`shown` opacity check covers V1/V2, and clientWidth covers F3. Uncertain cases fall to main's message (R6). That is
the right default.

## Bar 3: fits module boundaries: yes

The change is a pure `describe_cover(nodes, hit, target, *, spans, shown)` in `page.py`, a call from `Tab.cover` on
the error path only, and a `Tab.key` set in `Run.frame_tab`. It uses only existing helpers (`_modal`, `on_screen`,
`ax_tree`, `call`/`eval`) and adds no CDP method (getFullAXTree, getNodeForLocation, callFunctionOn,
getContentQuads and Runtime.evaluate are already used on main), so the allowlist and TELLS stay unchanged.
`BLOCKED_JS`, `COVER_JS` and `snapshot` are not touched.

The branch plan is sound. PR 41 is 29 commits behind and would duplicate #3's modal/on-screen helpers. The plan is:
reset `issue/2-name-covering-dialog` onto origin/main with `--force-with-lease` (authorized on the issue branch), keep
the evidence tree (including this file) as one commit, then make a fresh tests commit as the baseline.

## Should-fix (for the coder; not blocking)

- **S1, coordinate space of `spans` (§1 inputs).** `Tab.box` returns page-viewport coordinates (it adds the root
  frame's origin, `page.py` 411-421), but the design measures the viewport with the frame's
  `documentElement.clientWidth/clientHeight`. If the coder mixes the two, frame-modal breaks: the iframe sits at
  (8, 8) in the page, so the backdrop's page box never starts at 0 and the rule never fires. Fix: compute `spans` in
  one `Runtime.callFunctionOn` on H in its own frame: `r = this.getBoundingClientRect(); d = document.documentElement;
  r.left <= 1 && r.top <= 1 && r.right >= d.clientWidth - 1 && r.bottom >= d.clientHeight - 1`.
- **S2, the `shown` interface (§1 Shape).** The caller must compute `shown` only for the R3/R5 candidates, but those
  candidates are chosen inside the pure function. Fix: compute `shown` for every rendered, named dialog in the
  frame's tree (a handful of nodes, on the error path only), or add a small pure `cover_candidates(nodes, hit,
  target)`. Don't duplicate the selection logic in `Tab.cover`.
- **S3, an R3 residual risk to record, with one more negative page.** A viewport-spanning hit node that is *not* a
  backdrop (a loading veil, or a portal root) but that *contains* one shown, non-modal dialog (a chat widget mounted
  inside the veil) would be named by R3. No failure so far has this shape (in F2 the chat is a sibling of the veil),
  so this does not block. Fix: add `design-pages/veil-contains-chat.html` as a recorded residual risk next to R5's,
  and keep R3 as designed. Do not weaken it: modal.html (the issue's own proof) is exactly this shape.

## Nits

- **N1.** §0 says "the coder records this ruling in DECISIONS.md" for the three reversed PR 41 expectations. After
  the reset, the tests diff against main has only added lines, so the test-change rule needs no ruling. Record it as
  a design decision citing design.md, not as a coder's test-change ruling (SKILL.md: only the verifier rules on test
  changes).
- **N2.** In an out-of-process frame, `Tab.on_screen` compares page-coordinate boxes with that frame's own
  `viewport()`, so a shown OOPIF dialog can be judged off screen. The result then falls back to main's message, so
  it is never worse. A follow-up issue at most.
