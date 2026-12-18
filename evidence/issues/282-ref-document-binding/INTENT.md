# #282: bind refs to the document a snapshot read, not to its URL

**Goal.** A ref (`e12`, `f2e5`) is accepted only while the page, and every frame down to the ref's, still shows the
document the last snapshot read. Today `check_ref` compares only tab id and URL, and `frame_tab` checks nothing.
Backend node ids restart in each renderer process, so once the same URL loads in another process an old ref names
whatever node now holds that number, abx presses it and prints `ok` (severity (b)). The same rule also stops the
false refusal after a click whose handler only calls `history.replaceState`.

**Data shape.** `snapshot` reads each document's identity (`performance.timeOrigin`, `DOC_JS[0]`, which `act` already
uses) *before* that document's AX tree, so a navigation in between can only cause a refusal, never a wrong press.
Agent state: `snapshot: {targetId, doc, frames: [{frame, owner, parent, oopif, doc}]}`; the `url` field goes.
`check_ref` refuses when the tab's document now reads differently (or cannot be read); `frame_tab` refuses when a
frame on the ref's chain does. An unrelated frame (an ad that reloads) does not stale the page's refs.
(Changed while coding: only out-of-process frames are bound. An in-process frame's nodes are numbered in its parent's
process, and reading its identity before its AX tree would run script in an in-process vendor frame before the
vendor check, which needs that AX tree; `test_wait_attaches_…` caught it. See DECISIONS.md, #282.)

**Out of scope.** Pacing, settle, the act machinery, `text`/`wait`; refs of other commands' output (`close:` refs in
cover errors come from a live read). No new CDP method (the read is the existing isolated-world eval).

**Done when / proof.**
1. Unit, fake Chrome that renumbers backend ids per renderer process: an old page ref and an old frame ref after the
   same URL reloads in a new process are refused with `stale ref, run snapshot` and no input is sent; main presses
   the node (red run on main code, `r1-coder/red.txt`).
2. Unit: a ref taken before a replaceState-only URL change is still accepted (main refuses it).
3. `stealth-check/t_abx.py`, two `*.localhost` sites on the local probe server: the page case (list, link to the
   other site, `open` of the same list URL, old ref) and the iframe case (frame navigates cross-site, old frame refs)
   are refused and the page shows nothing clicked; a ref taken before a replaceState-only click is still clicked.
4. Main-vs-branch: the same local reproduction on main presses another element and prints ok (saved run).

**Tier.** High (changes which clicks abx accepts). Docs to update: `skills/browser/SKILL.md:41`,
`DESIGN-abx.md:17, :123, :132, :140`.

**Plan.** Issue mode, coder round 1: tests commit first (new tests, plus the existing fixtures that hand-build the
old `snapshot` state or a fake tab that cannot answer the document read), then the fix, unit + integration runs
(screen locked at start: focus checks are recorded not-exercised).
