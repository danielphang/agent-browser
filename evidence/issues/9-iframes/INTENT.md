# Issue #9 — snapshot and act inside iframes (same-origin and out-of-process)

**Goal.** `abx snapshot` lists the elements inside iframes (in-process same-site frames and out-of-process
cross-site frames, nested too), each with a ref an agent can pass to `click` / `type`; those acts land on the right
element with the same human-like, guarded input as main-frame refs (curved trusted mouse path, hidden/covered/
off-screen refusals, wheel-only scrolling). Captcha/vendor frames are never listed or acted on and still give the
exit-3 hand-off.

**Out of scope.** Coordinate translation through CSS transforms/zoom on the iframe element; `abx text` inside frames;
challenge checks inside frames on acts (only `snapshot` looks inside frames); frames of a page other than the agent's
tab; any real website.

**Design (from the spike, `r1-coder/spike-*.txt`).**
- Refs: main frame `eN` as before; a node in child frame K (K = 1.. in snapshot order) is `fKeN`. OOPIF backend node
  ids collide with the main frame's, so the frame is part of the ref. The frame list is kept in the agent state with
  the snapshot (frame id, its owner element, parent frame, whether out-of-process).
- Frame discovery: an `Iframe` node in a frame's AX tree → `DOM.describeNode(backendNodeId)` gives its `frameId`
  (**new CDP method**, read-only, not page-visible). If a `Target.getTargets` target of type `iframe` has that id it
  is out-of-process: `Target.attachToTarget` (already allowlisted; no `Target.setAutoAttach`, no
  `waitForDebuggerOnStart`) and `Accessibility.getFullAXTree` on that session; else `getFullAXTree({frameId})` on the
  parent's session.
- Coordinates: quads of an out-of-process frame are local to it; add the owner `<iframe>`'s content-box origin
  (isolated-world script on the owner). Input is always dispatched on the top-level page session (Chrome routes it,
  trusted, into the frame — spike-2). Clip/scroll: the frame's content box acts as a scroll container (wheel over it).
  Cover check: hit-test in the frame's local root (`DOM.getNodeForLocation`), then the owner `<iframe>` must be what
  the parent hit-tests at that point, up to the top.

**Done when / proof.**
- Unit tests (`abx/tests/test_frames.py`): frame refs parse; snapshot formatting of frame subtrees; `Run` snapshot over
  a fake Chrome lists in-process and OOPIF content with `fKeN` refs and skips a captcha frame with exit 3; a click on
  an OOPIF ref is dispatched on the top session at owner-origin + local point and hit-tested in both frames; a ref
  into a vanished frame is `stale ref`.
- Integration (`stealth-check/t_abx.py`, new `frames.html` + `frame.html`): local page on `127.0.0.1` with a
  same-origin iframe and a cross-site iframe (`localhost`, so Chrome puts it in its own process); `snapshot` lists the
  inner button and field of both; `click` and `type` on them land (the frames report a trusted click and the typed
  value). CDP allowlist test passes with `DOM.describeNode` added and recorded (DECISIONS.md, TELLS.md).

**Tier.** high (new CDP method; input behaviour).
