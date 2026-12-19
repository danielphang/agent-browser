# #278: an `<iframe role="presentation">` is invisible to snapshot, text and wait --text

**Goal.** abx sees inside an iframe its author marked `role="presentation"` (or `role="none"`), as it does
inside a plain one. `snapshot` lists its content with `f<k>e<id>` refs under an `- iframe` line, `text` prints
its text, `wait --text` finds that text, and `click` on one of its refs reaches the frame. Chrome gives such
an iframe the AX role `IframePresentational`, and `read_frames` (abx/abx/cli.py) keeps only `Iframe`.

**Out of scope.** Iframes whose author gave them any other ARIA role (`region`, `application`, `document`,
`button`...) and `<object>`/`<embed>` hosting an HTML page. Chrome reports those under that role (or
`PluginObject`/`EmbeddedObject`), so the AX role cannot tell them from ordinary elements
(r1-coder/ax-roles.txt). Covering them needs a different way to find frame owners (proposed as a new issue).
No change to how frames are attached, read or clicked.

**Done when / proof.**
- Unit: `test_presentational_iframe_is_listed_read_and_waited_on` in abx/tests/test_frames.py (red on main,
  green on the branch); full unit suite green.
- Integration: frames.html gains a `role=presentation` iframe; the four new `t_abx.py` checks (#278: wait
  --text, snapshot, text, click) pass, and every check that passes on main still passes.
- Reproduction on main: r1-coder/repro-main.txt (snapshot/text omit the frame, `wait --text` times out).

**Tier.** small: one condition in one module, no new CDP method, easy to undo.
